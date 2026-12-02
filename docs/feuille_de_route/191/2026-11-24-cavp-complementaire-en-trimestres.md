# La complémentaire des pharmaciens se compte en trimestres

Le 24 novembre 2026, préparation hors du dépôt, à la demande du propriétaire :
remplir la fiche de chaque régime au format de la note 0009, sans toucher aux
fichiers communs que l'étape 7 occupe. Elle est déposée dans les fichiers du
projet, `architecture/cavp-complementaire/`.

**Lu.** Les statuts du 11 mai 2009 : l'article 10 met en répartition « une
valeur de cotisation égale à cinq fois la cotisation de référence ». L'article 13
sert « le produit du nombre de trimestres de cotisations validés par la fraction
de la retraite entière acquise en contrepartie de la validation d'un trimestre ».
L'arrêté du 23 juin 2011, article 12 : « majoré de 4 % » pour les nés depuis
1956, « de 2 % » de 1953 à 1955. Le règlement du 10 juillet 2026, articles 8 et
9 : la valeur du trimestre « applicable à l'âge du taux plein », « multipliée par
0,96 » pour les nés avant 1953. Les dix-sept décrets de la cotisation de
référence, de 2009 à 2025. Les mémentos et les chiffres clés de la caisse, de
2012 à 2026.

**Le moteur** convertissait le forfait de 2024, reconduit par les prix, par un
rendement calé sur la valeur de 2024 (4,66 %), puis de 2026 (4,29 %). Il le
faisait pour toutes les générations, et comptait l'année du départ entière. Né
en 1952, parti à 65 ans en 2017 : 11 104,35 € au modèle, 40 × 264,58 = 10 583,20
€ à la caisse. Né en 1959, parti à 67 ans en 2026 : 13 060,75 € au modèle,
42 × 328,80 = 13 809,60 € à la caisse.

**Corrigé.** Un point par trimestre validé (`points_par_trimestre_valide: 1`) ;
la valeur du trimestre de 2008 à 2026 dans `valeurs_point.csv` ; la cotisation de
chaque année, cinq fois la référence de son décret ; le coefficient de la
génération par un renvoi neuf, `valeur_par_generation`, vers la fiche
`cavp_valeur_par_generation`. Le volet en capitalisation a sa fiche,
`cavp_capitalisation`, hors du compte notionnel. L'approximation de la
génération quitte `cavp_minoration_deux_pentes`.
L'intégration du 2 décembre en rend compte
(`191/2026-12-02-cavp-integree.md`).

**Éprouvé.** `tests/test_cavp_au_texte.py`, 38 cas tirés des décrets et de la
caisse : 35 rouges sur `main` avant la correction. Les sept pensions types sont
justes au centime une fois le coefficient appliqué.

**Une erreur de classe, inscrite et non corrigée ici.** `acquerir.js` compte
entier le forfait de l'année du départ, que `compte.js` proratise. Pour la
CAVP, un mois de janvier 2024 valait une année de plus, +2,4 %, et la CAVP en
sort en comptant des trimestres. Le même chemin sert la CARCDSF, la CARMF et la
CARPIMKO.

**Reste.** La valeur du trimestre de 2009 à 2011 et de 2014-2015 (interpolée).
La cotisation de référence avant 2008. Les textes d'avant 2009 et d'avant 1978.
La règle du trimestre de l'année d'affiliation ou de cessation. Une valeur publiée
pour les nés de 1953 à 1955. La conversion du capital en rente.
