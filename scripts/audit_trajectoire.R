# Rscript scripts/audit_trajectoire.R CHEMIN_DU_DEPOT_TRAJECTOIRE [INVENTAIRE.csv]
# Contrôle isolé sur la révision du témoin v3. Les sources R restent à part.
# Seules les déclarations nommées ci-dessous sont évaluées. Les prédictions
# imposées et le tirage régulier permettent un contrôle déterministe.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) %in% 1:2)
racine <- normalizePath(args[1], mustWork = TRUE)
git <- function(...) {
  r <- system2("git", c("-C", shQuote(racine), ...), stdout = TRUE)
  if (!is.null(attr(r, "status"))) stop("Impossible de vérifier la révision")
  r
}
commit <- "ce13fe743f138388d6944589033bb7f3f99e8700"
stopifnot(identical(git("rev-parse", "HEAD"), commit),
          !length(git("status", "--porcelain", "--", "R", "_configModele.yaml")))
fichiers <- sort(git("ls-files", shQuote("R/*.R")), method = "radix")
declarations <- lapply(fichiers, function(f) parse(file = file.path(racine, f)))
names(declarations) <- basename(fichiers)
inventaire <- data.frame(
  source = fichiers,
  lignes = vapply(fichiers, function(f)
    length(readLines(file.path(racine, f), warn = FALSE)), integer(1L)),
  fonctions_directes = vapply(declarations, function(expr)
    sum(vapply(expr, function(x) is.call(x) && identical(x[[1]], as.name("<-")) &&
      is.call(x[[3]]) && identical(x[[3]][[1]], as.name("function")), logical(1L))), integer(1L)),
  objet_git = vapply(fichiers, function(f) git("rev-parse", paste0("HEAD:", f)), character(1L)),
  row.names = NULL
)
print(c(fichiers = nrow(inventaire), lignes = sum(inventaire$lignes),
        fonctions_directes = sum(inventaire$fonctions_directes)))
if (length(args) == 2L) write.csv(inventaire, args[2], row.names = FALSE)

suppressPackageStartupMessages(library(data.table))
stopifnot(packageVersion("data.table") >= "1.18.0")
setDTthreads(1L)
logger::log_threshold(logger::ERROR)
charger <- function(source, noms) {
  for (x in declarations[[source]]) {
    if (is.call(x) && identical(x[[1]], as.name("<-")) && is.name(x[[2]]) &&
        as.character(x[[2]]) %in% noms) eval(x, envir = globalenv())
  }
  stopifnot(all(noms %in% ls(globalenv())))
}
charger("modeleDepart.R", c("deplierTrimestresDepartPotentiel", "verifierColonnesTable",
                           "creerPredicteur", "imputerDateLiqCaissePrincipale"))
charger("utils-dates.R", c("calculerMoisEntre", "joursDansLeMois"))
charger("utils-journal.R", "journaliserEmbranchementCouverture")
print(c(R.version.string, as.character(packageVersion("data.table"))))
# Deux groupes fictifs entièrement séparés, quatre départs sur quatre contre zéro.
# Avec une constante et une indicatrice, la correction donne (k + 1/2)/(n + 1).
charger("ajusterLogitDepart.R", "estimerLogitFirth")
seuil <- rep(c(0, 1), each = 4)
X <- cbind(1, seuil)
firth <- estimerLogitFirth(X, seuil, rep(1, length(seuil)), tolerance = 1e-14)
probas <- plogis(drop(X %*% firth$coefficients))
stopifnot(firth$converge, max(abs(probas - (0.1 + 0.8 * seuil))) < 1e-7)
print(unique(probas))

# Sept quantiles fixes, trois trimestres possibles et probabilité conditionnelle de 1/2.
genererPseudoAlea <- function(evenement, id, ...) (id - 0.5) / 7
m <- glm(y ~ 1, data = data.frame(y = c(0, 1)), family = binomial())
test <- data.table(id = 1:7, moisNaissance = 1L, generation = 1974L, aodMois = 834L,
                   aadMois = 837L, limiteDAgeMois = NA_integer_, coeffMinorant = 0.0125,
                   nbTrimDecoteMax = 20L, ageLiquidationTauxPleinMois = 837L,
                   estPolycotisant = FALSE, caissePrincipale = "Cnav")
choix <- creerPredicteur("logit", m, "trimestriel", NULL, 1L)
resultat <- choix(test)
print(resultat)
stopifnot(all(resultat == c(834,834,834,834,837,837,840)))
# Dates prédites fournies au seul traitement du taux plein des fonctionnaires.
predireAgeLiq <- function(...) list(dtIdAgeLiqCaissePrincipale =
  data.table(id = 1:3, dateLiq = as.Date(c("2038-01-01","2039-01-01","2042-01-01"))))
caisses <- c("Cnav","SRE","CNRACL")
public <- function(activer) imputerDateLiqCaissePrincipale(
  dtIdCaisseBase = data.table(id = 1:3, caisse = caisses, dateTauxPlein = as.Date("2040-01-01"),
                             anneeIdentificationInvalidite = Inf, ageMaximum = 70),
  dtIdPourPrediction = data.table(id = 1:3, caissePrincipale = caisses),
  dtIdActifs = data.table(id = 1:3, caissePrincipale = caisses),
  predicteurs = data.table(methode="logit", idModele=1L),
  sousPredicteurs = data.table(idModele=1L),
  fonctionnaireAuTP = activer, listeRegimesSpeciaux = character()
)$dtIdActifs
avant <- public(FALSE)
apres <- public(TRUE)
print(avant)
print(apres)
stopifnot(all(avant$dateLiq == predireAgeLiq()$dtIdAgeLiqCaissePrincipale$dateLiq),
          all(apres$dateLiq == as.Date(c("2038-01-01","2040-01-01","2040-01-01"))))
stopifnot(identical(avant$nbTrimAuTauxplein, apres$nbTrimAuTauxplein))

# Les individus fictifs servent à tester les traitements, sans valeur nationale.
src <- "genereEchantillonSynthetique.R"
debut <- vapply(declarations[[src]], function(x) {
  if (is.call(x) && identical(x[[1]], as.name("<-")) && is.name(x[[2]]))
    as.character(x[[2]]) else ""
}, character(1L))
charger(src, grep("^(ANNEE_|GENS_|PROFILS_|estProfilFonc$|construireUnivers$)", debut, value = TRUE))
tailles <- c("caisses-principales" = 606L, "toutes-caisses" = 966L)
for (n in names(tailles)) {
  set.seed(20260611L)
  univers <- construireUnivers(n)
  stopifnot(uniqueN(univers$id) == nrow(univers), nrow(univers) == tailles[n])
  print(univers[, .N, by = strate])
  print(univers[, .(N = .N, femmes = sum(sexe == "Femme"), profils = uniqueN(profil),
                     generations = uniqueN(generation), ancienne = min(generation),
                     recente = max(generation))])
}
