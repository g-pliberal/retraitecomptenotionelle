# Présenter le site en vingt minutes

Ce document est écrit pour quelqu'un qui présente le site sans l'avoir vu.
Il dit dans quel ordre ouvrir les pages, ce qu'il y a à montrer sur chacune,
ce qu'il faut dire, et ce qu'on va vous demander.

**Ses chiffres sont ceux que le site affiche**, et `tests/test_parcours.py`
l'exige : il rejoue les adresses données plus bas, rend chaque page, et
compare tout montant et tout pourcentage écrits ici à ce que le lecteur verra.
Le document a d'abord porté les chiffres d'une matinée, figés dans un fichier
que rien ne relisait ; le modèle a bougé quatre fois dans la journée, et le
parcours annonçait une baisse de salaire là où l'écran montrait une hausse de
trois cents euros. Un chiffre qui dérive fait donc échouer la suite, et
nomme sa ligne.

## Avant de partir

- **L'adresse à ouvrir, et la seule :**
  <https://g-pliberal.github.io/retraitecomptenotionelle/>. Ne pas présenter
  depuis `partiliberalfrancais.fr/retraite/` : cette copie a un jour et demi
  de retard, et il lui manque le pilier capitalisé.
- **Il faut le réseau.** Le site pèse moins d'un mégaoctet et se charge en
  une seconde, mais une copie ouverte depuis le disque ne fonctionne pas : le
  navigateur refuse de charger les données en local. Prévoir un partage de
  connexion depuis un téléphone si la salle n'a pas de wifi.
- **Régler le zoom du navigateur à 125 % ou 150 %** avant de projeter, et
  tester les quatre adresses de la section « Quatre carrières prêtes à cliquer »
  une fois, chez soi, pour les avoir dans l'historique.
- **Tout se calcule dans le navigateur.** Rien n'est envoyé, rien n'est
  conservé : on peut le dire en salle, et taper une vraie carrière sans gêne.
- **Le site n'a aucune valeur officielle**, et il le dit en bas de chaque
  page. Si quelqu'un veut ses droits réels, c'est info-retraite.fr.

## Un diaporama pour les adhérents, hors ligne

`proposition/docs/presentation_adherents_novembre_2026.pptx` n'est pas ce parcours : il
explique la réforme elle-même à des adhérents qui la découvrent, sans montrer
le site. Trente diapositives, en six chapitres qu'un sommaire annonce :
pourquoi changer (le constat, le schéma des flux d'aujourd'hui, la dépense de
pensions de onze pays d'Europe) ; comment ça marche (les trois gestes et le
nom savant du compte, un exemple chiffré, la revalorisation, les cinq pays
qui ont ce compte) ; ce qui change pour vous, mesure par mesure ; les comptes
(qui finance quoi, le schéma des flux de la réforme, les parts de PIB avant
et après, les prélèvements qui baissent et celui qui monte) ; le calendrier ;
en parler sans se tromper. Sous chaque diapositive, les notes du présentateur
disent quoi dire, et quoi ne pas dire. Il ne dépend d'aucun réseau. Ouvrir en
mode présentateur pour lire les notes.

