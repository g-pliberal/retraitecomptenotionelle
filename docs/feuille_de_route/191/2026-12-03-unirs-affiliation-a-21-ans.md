# L'UNIRS n'affilie qu'à partir du 21e anniversaire : ni cotisation ni points avant

**La demande.** Le 3 décembre, la correction que l'intégration de l'UNIRS
avait laissée ouverte (`2026-12-03-unirs-non-cadres-integree.md`, relecture,
point 2) : le modèle comptait cotisations et points de l'UNIRS dès 16 ans de
1958 à 1961. Écart au texte, corrigé sans accord préalable (règle 1 du
projet). Sur Opus 5.5, relu sur Fable 5.2 ; aucun autre chantier ne touchait
les fichiers communs, `main` vert sur `e241ae4`.

**Le texte.** « L'adhésion prenait effet au premier jour du contrat de
travail et au plus tôt à partir du 21e anniversaire de l'intéressé » ;
l'assemblée générale du 15 décembre 1965 ne change que la période
probatoire, et garde le 21e anniversaire (étude de la CEE de 1967, p. 50,
`architecture/unirs-non-cadres-avant-1962/sources/`). Aucune ambiguïté.

**Fait.** Un champ de période de cotisation, `affiliation_des_l_age`
(`_schema.yaml`, chargeur, paquet, axes) : rien les années d'avant celle de
l'anniversaire ; dans son année, les mois depuis celui de l'anniversaire,
rapportés aux mois de la ligne, présumés les derniers de l'année ; l'année
entière ensuite. Il joue aux points du scénario 1 (`partAffiliee`,
`moteur/js/droit/acquerir.js`) et au compte notionnel (`compte.js`), sauf
sous le taux commun, où le régime ne fait que délimiter l'assiette, comme
l'exemption de la CARMF. `regimes/unirs.yaml` le pose à 21 ans sur la ligne
de 1958 à 1961, non sur celle des services passés.

**La relecture.** Sur Fable 5.2 : lecture du texte et portée du code
justes ; deux défauts, corrigés avec leur test : l'année des 21 ans
proratisée deux fois quand la ligne ne court que six mois (embauché le mois
de ses 21 ans, 53,3 points au lieu de 106,7), et la borne qui atteignait les
services passés calédoniens, dont la période de 1958 à 1961 n'est que le
barème. Relevé, non corrigé : `remuneration.js` (le salaire net) retient
encore la part salariale de l'UNIRS avant 21 ans.

**Ce qui bouge.** Un témoin sur 952 : `outre_mer_reunion_au_plancher`,
UNIRS 39,11 → 16,39 points, 14,04 € → 5,88 € par an au départ, pension
1 100,85 € → 1 092,69 € par an au scénario 1 (−0,74 %).

**Vérifié.** `tests/test_unirs_non_cadres_avant_1962.py`, trois cas neufs
vus rouges puis verts ; `regenerer.py` ; la suite complète en local.

**Reste.** Les services passés de 1949 à 1957 comptent encore dès 16 ans :
la règle varie avec la date de la pension (rien avant 21 ans en 1966, 75 %
avant 21 ans dans les rédactions des années 1980 et au régime unique de
1999, fiche `services_passes_unirs`) et demande au moteur de lire la version
à la date d'effet, un chantier du code. Le salaire net d'avant 21 ans.
