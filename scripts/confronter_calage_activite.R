# Rscript scripts/confronter_calage_activite.R DEPOT_TRAJECTOIRE [TRANSITIONS.csv]
# Rejouer les 47 ajustements avec le solveur public, sur les mêmes lois
# initiales et les mêmes effectifs. Aucun fichier individuel n'est requis.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) %in% 1:2)
depot <- normalizePath(args[1], mustWork = TRUE)
csv <- if (length(args) == 2) args[2] else
    "docs/mesures/197/2026-12-30-transitions-activite.csv"
revision <- "ce13fe743f138388d6944589033bb7f3f99e8700"
sourceR <- system2("git", c("-C", shQuote(depot), "show",
                            paste0(revision, ":R/fonctionsImputations.R")), stdout = TRUE)
if (!is.null(attr(sourceR, "status"))) stop("Révision de TRAJECTOiRE indisponible")
for (x in parse(text = sourceR)) {
    if (is.call(x) && identical(x[[1]], as.name("<-")) &&
        identical(x[[2]], as.name("resoudreCalageMultiplicatif"))) eval(x)
}
stopifnot(is.function(resoudreCalageMultiplicatif))
t <- read.csv(csv)
stopifnot(identical(sort(unique(t$annee)), 2024:2070))
comparer <- function(m) {
    stopifnot(nrow(m) == 41L * 11L, identical(sort(unique(m$origine)), 22:62),
              length(unique(m$destination)) == 11L,
              all(table(m$origine, m$destination) == 1L))
    cibles <- tapply(m$cible_destination, m$destination, unique)
    # Les colonnes de cible nulle sont des zéros imposés. Une fois retirées,
    # la somme de ligne détermine la CNAV à partir des autres marges.
    ok <- m$cible_destination > 0
    indicatrices <- outer(m$destination[ok], names(cibles), "==") * 1
    retenir <- cibles > 0 & names(cibles) != "cnav"
    r <- resoudreCalageMultiplicatif(
        m$probabilite_initiale[ok], m$effectif_initial[ok], m$origine[ok],
        indicatrices[, retenir], as.numeric(cibles[retenir]), tol = 1e-12)
    stopifnot(isTRUE(r$converge))
    probabilites <- numeric(nrow(m))
    probabilites[ok] <- r$q
    ecart <- max(abs(probabilites - m$probabilite_finale))
    residu <- max(abs(tapply(probabilites * m$effectif_initial, m$destination, sum) - cibles))
    stopifnot(ecart < 1e-9, residu < 1e-3)
    c(ecart = ecart, residu = residu)
}
erreurs <- vapply(split(t, t$annee), comparer, numeric(2))
print(c(exercices = ncol(erreurs), transitions = nrow(t), apply(erreurs, 1, max)))