**La version à montrer est la dernière** :
`proposition/docs/presentation_adherents_corrigee_1er_janvier_2027.pptx`, vingt-sept
diapositives. C'est celle de la réunion du 17 novembre, dont les chiffres
et les notes ont été refaits sur le modèle au 1er janvier 2027 et sur les
décisions prises ce jour-là (note `186/2027-01-01-presentation-refaite.md`, qui
dit d'où vient chaque chiffre). Les deux autres, ci-dessus et ci-dessous,
datent du 10 novembre.

**Une version de dix minutes**,
`proposition/docs/presentation_adherents_10_minutes_novembre_2026.pptx`, en garde neuf
diapositives : les quatre idées, le constat, les trois gestes, l'exemple
chiffré, la revalorisation, les pensions en cours, les parts de PIB avant et
après. Sous chacune, le texte à dire, minuté, puis ce qu'il faut répondre si
on interroge.

**Il suit les décisions du programme arrêtées au 10 novembre 2026**
(`proposition/docs/feuille_de_route_programme.md`), et non le site, qui ne les montre pas
encore toutes : la rente à deux des couples mariés et l'apport pour un premier
logement n'y sont pas. Comme la version de dix minutes, il date d'avant le
calcul du 1er janvier 2027, où les recettes suivent le calendrier des caisses
(décisions 154 à 156) : leurs chiffres sont à refaire. Ses
chiffres de flux et de parts de PIB sont ceux de la page Coût, relus le
10 novembre 2026. Aucun test ne relit un fichier binaire : il porte sa date
dans son nom pour cette raison, et se refait quand le programme bouge. Il
remplace le diaporama du 20 septembre 2026, qui reprenait ce parcours en
captures d'écran, à ses chiffres de ce matin-là.

## L'idée en une phrase

Un compte à votre nom, en euros. Chaque cotisation y est inscrite, le compte
est revalorisé chaque année au rythme des salaires du pays, et au départ la
pension est le solde divisé par le nombre d'années qu'il vous reste à vivre
en moyenne. Pas de trimestres, pas de barèmes, pas de surprise. Rien n'est
placé : les cotisations de l'année paient les pensions de l'année, c'est
toujours la répartition. C'est le système de la Suède, de l'Italie, de la
Pologne et de la Lettonie.

## Le parcours, page par page

La barre du haut range ses onglets en trois groupes : ceux de l'électeur
(Programme, Simuler, Coût, Pourquoi changer), ceux qui font connaître le
programme (Partager, Le saviez-vous ?), puis, derrière l'étiquette « Pour
vérifier » — un bouton, sur un téléphone —, ceux qui prouvent (Les
régimes de retraite, Carrières types, Droits non cotisés, Méthode et sources).
Le parcours ci-dessous en montre six, dans l'ordre, et laisse les autres pour les questions.

### 1. Programme — trois minutes

C'est l'accueil. Descendre lentement, sans rien cliquer.

- Le titre, puis les **cartes numérotées** : 1 compte à votre nom, en euros ;
  <!--chiffre:mesure(parametre?nom=taux_capitalisation_obligatoire)-->5<!--/--> % du salaire placés à votre nom ; <!--chiffre:mesure(parametre?nom=garantie_vieillesse_mensuelle+allocation_isolement_mensuelle)-->1 050<!--/--> € par mois au
  minimum pour qui vit seul, <!--chiffre:mesure(parametre?nom=garantie_vieillesse_mensuelle)-->800<!--/--> € chacun en couple ; vos enfants et petits-enfants auront
  leur retraite ; 1 règle fixée une fois pour toutes ; à cotisation égale, les
  mêmes droits pour tous.
- **« Comment ça marche, en trois gestes »** : on inscrit, on revalorise, on
  divise. C'est la phrase de la section précédente, et c'est tout le modèle.
- Le tableau **« Le plancher regarde chacun, pas le couple »** : à 300 € et
  1 500 € de pension dans un couple, l'ASPA ne sert rien, la garantie sert
  <!--chiffre:mesure(garantie_foyer?pension=300&conjoint=1500)-->500<!--/--> € au premier. C'est l'exemple le plus parlant de la page.
- Le tableau **« Ce que cela change »** : huit lignes, aujourd'hui contre le
  programme. Deux à lire à voix haute : « Changer de métier : changer de
  régime, et de règle de calcul → rien, le compte est le même » et « Tenir
  l'équilibre : une réforme tous les huit ans en moyenne → un chiffre publié
  chaque année ». Et une à ne pas sauter, parce que la salle la cherche :
  « Votre retraite : ce que votre régime promet → de l'ordre d'un cinquième à
  un quart de moins, en médiane ». La première des « Vos questions », « Ma
  retraite va-t-elle baisser ? », en donne le détail : <!--chiffre:valeur(moteur/donnees.json:bilan_equilibre.ecarts_medians.a_venir*-100)-->19<!--/--> % pour qui n'est
  pas encore à la retraite, <!--chiffre:valeur(moteur/donnees.json:bilan_equilibre.ecarts_medians.a_venir_volontaire*-100)-->12<!--/--> % s'il place les <!--chiffre:mesure(parametre?nom=taux_capitalisation_volontaire)-->cinq<!--/--> points rendus, <!--chiffre:valeur(moteur/donnees.json:bilan_equilibre.ecarts_medians.deja_liquidees*-100)-->27<!--/--> % sur
  la pension d'aujourd'hui d'un retraité, garantie vieillesse comprise.
- Le bloc « Et vous, ça donne combien ? » en haut de page est un raccourci
  vers le simulateur : on peut y saisir une date de naissance et un statut et
  cliquer « Calculer », ça ouvre la page Simuler déjà remplie. Le parcours
  passe plutôt par l'onglet, pour montrer la page entière.

### 2. Simuler — six minutes, c'est le cœur

Onglet **Simuler**. L'exemple est déjà rempli, celui d'un jeune actif : né
en janvier 2000, premier emploi en janvier 2021 comme salarié du privé non
cadre, 2 800 € net par mois, départ en janvier 2064 à 64 ans. **Cliquer
« Calculer les quatre systèmes »** sans rien changer.

Quatre lignes apparaissent, une par système. Chaque ligne a deux chiffres :
à gauche le salaire net pendant qu'on cotise, à droite la pension nette,
tout en euros d'aujourd'hui, par mois. Ce que l'exemple donne :

| Système | Pension nette par mois | Écart au système actuel |
|---|---|---|
| 1. Système de répartition actuel | <!--chiffre:mesure(simulateur?systeme=1&montants=net)-->2 730<!--/--> € | référence |
| 2. Ce que vous avez cotisé, part salariale seule | <!--chiffre:mesure(simulateur?systeme=2&montants=net)-->666<!--/--> € | <!--chiffre:mesure(simulateur?systeme=2&quoi=ecart&montants=net)-->-75,6<!--/--> % |
| 3. Ce que vous avez cotisé, part salariale + patronale | <!--chiffre:mesure(simulateur?systeme=3&montants=net)-->1 647<!--/--> € | <!--chiffre:mesure(simulateur?systeme=3&quoi=ecart&montants=net)-->-39,7<!--/--> % |
| 4. La proposition du Parti libéral français | <!--chiffre:mesure(simulateur?systeme=4&montants=net)-->1 976<!--/--> € | <!--chiffre:mesure(simulateur?systeme=4&quoi=ecart&montants=net)-->-27,6<!--/--> % |

Comment les lire, et c'est la chose la plus importante de la présentation :

- **Le système 1 est la référence** : le droit en vigueur, minima et
  majorations compris, recalculé règle par règle sur cette carrière. Sa ligne
  porte un troisième chiffre, et il vaut d'être lu à voix haute :
  **financé, <!--chiffre:mesure(simulateur?systeme=1&quoi=finance&montants=net)-->2 328<!--/--> €**, soit <!--chiffre:mesure(simulateur?systeme=1&quoi=financee&montants=net)-->85<!--/--> % de ce qu'il
  promet. Le reste attend des cotisations que personne n'a versées. La barre
  sous la ligne le montre, et la page Pourquoi changer le chiffre.
- **Les systèmes 2 et 3 ne sont pas des propositions.** Ce sont des calculs
  théoriques, que personne ne propose : la même carrière recalculée depuis <!--chiffre:mesure(parametre?nom=annee_debut_repartition)-->1941<!--/--> comme si le compte
  avait toujours existé, avec la seule part salariale (2), puis les deux parts
  (3). L'écart entre 2 et 3 mesure exactement une chose : ce que verse
  l'employeur. Ne pas s'attarder sur le 2.
- **Le système 4 est la proposition**, et il se lit contre le 3 : même
  compte jusqu'à l'entrée de ses caisses, en 2030 pour ce salarié, puis <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> % pour tous, <!--chiffre:mesure(parametre?nom=taux_capitalisation_obligatoire)-->5<!--/--> % capitalisés par-dessus, <!--chiffre:mesure(parametre?nom=taux_capitalisation_volontaire)-->5<!--/--> %
  rendus que l'exemple suppose replacés au même endroit, et une garantie
  vieillesse payée par l'impôt. Son grand nombre est annoncé « retraite
  jusqu'à » : c'est le seul des quatre qui dépende d'une décision de
  l'assuré. La ligne sous lui écrit le plancher — répartition plus rente
  capitalisée obligatoire, touché sans rien ajouter — puis ce que les <!--chiffre:mesure(parametre?nom=taux_capitalisation_volontaire)-->cinq<!--/-->
  points rendus ajoutent si on les place, sur un pilier sans risque.
- **Pourquoi la proposition sert moins que le système actuel sur cet
  exemple :** parce que le système actuel sert à ce salarié plus que ce qu'il
  a cotisé — c'est ce que la page Droits non cotisés chiffre. Ces pensions
  sont calculées avant le réglage annuel du système, que la page Carrières
  types explique, et ce réglage ne joue pas en faveur de la proposition :
  voir plus bas, la question viendra.

Puis, sous les quatre lignes, le bloc **« Et pendant que vous cotisez »** :
une réforme change aussi la fiche de paie. Sur l'exemple, le salaire net
mensuel passe de <!--chiffre:mesure(simulateur?systeme=1&quoi=salaire&montants=net)-->2 380<!--/--> € à <!--chiffre:mesure(simulateur?systeme=4&quoi=salaire&montants=net)-->2 550<!--/--> €, soit **<!--chiffre:mesure(simulateur?systeme=4&quoi=gain&montants=net)-->+170<!--/--> € par mois** à coût du
travail inchangé pour l'employeur, **à partir de 2030** : l'Agirc-Arrco entre alors
au compte, et la cotisation tombe à <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %. D'ici là, c'est <!--chiffre:mesure(simulateur?quoi=gain_avant&montants=net)-->+73<!--/--> € par mois. En tout, <!--chiffre:mesure(simulateur?quoi=gain_cumule&montants=net)-->+109 676<!--/--> € sur
les <!--chiffre:mesure(simulateur?quoi=annees&montants=net)-->38<!--/--> années qui restent avant le départ. C'est le net plein : en 2030, la
proposition prélève <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal+taux_capitalisation_obligatoire)-->23<!--/--> %
pour la retraite et rien d'autre, quand le droit en vigueur en prélève <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=total)-->28<!--/-->.
Celui qui verse en plus les <!--chiffre:mesure(parametre?nom=taux_capitalisation_volontaire)-->5<!--/--> % volontaires retrouve l'effort d'aujourd'hui,
et c'est l'hypothèse que la ligne 4 retient. C'est un argument que personne
n'attend d'un simulateur de retraite : le montrer.

