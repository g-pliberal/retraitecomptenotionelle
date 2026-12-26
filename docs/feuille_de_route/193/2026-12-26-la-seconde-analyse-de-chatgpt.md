# La seconde analyse de ChatGPT : deux régimes fermés manquaient, la retraite des artistes était fausse (26 décembre 2026)

Le propriétaire a donné une seconde analyse de ChatGPT : 71 fiches de régimes et 41 fiches
annexes, en un document et un classeur. Même méthode que pour les précédentes : chaque fiche
cherchée dans les nôtres, chaque écart vérifié dans un texte ou un document officiel.

**Ce que ChatGPT avait, et nous non : deux régimes fermés.** La caisse des transports en commun
de la région lyonnaise et celle du chemin de fer de La Mure. La Cnav paie encore leurs pensions
(états financiers 2025, page 51), et la loi n° 2003-1312 leur donne la garantie de l'État
(article 80, I, 23°). Il restait 53 retraités pour les deux en 2022. Elles ont leur fiche.

**Ce que ses sources ont fait corriger.**

- *Les artistes d'avant 1977* : peintre, compositeur, auteur dramatique. Ils avaient la retraite
  de base des libéraux, que le modèle ne leur donnait pas. Leur complémentaire prélevait 8 % du
  revenu de 1962 à 1980, un taux qu'aucun texte ne porte : c'est la classe d'office, six points
  par an.
- *L'écrivain et le traducteur* n'ont de complémentaire que depuis 2004. Le modèle leur en
  donnait une dès 1977. Ils ont leur statut, « Écrivain ou traducteur ».
- *L'ORTF* : l'Association pour la prévoyance collective paie, et non l'État ; vingt allocataires
  au début de 2024. Notre fiche disait que personne ne les comptait.
- *Les chemins de fer secondaires* : 1 242 retraités fin 2025. Même chose.
- *La Cavimac* date du 1er janvier 2000, et non de 1998. Le régime du *chemin de fer
  franco-éthiopien* est équilibré par la Cnav depuis 2025. Les *artistes-auteurs de Mayotte* sont
  aux complémentaires de l'IRCEC depuis le 23 juillet 2026.

**Ce qui bouge dans le simulateur.** Pensions brutes par an, l'année du départ, au salaire moyen :

| Qui | Avant | Après |
|---|---|---|
| Peintre né en 1950, de 22 à 65 ans | 20 055 € | 20 879 € |
| Compositeur né en 1945, de 20 à 65 ans | 21 173 € | 23 954 € |
| Auteur dramatique né en 1945, de 20 à 65 ans | 25 945 € | 28 726 € |
| Écrivain né en 1962, de 23 à 64 ans | 25 006 € | 23 964 € |

Dix-huit des 1 026 témoins bougent, tous d'artistes et d'auteurs ; douze au scénario 1. Celui du
peintre né en 1925 double, de 295 à 615 € par mois : il avait cotisé vingt-huit ans à une caisse
que le modèle ne lui connaissait pas. Sept témoins naissent, ceux de l'écrivain.

**La relecture.** Un second Opus a relu la règle avant l'envoi : affiliations et montants justes.
Il a fait dire trois choses aux notes : une section « des gens de lettres et des auteurs », créée
en 1949, n'a pas servi ; l'auteur dramatique pouvait quitter la complémentaire en 1964 ; le
traducteur n'est au régime général que depuis 1977.

**La minoration des libéraux nés avant 1953, trouvée par la relecture.** Second envoi du même
jour. R. 643-7 ôte à leur retraite de base 1,25 % par trimestre manquant, quelle que soit
l'année de naissance. La fiche `cnavpl` prenait le barème du régime général, qui montait jusqu'à
2,5 % pour les nés avant 1944. La retraite de base d'un médecin né en 1946, parti à 60 ans après
trente-deux ans d'exercice, passe de 3 774 à 4 922 € par an. Rien ne change pour les nés depuis
1953. Quatorze des 405 témoins de `servis.json` bougent, tous à la hausse ; aucune des
simulations. Un second Opus a relu les textes : règle et test justes.

**Le compte**, au premier envoi : 107 fiches, dont 68 régimes en cours (inchangé) et 23 fermés
(deux de plus).

**Ce que l'analyse oublie** : cinq de nos régimes en cours, les Journaux officiels, la CARCO, la
CPCEA, la CCPMA et les élus du Pacifique. Kerialis et les titulaires des ports n'y sont qu'en
annexe. Elle en nomme donc 61 sur 68, et 62 dans la première.

**Reste.**

- *La retraite de base des libéraux prise avant 1985* : le modèle compte 100 points par trimestre,
  quand l'allocation était la même pour tous après quinze ans. Trop forte pour les départs
  d'avant 1978. Textes au fac-similé : décrets n° 49-456, 62-439 et 83-677.
- *La décote de la complémentaire des commerçants, de 2005 à 2012* (fiche `nric`) : le modèle leur
  applique la table du régime qui a suivi, 0,78 à vingt trimestres manquants. Leur propre table
  est au Journal officiel : 0,8362 à vingt, 0,9112 à dix, 0,9905 à un (arrêté du 2 avril 2009,
  annexe I, JORFARTI000020676114). Celle d'avant 2009 n'est pas trouvée.
- Neuf numéros du Journal officiel manquent, dont celui du 23 mars 1969 (classes de 1969 à 1971)
  et ceux du 28 mars 1957 et du 3 juillet 1960 (dates d'entrée des compositeurs et des auteurs
  dramatiques) : `sources/recherches.yaml` du dossier du projet.
- La cotisation forfaitaire des libéraux d'avant 1993, au compte notionnel.

Le détail et les sources : `docs/regimes.md`, « la seconde analyse de ChatGPT », et
`docs/limites/3-systeme-actuel.md`, « artistes et auteurs d'avant 2004 ». Tests :
`tests/test_ircec_auteurs.py`, `tests/test_listes_officielles.py`, `tests/test_page_caisses.py`.
