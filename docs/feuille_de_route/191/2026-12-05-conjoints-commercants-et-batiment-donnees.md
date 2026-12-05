# Les conjoints des commerçants et le bâtiment : les données entrées

**La demande.** Intégrer la fiche préparée le 24 novembre et mise à jour le
29 novembre sur les fac-similés du projet (dossier
`architecture/conjoints-commercants-batiment/a-integrer-tel-quel/`), données
d'abord, code ensuite. Sur Opus 5.5, relu sur Fable 5.2. Aucun croisement :
le chantier des artisans et commerçants et celui des buralistes ne déplacent
aucun des neuf témoins touchés ici.

**Le texte.** Décret n° 75-455 du 5 juin 1975 (JO du 11 juin 1975), article 4,
II, a : « Pour chacune des années 1973 et 1974, la cotisation est fixée
forfaitairement à 50 F » ; b : 0,50 % et 1,82 % pour 1975 et 1976, prolongés
à 1977 par le décret n° 77-332, repris par le décret n° 78-206 au 1er janvier
1978.

**Fait.** Les fichiers de régime `organic_conjoints_batiment` (cotisation en
onze lignes citées, forfait de 7,62 € en 1973 et 1974 au lieu des taux de
1985 projetés) et `entrepreneurs_batiment` (nouveau, non porté) ; les fiches
`organic_conjoints_de_commercants`, `organic_conjoints_prestations` (nouvelle,
`manquante`), `entrepreneurs_du_batiment_complementaire` ; onze transcriptions
dans `textes/apportes/` ; `reformes.yaml` ; le cliquet des rédactions sans
statut à 9042. Test : `tests/test_conjoints_commercants.py`, attendus du texte
(50 / 6,55957 = 7,62 €). Relecture : formulations reprises sur le bénéficiaire
de la majoration (réponses ministérielles de 1998) et la commission
d'exonération (décret n° 76-1230).

**Ce qui bouge.** Scénario 1 : rien. Scénarios 2, 4 et 6 : neuf témoins
(commerçant, gérant de débit de tabac, micro-entrepreneur, nés en 1925, 1935,
1945), de −0,09 % à −0,38 %. Les commerçants de 1925 ont, au compte notionnel,
moins de cotisations de 1973 et 1974 : le forfait est de 7,62 € par an au lieu
de 51,50 € et 58,57 € au plafond.

**Reste.** Le code : la majoration du conjoint (26 champs « À CRÉER » de
`fiche-proposee.yaml`), puis les JO du bâtiment pour le prix du point.