Tout ce qui suit sur la page est replié sous « Pour aller plus loin » : le
détail du calcul, d'où vient l'écart, qui verse la cotisation, le pilier
capitalisé. Ne rien ouvrir sauf si on le demande. En bas de page, le
résultat complet est consultable en JSON.

**L'adresse de la page contient toute la saisie.** Après un calcul, on peut
la copier et l'envoyer : celui qui l'ouvre retrouve la même simulation.
C'est ainsi que sont faites les quatre adresses ci-dessous.

### Quatre carrières prêtes à cliquer

Chaque adresse ouvre le simulateur avec la carrière déjà calculée. Les deux
premières sont nées en janvier 1975 et partent en janvier 2039 à 64 ans, la
troisième est née en 2000, la quatrième est déjà à la retraite. La proposition,
dont l'âge légal est de <!--chiffre:mesure(parametre?nom=age_legal_liberal)-->65<!--/--> ans, fait partir les trois premières un an plus
tard : le site le dit sous les résultats. Les montants sont
nets, par mois, en euros de <!--chiffre:mesure(parametre?nom=annee_euros_constants)-->2026<!--/-->.

**Au SMIC toute sa vie**, salarié du privé non cadre depuis 1996 à 1 443 €
net :
<https://g-pliberal.github.io/retraitecomptenotionelle/simuler/#naissance=1975-01-01&debut=1996-01-01&statut=salarie_prive_non_cadre&salaire=1443&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01>

| Système | Pension nette par mois | Écart |
|---|---|---|
| 1. Actuel | <!--chiffre:mesure(simulateur?systeme=1&naissance=1975-01-01&debut=1996-01-01&statut=salarie_prive_non_cadre&salaire=1443&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01)-->1 330<!--/--> € | référence |
| 3. Ce qui a été cotisé, deux parts | <!--chiffre:mesure(simulateur?systeme=3&naissance=1975-01-01&debut=1996-01-01&statut=salarie_prive_non_cadre&salaire=1443&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01)-->1 059<!--/--> € | <!--chiffre:mesure(simulateur?systeme=3&quoi=ecart&naissance=1975-01-01&debut=1996-01-01&statut=salarie_prive_non_cadre&salaire=1443&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01)-->-20,3<!--/--> % |
| 4. La proposition | <!--chiffre:mesure(simulateur?systeme=4&naissance=1975-01-01&debut=1996-01-01&statut=salarie_prive_non_cadre&salaire=1443&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01)-->1 325<!--/--> € | <!--chiffre:mesure(simulateur?systeme=4&quoi=ecart&naissance=1975-01-01&debut=1996-01-01&statut=salarie_prive_non_cadre&salaire=1443&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01)-->-0,3<!--/--> % |

