# La liste des régimes, relue contre neuf listes officielles (25 décembre 2026)

Le propriétaire : « Est-ce qu'on a les bons régimes de retraite ? On avait déjà
des erreurs en fusionnant ou en séparant des régimes. » Pas tout à fait : trois
régimes manquaient, et deux fiches en mêlaient plusieurs.

**La méthode.** Les vérifications d'avant partaient de nos fiches : elles ne
pouvaient voir ni un régime absent, ni deux régimes que nous seuls réunissions.
Celle-ci part des sources : neuf listes officielles, recopiées ligne à ligne dans
`data/reference/regimes/_listes_officielles.yaml`, et les 942 titres du Journal
officiel qui parlent d'une caisse de retraite, de 1894 à 2026. Le critère est
celui de `docs/definitions.md` : une fiche par règlement qui a ses comptes.

| Ce qui change | Fiche | Ce qui le prouve |
|---|---|---|
| ajouté | `journaux_officiels`, deux complémentaires, fermées en 2025 | loi de finances pour 2025, article 195 |
| ajouté | `pilotes_maritimes`, une caisse par station | code des transports, L. 5341-8 |
| ajouté | `polynesie_milieu_rural`, fermé en 1995 | délibération n° 79-20 ; 6 968 bénéficiaires en 2020 |
| séparé des régies d'outre-mer | `chemins_fer_afrique_nord`, versé par la caisse des cheminots | décret n° 2007-730, article 3 ; budget de 2023 |
| séparé des régies d'outre-mer | `transports_urbains_afrique_nord`, versé par la caisse de la RATP | budget de 2023, programme 198 |
| séparé des caisses d'Alsace-Moselle | `prefecture_haut_rhin`, un pensionné en 2025 | Comptes de la Sécurité sociale |

**Le compte.** 98 fiches et non 92 : 63 régimes en cours, 19 fermés, 16 fiches
annexes ; 81 organismes et non 79 ; neuf fiches réunissent plusieurs petits
régimes. La fusion trompait : la fiche des chemins de fer d'outre-mer et
d'Afrique du Nord montrait 34 pensionnés, ceux des seules régies, quand le budget
de 2023 en prévoyait 2 554 pour l'Afrique du Nord.

**Confirmés.** Une seule fiche pour les pensions civiles et militaires de l'État ;
les trente-cinq membres du GIP Union Retraite, tous couverts ; aucune retraite
obligatoire des indépendants en Polynésie ni en Nouvelle-Calédonie. Les régimes
absorbés gardent une fiche quand leurs droits se calculent encore à part, règle
écrite dans `docs/definitions.md`.

**Deux défauts de la page, corrigés avec leur test** : « 1 bénéficiaires », et une
courbe de cotisants à zéro quand personne ne publie les cotisants.

**Choix faits, à défaire si le propriétaire en juge autrement.** Les retraites
supplémentaires d'employeur ne sont pas des régimes (France Travail, ancien
Conseil supérieur de la pêche). Les régimes éteints dont aucun règlement n'est
dans l'index sont nommés dans `docs/regimes.md`, sans fiche.

**Reste.** La fiche `cantonniers_etat` tient ces fonds pour en service : à
vérifier sur le site de la Caisse des dépôts, fermé jusqu'au 27 décembre. Chaque
octobre, relire les listes annuelles : une ligne nouvelle entre d'abord au fichier.

**Aucune simulation ne bouge.** Tests : `tests/test_listes_officielles.py`,
`tests/test_page_caisses.py`, `tests/test_gestionnaires.py`.
