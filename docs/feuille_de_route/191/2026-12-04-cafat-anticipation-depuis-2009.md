# La CAFAT de Nouvelle-Calédonie : l'anticipation depuis 2009, au barème de la caisse

**La demande.** Le 4 décembre, le propriétaire demande d'intégrer d'abord les régimes
préparés dans les fichiers du projet et absents de GitHub ; le dossier
`architecture/cafat-nouvelle-caledonie/` (préparation du 24 novembre) en est
un. Deux décisions y attendent le propriétaire (le rendement de 1975 à 2000, celui de
2008 à 2014) ; l'inventaire du matin dit ce qui entre sans elles : les cas C,
D, F et H, dont le rendement (2020, 2026) est lu. Sur Opus 5.5, relu sur
Fable 5.2 ; règle 1 du propriétaire, le texte étant clair. Aucun autre
chantier du jour ne touche la CAFAT ; le routage de 1958 à 1961 et les
services d'avant 1961 (`affiliations.yaml`) croisent celui de la
complémentaire des salariés de 1961 à 1972, et sont laissés.

**Lu au texte.** Délibération n° 458 du 8 janvier 2009, articles 1er à 4 dans
leur rédaction de 2009 (JONC n° 8281 du 20 janvier 2009, lu au fac-similé par
la préparation) et dans celle de la délibération n° 59/CP du 24 février 2022 ;
loi du pays n° 2009-3, article 25 (« entre en vigueur le 1er janvier 2009 ») ;
Lp. 100-3. L'abattement se compte sur l'âge seul, les trimestres entre l'âge
à l'entrée en jouissance et l'âge de liquidation, et tombe à zéro si la durée
est réunie : aucun texte ne prend le plus petit des deux comptes. Exemple
officiel : le formulaire « Taux d'abattement applicables en cas de retraite
anticipée » de la CAFAT (avril 2025), trente lignes pour 2024 à 2026.

**Fait.** La fiche `cafat_pension_de_base` : `contenu.parametres` des
versions `reforme_de_2009` (bornée au 1er janvier 2009, et non plus au 13) et
`reforme_de_2022` — âge de liquidation, limite de 20 à 10 trimestres, la
dérogation de qui avait 35 ans en 2009, 12 à 18 trimestres avec 39 ans, la
durée sans abattement, la table transitoire de 2009, celle de 2023, le droit
gardé. La fiche de régime coupe sa période au 1er janvier 2009 et y renvoie
(`regles_de_l_anticipation`, champ nouveau du chargeur et du paquet). Le
moteur : `ouvrir.anticipationDeLaFiche` (l'âge d'ouverture), une branche de
`liquider.trimestresDeDecote` (l'abattement sur l'âge seul). Tests :
`tests/test_cafat_anticipation.py`, 47 cas, le barème ligne à ligne.

**La relecture sur Fable 5.2** a trouvé deux défauts, corrigés test d'abord :
un report qui tombait au mois où la règle change n'y relisait pas la règle
(`departs.ouvertureDe` relit désormais ce mois, et compare aussi l'âge que la
fiche de l'anticipation ouvre) — parti le 1er décembre 2023, né en janvier
1966 : servi le 1er janvier 2024 abattu de 18 %, au lieu du 1er juillet 2024
à 15 % ; un départ refusé affichait l'abattement au-delà de la limite.

**Ce qui bouge.** Né en janvier 1967, 36 ans, parti à 59 ans et 6 mois en
juillet 2026 (cas H) : le modèle différait la pension à 62 ans, 18 160 € ; il
la sert dès le départ, 201 782 € × 9 % × 0,85 = 15 436 €, la ligne
« 59 ans et 6 mois, 15 % » du barème. Cas D (60 ans en 2026, 34 ans) :
15 343 € dès 60 ans au lieu de 17 486 € à 62 ans ; C et F (58 ans en 2020) :
12 % d'abattement, dès 58 ans. Aucun des 973 témoins ne change de pension.

**Trouvé, laissé.** Approximations déclarées à la fiche : la durée de toute
la carrière et non du seul régime ; la durée au trimestre (deux mois de trop
au plus) ; le droit gardé de 2023 qui ouvre aussi la pension. Restent, dans
l'ordre de la préparation : (1) les versions de 1961 à 2008 (dès 55 ans,
1,25 puis 1,5 %, la majoration de report jusqu'en 1985), qui ne dépendent
d'aucune décision pour la règle mais attendent une seconde lecture ; (2) les
services d'avant 1961 et le routage de 1961, après le chantier de la
complémentaire de 1961 à 1972 ; (3) le rendement, après les décisions 1 et 2
du propriétaire.
