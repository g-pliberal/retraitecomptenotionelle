# Le forfait des complémentaires libérales, au prorata de l'année incomplète

**La demande.** Le 4 décembre, l'écart A1 de la liste des écarts ouverts
(famille des libéraux à forfait), relevé par `2026-12-02-cavp-integree.md`,
« Reste » : le compteur des droits (`moteur/js/droit/acquerir.js`) prenait
entier le forfait de l'année incomplète, que le compte (`compte.js`)
proratisait. Sur Opus 5.5. Seul chantier sur ces caisses.

**Le texte.** CARCDSF, statuts du régime complémentaire, article 10 (arrêté du
13 avril 2011, LEGIARTI000023910336, repris dans les statuts de décembre
2023) : « L'année de l'affiliation, de la radiation ou de la cessation
d'activité, la cotisation forfaitaire et la cotisation proportionnelle sont
calculées au prorata du nombre réel de trimestres d'affiliation » ;
article 14 : « Les points sont attribués au prorata des cotisations
versées ». CARMF, guide du cotisant 2025 : la cotisation est « réduite au
prorata de la durée d'affiliation, en cas de période d'affiliation
incomplète au cours de l'année en cours ». CARPIMKO : les statuts de 2023 se
taisent (« cotisation forfaitaire attributive de huit points ») ; la caisse
écrirait que « tout trimestre commencé est dû » (sites de cabinets, non lus
chez elle). Le prorata y est une analogie, que le compte appliquait déjà.

**Fait.** Le forfait de l'année suit `part`, sauf `forfait_entier_l_annee_partielle`
(la CNBF avant 2023), comme dans `compte.js`. Les points d'ajustement de
l'ASV gardent au dénominateur le forfait de l'année pleine (`forfaitAnnuel`) :
leur assiette et leur plafond sont déjà proratisés. Test :
`tests/js/forfait-des-liberaux-annee-partielle.test.js`, attendus posés à la
main (départ au 1er juillet 2025 : 3 178,80 / 2 = 1 589,40 € à la CARCDSF,
2 312 / 2 = 1 156 € à la CARPIMKO). Témoins du droit, des servis et des
valeurs refaits ; montants figés de `test_sections_sante.py` et
`test_sections_liberales.py` récrits, avec leurs taux pleins.

**Ce qui bouge.** CARCDSF, CARPIMKO de 1984 à 2025, CARMF de 1949 à 1995 :
l'année d'installation et celle du départ. Dentiste au double du salaire
moyen, né le 10 mars 1961, parti à 65 ans le 1er avril 2026 : 13 205,76 €
→ 13 048,60 € par an (−1,2 %). Auxiliaire médical né le 10 mars 1925, parti
le 1er avril 1985 : 85,71 € → 53,57 €. Médecin née le 1er juillet 1951,
installée à 30 ans : 240,65 → 237,99 points, 24 554,97 € → 24 283,55 €.

**La relecture**, sur Fable 5.2 : publiable. Réserves consignées ici : la
CARPIMKO et la CARMF d'avant 1996 proratisées sans texte de la caisse lu ;
`part` compte des mois, les statuts de la CARCDSF des trimestres (au plus
deux mois de forfait d'écart, nul au départ en début de trimestre civil) ;
`acquerir.js` lit toujours `cotisation_forfaitaire_euros` brut, et non
`forfaitDeLExercice` (forfait gradué de la CNBF, remise d'accouchement),
que le compte lit.

**Reste.** Le prorata au trimestre de la CARCDSF ; les statuts de la
CARPIMKO et de la CARMF d'avant 1996 sur l'année incomplète ;
`forfaitDeLExercice` dans les droits.