À montrer avec le plancher en tête : la garantie vieillesse, <!--chiffre:mesure(parametre?nom=garantie_vieillesse_mensuelle+allocation_isolement_mensuelle)-->1 050<!--/--> € brut
pour une personne seule dès <!--chiffre:mesure(constante?de=moteur/js/regimes.js&nom=MinimumVieillesse.AGE_OUVERTURE)-->65<!--/--> ans. Sous la proposition, cette carrière part
à <!--chiffre:mesure(parametre?nom=age_legal_liberal)-->65<!--/--> ans, avec une année de cotisation en plus et un diviseur plus petit, et
sa pension passe au-dessus du plancher : la garantie ne lui sert rien. Le
dépliant « Le système 4 : un taux pour tous, et une garantie payée par
l'impôt », sous les résultats, en donne la règle.

**Fonctionnaire titulaire de l'État**, entré en septembre 1998, 3 000 € net :
<https://g-pliberal.github.io/retraitecomptenotionelle/simuler/#naissance=1975-01-01&debut=1998-09-01&statut=fonctionnaire_etat&salaire=3000&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01>

| Système | Pension nette par mois | Écart |
|---|---|---|
| 1. Actuel | <!--chiffre:mesure(simulateur?systeme=1&naissance=1975-01-01&debut=1998-09-01&statut=fonctionnaire_etat&salaire=3000&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01)-->2 730<!--/--> € | référence |
| 3. Ce qui a été cotisé, deux parts | <!--chiffre:mesure(simulateur?systeme=3&naissance=1975-01-01&debut=1998-09-01&statut=fonctionnaire_etat&salaire=3000&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01)-->3 049<!--/--> € | <!--chiffre:mesure(simulateur?systeme=3&quoi=ecart&naissance=1975-01-01&debut=1998-09-01&statut=fonctionnaire_etat&salaire=3000&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01)-->11,7<!--/--> % |
| 4. La proposition | <!--chiffre:mesure(simulateur?systeme=4&naissance=1975-01-01&debut=1998-09-01&statut=fonctionnaire_etat&salaire=3000&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01)-->2 515<!--/--> € | <!--chiffre:mesure(simulateur?systeme=4&quoi=ecart&naissance=1975-01-01&debut=1998-09-01&statut=fonctionnaire_etat&salaire=3000&unite_revenu=euros_mois&montants=net&liquidation=2039-01-01)-->-7,9<!--/--> % |

C'est le cas qu'on attend au tournant, et il faut savoir le dire : l'État
employeur verse pour ses fonctionnaires bien au-delà de ce qu'un employeur
privé verse (jusqu'à <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2026&regime=fonction_publique_etat)-->82<!--/--> % du traitement en 2026). Mais ce taux n'est pas une
cotisation : il paie toutes les pensions de l'année, celles de La Poste et
d'Orange, l'invalidité, les majorations pour enfants, les départs anticipés.
Le compte n'en reçoit que la part que la Cour des comptes rattache à la
retraite de l'agent lui-même, un peu plus de la moitié. C'est encore bien plus
que ce qu'un employeur privé verse, et le compte rend ici plus que le régime ne
sert. La proposition ne garde pas ce taux après 2026 : elle ramène tout le
monde au même. Si la salle demande ce que donnerait le taux entier : plus
encore, mais ce serait porter au compte de l'agent ce que l'État verse pour
d'autres.

**Née en 2000, salariée du privé au salaire moyen**, 2 751 € net, entrée en
septembre 2022, départ en janvier 2064 à 64 ans :
<https://g-pliberal.github.io/retraitecomptenotionelle/simuler/#naissance=2000-01-01&debut=2022-09-01&statut=salarie_prive_non_cadre&salaire=2751&unite_revenu=euros_mois&montants=net&liquidation=2064-01-01>

| Système | Pension nette par mois | Écart |
|---|---|---|
| 1. Actuel | <!--chiffre:mesure(simulateur?systeme=1&naissance=2000-01-01&debut=2022-09-01&statut=salarie_prive_non_cadre&salaire=2751&unite_revenu=euros_mois&montants=net&liquidation=2064-01-01)-->2 495<!--/--> € | référence |
| 3. Ce qui a été cotisé, deux parts | <!--chiffre:mesure(simulateur?systeme=3&naissance=2000-01-01&debut=2022-09-01&statut=salarie_prive_non_cadre&salaire=2751&unite_revenu=euros_mois&montants=net&liquidation=2064-01-01)-->1 565<!--/--> € | <!--chiffre:mesure(simulateur?systeme=3&quoi=ecart&naissance=2000-01-01&debut=2022-09-01&statut=salarie_prive_non_cadre&salaire=2751&unite_revenu=euros_mois&montants=net&liquidation=2064-01-01)-->-37,2<!--/--> % |
| 4. La proposition | <!--chiffre:mesure(simulateur?systeme=4&naissance=2000-01-01&debut=2022-09-01&statut=salarie_prive_non_cadre&salaire=2751&unite_revenu=euros_mois&montants=net&liquidation=2064-01-01)-->1 888<!--/--> € | <!--chiffre:mesure(simulateur?systeme=4&quoi=ecart&naissance=2000-01-01&debut=2022-09-01&statut=salarie_prive_non_cadre&salaire=2751&unite_revenu=euros_mois&montants=net&liquidation=2064-01-01)-->-24,3<!--/--> % |

C'est la carrière qui cotise presque entièrement après la bascule : la
rente capitalisée y pèse le plus, et c'est des quatre exemples celui où le
système 4 devance le plus le 3. Rappeler que le système 1 de cette génération est celui
que le Conseil d'orientation des retraites projette en déficit de <!--chiffre:mesure(coefficient?scenario=1&en=manque)-->16<!--/--> % de la
facture en <!--chiffre:mesure(coefficient?scenario=1&quoi=annee)-->2070<!--/--> : la colonne de référence n'est pas un point fixe.

**Déjà à la retraite**, salarié du privé à 1,2 fois le salaire moyen, parti en
avril 2017 à 62 ans :
<https://g-pliberal.github.io/retraitecomptenotionelle/simuler/#situation=retraite&saisie_par=revenu&naissance=1955-03-01&debut=1975-09-01&statut=salarie_prive_non_cadre&salaire=1.2&unite_revenu=moyen&montants=net&liquidation=2017-04-01>

| Système | Pension nette par mois | Écart |
|---|---|---|
| 1. Actuel | <!--chiffre:mesure(simulateur?systeme=1&situation=retraite&saisie_par=revenu&naissance=1955-03-01&debut=1975-09-01&statut=salarie_prive_non_cadre&salaire=1.2&unite_revenu=moyen&montants=net&liquidation=2017-04-01)-->2 388<!--/--> € | référence |
| 3. Ce qui a été cotisé, deux parts | <!--chiffre:mesure(simulateur?systeme=3&situation=retraite&saisie_par=revenu&naissance=1955-03-01&debut=1975-09-01&statut=salarie_prive_non_cadre&salaire=1.2&unite_revenu=moyen&montants=net&liquidation=2017-04-01)-->1 732<!--/--> € | <!--chiffre:mesure(simulateur?systeme=3&quoi=ecart&situation=retraite&saisie_par=revenu&naissance=1955-03-01&debut=1975-09-01&statut=salarie_prive_non_cadre&salaire=1.2&unite_revenu=moyen&montants=net&liquidation=2017-04-01)-->-27,5<!--/--> % |
| 4. La proposition | <!--chiffre:mesure(simulateur?systeme=4&situation=retraite&saisie_par=revenu&naissance=1955-03-01&debut=1975-09-01&statut=salarie_prive_non_cadre&salaire=1.2&unite_revenu=moyen&montants=net&liquidation=2017-04-01)-->1 715<!--/--> € | <!--chiffre:mesure(simulateur?systeme=4&quoi=ecart&situation=retraite&saisie_par=revenu&naissance=1955-03-01&debut=1975-09-01&statut=salarie_prive_non_cadre&salaire=1.2&unite_revenu=moyen&montants=net&liquidation=2017-04-01)-->-28,2<!--/--> % |

La ligne 4 donne le montant où sa pension arrive, pas ce qu'on lui verse
l'année de la réforme : elle y va par étapes. Ne pas s'arrêter à ce chiffre, et
montrer la courbe **« Votre pension, année après année »**, ouverte juste sous
le résumé : le système actuel y est plat, la proposition descend jusqu'à la fin
des étapes, puis remonte avec les salaires. La question viendra : la réponse,
chiffrée, est plus bas.

Si quelqu'un veut sa propre carrière : le plus exact est son relevé de
carrière, le PDF d'info-retraite.fr, à déposer en tête du formulaire — le
simulateur l'écrit année par année. Sans relevé : la naissance et le départ,
le statut dans la liste (<!--chiffre:entrees(moteur/donnees.json:affiliations)-->quatre-vingt-treize<!--/-->, du salarié du privé au député), le
revenu net mensuel. « Ajouter une période » permet un deuxième métier ou une
interruption, « Retirer cette période » l'enlève, et « Réinitialiser » ramène
l'exemple. Ne pas ouvrir « Options de modélisation » en salle.

### 3. Carrières types — trois minutes

Onglet **Carrières types**. Une grille : <!--chiffre:entrees(moteur/donnees.json:agregats.cas_types.cas)-->treize<!--/--> carrières en lignes, <!--chiffre:entrees(moteur/donnees.json:agregats.cas_types.generations)-->sept<!--/-->
générations en colonnes, de <!--chiffre:valeur(moteur/donnees.json:agregats.cas_types.generations.0)-->1940<!--/--> à <!--chiffre:valeur(moteur/donnees.json:agregats.cas_types.generations.-1)-->2000<!--/-->. Chaque case dit ce que la pension
deviendrait, par rapport à aujourd'hui, pour la même carrière. Rouge :
moins. Vert : plus.

Trois choses à montrer :

- Les deux cartes en tête : la carrière la mieux traitée (militaire non
  officier, <!--chiffre:valeur(moteur/donnees.json:agregats.cas_types.resultats.militaire|2000.variations.notionnel_liberal*100)-->+13<!--/--> % pour la génération 2000) et la moins bien traitée (carrière
  interrompue, <!--chiffre:valeur(moteur/donnees.json:agregats.cas_types.resultats.carriere_interrompue|2000.variations.notionnel_liberal*100)-->-35<!--/--> %), et l'écart qui les sépare. Dire aussitôt
  d'où vient le premier : le droit en vigueur laisse ce militaire partir à
  <!--chiffre:valeur(moteur/donnees.json:agregats.cas_types.cas.code=militaire.ages.-1)-->48,5<!--/--> ans, après vingt-sept ans et demi de services, et la proposition
  le fait servir jusqu'à <!--chiffre:mesure(parametre?nom=age_legal_liberal)-->65<!--/--> ans —
  une pension mensuelle bien plus forte, servie <!--chiffre:difference(mesure:parametre?nom=age_legal_liberal;valeur:moteur/donnees.json:agregats.cas_types.cas.code=militaire.ages.-1)-->seize ans et demi<!--/--> plus tard.
- La ligne **« Fonctionnaire sédentaire (catégorie B) »**, qui va de <!--chiffre:valeur(moteur/donnees.json:agregats.cas_types.resultats.fonctionnaire_sedentaire|1940.variations.notionnel_liberal*100)-->-58<!--/--> %
  pour la génération 1940 à <!--chiffre:valeur(moteur/donnees.json:agregats.cas_types.resultats.fonctionnaire_sedentaire|1970.variations.notionnel_liberal*100)-->-7<!--/--> % pour la génération 1970 : la même règle
  donne des résultats très éloignés selon ce que l'État a versé à chaque
  époque, et le compte n'en reçoit que la part que la Cour des comptes
  rattache à la retraite de l'agent.
- Le sélecteur « Système affiché » : la grille se réécrit pour le système 2
  ou le 3, ce qui montre ce que chaque ingrédient déplace.

**La question qui vient à coup sûr : « tout est rouge, donc les pensions
baissent ? »** Oui, par rapport à ce que le système actuel promet, et
l'accueil le dit lui-même : de l'ordre d'un cinquième à un quart en médiane. Ne
pas le nier — le site a cessé de le faire le 23 septembre 2026. La page le dit
à sa façon dans son deuxième paragraphe, à lire tel quel : ces pourcentages
se lisent contre une promesse, celle que le système actuel fait à la même
carrière. Ce que la grille mesure le plus sûrement est l'écart entre ses
lignes : ce qu'un militaire touche de plus ou de moins qu'un artisan, à
cotisation égale. Le niveau général dépend aussi d'un réglage annuel, le
coefficient d'équilibre, que le modèle calcule mais n'applique jamais.
**Ne pas promettre de marge** : pour la proposition, ce coefficient
descend à <!--chiffre:mesure(coefficient?scenario=6&quoi=minimum)-->0,86<!--/--> au plus bas, en <!--chiffre:mesure(coefficient?scenario=6&quoi=annee_minimum)-->2026<!--/-->, et vaut <!--chiffre:mesure(coefficient?scenario=6)-->1,086<!--/--> en <!--chiffre:mesure(coefficient?scenario=6&quoi=annee)-->2070<!--/--> ; appliqué,
il abaisserait les cases d'autant les années où il est sous un, et la page le dit
dans la phrase qui suit, quelle que soit sa dernière année. C'est le coût de la transition : les premières
années, les pensions ne baissent que par étapes ; à partir de 2030, la caisse paie
celles de l'ancien système avec <!--chiffre:difference(mesure:fiche?exemple=salaire_moyen&quoi=total;mesure:parametre?nom=taux_cotisation_liberal)-->dix<!--/--> points de cotisation en moins. Ce qu'on
peut dire, et qui est vrai : le système actuel est à <!--chiffre:mesure(coefficient?scenario=1)-->0,84<!--/--> en <!--chiffre:mesure(coefficient?scenario=1&quoi=annee)-->2070<!--/--> et
descend, la proposition remonte, et son manque se résorbe à mesure que les
pensions de l'ancien système s'éteignent. Ne pas dire qu'elle « se règle chaque
année » : rien ne l'applique, et aucune décision du programme ne le prévoit. La
page Coût le chiffre. Jusqu'au 20 septembre au matin, la page affirmait l'inverse, en
texte fixe ; la phrase est désormais calculée.

### 4. Coût — trois minutes

Onglet **Coût**. Trois chiffres en tête, à lire dans l'ordre :

| | |
|---|---|
| Versé aux retraités en <!--chiffre:mesure(repere?chemin=/cout&rang=1&quoi=etiquette)-->2025<!--/--> | <!--chiffre:mesure(repere?chemin=/cout&rang=1)-->422<!--/--> Md € à <!--chiffre:mesure(repere?chemin=/cout&rang=1&quoi=precision)-->17,3<!--/--> millions de personnes |
| Encaissé pour le payer | <!--chiffre:mesure(repere?chemin=/cout&rang=2)-->417<!--/--> Md €, cotisations et impôts |
| Manquant | <!--chiffre:mesure(repere?chemin=/cout&rang=3)-->5,1<!--/--> Md €, soit <!--chiffre:mesure(repere?chemin=/cout&rang=3&quoi=precision)-->1,2<!--/--> % de la facture |

Puis le paragraphe « En clair » : sans rien changer, il manquerait <!--chiffre:mesure(coefficient?scenario=1&en=manque)-->16<!--/--> % de la
facture en <!--chiffre:mesure(coefficient?scenario=1&quoi=annee)-->2070<!--/-->. La proposition prélèverait moins, et
verserait moins : la page donne les deux montants de l'année de la bascule,
garantie vieillesse comprise. Ce n'est pas la théorie d'un compte notionnel,
qui verse exactement ce qui rentre : la note sous les trois cartes sépare les
deux.

Deux graphiques, qui se lisent au survol :

- **« La retraite coûte-t-elle plus qu'elle ne rapporte ? »** : ce qui sort
  et ce qui rentre depuis 1959, en part du PIB, et à partir de <!--chiffre:mesure(parametre?nom=annee_bascule)-->2026<!--/--> ce que la
  proposition coûterait et encaisserait. Sources : DREES puis Conseil
  d'orientation des retraites, et c'est lui qui projette.
- **« Qui paie ? »** : les salaires pour <!--chiffre:mesure(somme_postes?serie=structure_ressources_retraite.csv&annee=2025&postes=cotisations|contribution_equilibre_etat)-->77<!--/--> %, et l'impôt, dont la part a
  doublé en vingt ans, de <!--chiffre:mesure(somme_postes?serie=structure_ressources_retraite.csv&annee=2004&postes=impots_et_taxes)-->7<!--/--> % en 2004 à <!--chiffre:mesure(somme_postes?serie=structure_ressources_retraite.csv&annee=2025&postes=impots_et_taxes)-->15<!--/--> % en 2025.

Chaque graphique a un bouton « Partager » qui le télécharge en image. Le
reste de la page est replié : le détail des dépenses depuis 1959, le
coefficient d'équilibre, la dette, ce que coûte la garantie vieillesse,
les réserves à lire avant de citer ces chiffres. Ouvrir « Ce que coûte la
garantie vieillesse » seulement si on demande combien coûte le plancher.

### 4 bis. Pourquoi changer — deux minutes, si on a le temps

Onglet **Pourquoi changer**. La page est arrivée après ce parcours, et elle
change l'ordre des arguments : elle ne compare pas deux systèmes, elle dit ce
que le système actuel prend et ce qu'il ne rendra pas. Trois chiffres en
tête, dans cet ordre :

| | |
|---|---|
| Prélevé chaque mois sur un salaire moyen | <!--chiffre:mesure(repere?chemin=/risque&rang=1)-->908<!--/--> €, cotisation salariale et patronale réunies |
| De votre pension promise, que vos cotisations ne paient pas | <!--chiffre:mesure(repere?chemin=/risque&rang=2)-->29<!--/--> %, à la charge de quelqu'un d'autre |
| Des pensions de <!--chiffre:mesure(repere?chemin=/risque&rang=3&quoi=etiquette)-->2070<!--/-->, sans recettes pour les payer | <!--chiffre:mesure(repere?chemin=/risque&rang=3)-->16<!--/--> % |

Le <!--chiffre:mesure(repere?chemin=/risque&rang=1)-->908<!--/--> € est le chiffre qui porte : c'est le premier poste de la fiche de
paie, avant l'impôt sur le revenu et avant la maladie, et plus de quatre cent
mille euros sur une carrière au salaire moyen. Le tableau qui suit le décline
du SMIC au double du salaire moyen.

Le reste de la page est replié, et deux dépliants valent d'être nommés si la
question vient : « La promesse a déjà été rompue », qui aligne 1993, 2003,
2010, 2014 et 2023, et « Il n'y a pas de problème », qui répond une par une
aux huit objections du discours rassuriste. La page cite ses sources en bas.

Si le temps manque, garder cette page pour les questions : elle répond seule
à « pourquoi changer ? ».

### 5. Droits non cotisés — deux minutes

Onglet **Droits non cotisés**. La page qui explique les écarts du
simulateur : ce que le système actuel verse sans que personne l'ait cotisé.
Trois chiffres :
<!--chiffre:entrees(moteur/donnees.json:avantages.avantages?famille!=ecarts_structurels&fin=None)-->56<!--/--> dispositifs en vigueur, du minimum vieillesse à la bonification du
cinquième ; <!--chiffre:valeur(moteur/donnees.json:agregats.avantages.annees.-1.gratuit/1000)-->100,4<!--/--> Md € en <!--chiffre:valeur(moteur/donnees.json:agregats.avantages.annees.-1.annee)-->2024<!--/--> pour les 23 que le modèle sait chiffrer, dont
<!--chiffre:valeur(moteur/donnees.json:agregats.avantages.annees.-1.lignes.reversion/1000)-->38,3<!--/--> Md € de réversion, qui est lue et non calculée ; <!--chiffre:valeur(moteur/donnees.json:agregats.avantages.annees.-1.anticipee/1000)-->8,2<!--/--> Md € de pensions
servies avant l'âge légal. La page dit que ces deux montants sont des
planchers. Le graphique du haut compte les dispositifs année par année depuis
1831, où il n'y en avait qu'un.

Deux comptes se croisent sur cette page, et il vaut mieux le savoir avant
qu'on le demande : **<!--chiffre:entrees(moteur/donnees.json:avantages.avantages?famille!=ecarts_structurels&fin=None)-->56<!--/--> dispositifs sont en vigueur aujourd'hui**, et le
tableau du bas en recense **<!--chiffre:entrees(moteur/donnees.json:avantages.avantages)-->64<!--/--> dispositifs** depuis 1831, ceux d'hier
compris. Les 23 que le modèle chiffre se comptent sur les <!--chiffre:entrees(moteur/donnees.json:avantages.avantages)-->64<!--/-->.

### 6. Méthode et sources — deux minutes, pour finir

Onglet **Méthode et sources** : les trois opérations, en une phrase chacune,
puis « Qu'est-ce qui décide du résultat ? ». On peut s'arrêter au titre.

Puis descendre, par-dessus « Pour aller plus loin », jusqu'à « D'où viennent
les chiffres », le bon endroit pour conclure : « Rien ici n'est à
croire sur parole. » <!--chiffre:somme(moteur/donnees.json:certification.series.*.valeurs)-->450 167<!--/--> valeurs recontrôlées automatiquement contre le
fichier de l'institution qui les produit, sur <!--chiffre:entrees(moteur/donnees.json:certification.series)-->286<!--/--> séries ; <!--chiffre:entrees(moteur/donnees.json:bulles_des_caisses?role=None)-->67<!--/--> régimes
recensés ; <!--chiffre:valeur(moteur/donnees.json:institutions_citees)-->45<!--/--> institutions citées. Ce compte mesure la
fidélité de la recopie, non la justesse des pensions : si on vous le demande,
la réponse est que les pensions se contrôlent ailleurs, sur les exemples
publiés par les caisses, et que `docs/limites.md` dit lesquels. Le code et
les données sont publics sur GitHub, sous licence libre. La phrase de fin :
vérifiez plutôt que de nous croire.

### Les pages qu'on garde pour les questions

- **Le cumul versé**, dépliant « Ce que chaque système finit par verser » des
  résultats : la même carrière suivie année après année, en cumul, ce qu'on
  aura réellement touché à 75, 86 et 95 ans. Utile si quelqu'un objecte que
  partir plus tôt « rapporte plus ».
- **Partager** : quatre cartes prêtes à publier, au format des réseaux, avec
  leur message rédigé.
- **Le saviez-vous ?** : des règles du système actuel — les seuils, les
  cotisations sans droits, la réversion, les caisses à part —, une carte
  chacune, avec le texte officiel qui la fonde.
- Les sections repliées de chaque page : « Pour aller plus loin », et sur
  l'accueil les treize « Vos questions », dont chacune range derrière sa
  réponse courte le développement qui la traite.

## Les questions à attendre, et où est la réponse

- **« C'est de la capitalisation ? »** Non. Rien n'est placé, les cotisations
  de l'année paient les pensions de l'année. Seuls les <!--chiffre:mesure(parametre?nom=taux_capitalisation_obligatoire)-->5<!--/--> % du pilier
  capitalisé, en plus des <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %, constituent un capital, sur des titres sans
  risque, transmissible. Programme, question « Mon argent sera-t-il placé en
  Bourse ? ».
- **« Les pensions baissent de 30 % ? »** Par rapport à ce que le système
  actuel promet, c'est l'ordre de grandeur, et le site le dit sans détour :
  le tableau de l'accueil et sa première question annoncent de l'ordre d'un
  cinquième à un quart de moins en médiane sur les <!--chiffre:entrees(moteur/donnees.json:agregats.cas_types.cas)-->treize<!--/--> carrières types, retraités
  d'aujourd'hui compris. Ne pas laisser entendre que le réglage annuel
  relèverait les cases : pour la proposition, il les abaisserait, jusqu'à
  <!--chiffre:mesure(coefficient?scenario=6&quoi=minimum&en=manque)-->14<!--/--> % en <!--chiffre:mesure(coefficient?scenario=6&quoi=annee_minimum)-->2026<!--/-->. Le système actuel, lui, est projeté en déficit de <!--chiffre:mesure(coefficient?scenario=1&en=manque)-->16<!--/--> % de
  la facture en <!--chiffre:mesure(coefficient?scenario=1&quoi=annee)-->2070<!--/-->, sans règle qui le règle.
- **« Et moi, qui suis déjà à la retraite ? »** La pension est recalculée sur ce qui
  a été cotisé, et elle y va par étapes, un cinquième par an : la retraite de base
  de 2026 à 2030, la complémentaire Agirc-Arrco de 2030 à 2034, quand sa caisse
  entre au compte. Elle suit ensuite les salaires du pays au lieu des prix. Ouvrir
  la quatrième adresse, et lire la courbe :
  <!--chiffre:mesure(simulateur?quoi=courbe&systeme=4&annee=2026&situation=retraite&saisie_par=revenu&naissance=1955-03-01&debut=1975-09-01&statut=salarie_prive_non_cadre&salaire=1.2&unite_revenu=moyen&montants=net&liquidation=2017-04-01)-->2 287<!--/--> € nets par mois en 2026, <!--chiffre:mesure(simulateur?quoi=courbe&systeme=4&annee=2034&situation=retraite&saisie_par=revenu&naissance=1955-03-01&debut=1975-09-01&statut=salarie_prive_non_cadre&salaire=1.2&unite_revenu=moyen&montants=net&liquidation=2017-04-01)-->1 873<!--/--> € en 2034, puis <!--chiffre:mesure(simulateur?quoi=courbe&systeme=4&annee=2045&situation=retraite&saisie_par=revenu&naissance=1955-03-01&debut=1975-09-01&statut=salarie_prive_non_cadre&salaire=1.2&unite_revenu=moyen&montants=net&liquidation=2017-04-01)-->2 036<!--/--> € à 90 ans, en 2045,
  quand le système actuel promet <!--chiffre:mesure(simulateur?quoi=courbe&systeme=1&annee=2045&situation=retraite&saisie_par=revenu&naissance=1955-03-01&debut=1975-09-01&statut=salarie_prive_non_cadre&salaire=1.2&unite_revenu=moyen&montants=net&liquidation=2017-04-01)-->2 388<!--/--> €, prix déduits. L'écart se referme donc
  avec les années, sans disparaître ici.
- **« Et les petites pensions ? »** Le plancher : <!--chiffre:mesure(parametre?nom=garantie_vieillesse_mensuelle)-->800<!--/--> € par personne plus
  <!--chiffre:mesure(parametre?nom=allocation_isolement_mensuelle)-->250<!--/--> € pour qui vit seul, dès <!--chiffre:mesure(constante?de=moteur/js/regimes.js&nom=MinimumVieillesse.AGE_OUVERTURE)-->65<!--/--> ans, individualisé, payé par l'impôt.
  Programme, tableau du plancher, et Coût, dépliant « Ce que coûte la
  garantie vieillesse ».
- **« Pourquoi le fonctionnaire gagne ? »** Parce que l'État cotise pour lui
  bien plus qu'un employeur privé, et que le compte rend ce qui a été versé.
  Simuler, deuxième adresse, et Carrières types, ligne du fonctionnaire.
- **« On cotise moins, donc on touche moins ? »** <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> + <!--chiffre:mesure(parametre?nom=taux_capitalisation_obligatoire)-->5<!--/--> font <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal+taux_capitalisation_obligatoire)-->23<!--/--> contre <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=total)-->28<!--/-->
  aujourd'hui. Les <!--chiffre:mesure(parametre?nom=taux_capitalisation_volontaire)-->cinq<!--/--> points rendus sont libres ; le simulateur les suppose
  replacés pour comparer à effort égal, et montre ce que ça change sur la
  fiche de paie. Simuler, bloc « Et pendant que vous cotisez ».
- **« D'où viennent les chiffres ? »** INSEE, Conseil d'orientation des
  retraites, DREES, Cnav, Légifrance. Page Méthode et sources, partie du même
  nom, et sous chaque graphique.
- **« C'est officiel ? »** Non, et chaque page le dit en bas. Seule la
  caisse fait foi.
- **« Qui a fait ça ? »** Un outil du Parti libéral français, modèle ouvert,
  code sous Apache 2.0, textes et infographies sous CC BY-SA 4.0. Le dépôt
  est public.

## Ce qu'il vaut mieux ne pas faire en salle

- Taper un salaire sans vérifier l'unité : le champ est en euros nets par
  mois, mais un sélecteur « Unité » permet « × salaire moyen ». Un 2 800
  saisi dans la mauvaise unité est refusé, avec un message clair.
- Ouvrir « Options de modélisation » : neuf règles d'indexation, tables de
  mortalité, projection du COR. C'est juste, et c'est trop pour vingt
  minutes.
- Passer du net au brut : le sélecteur existe, en haut des résultats, et
  toute la page suit. Garder le net, c'est ce que les gens connaissent.
- Chercher une explication au chiffre « coefficient de conversion » ou
  « capital notionnel rétroactif » sous les résultats : ils sont là pour qui
  veut vérifier, pas pour la présentation.
- Présenter depuis un téléphone : la page fonctionne, le chiffre d'abord et le
  reste replié, mais la grille des cas types demande un écran large.
