# Les marins (ENIM) entrent au modèle : la grille lue texte par texte depuis 1948

**La demande.** Le 2 décembre, Gilles décide d'intégrer une à une les fiches
des régimes préparées hors du dépôt, en commençant par celles qui n'attendent
aucune décision de sa part. Les marins viennent en premier : le dossier du
projet `architecture/marins/` (préparé du 24 au 30 novembre) n'a aucune
question ouverte. Sur Opus 5.5 ; aucun autre chantier ne touchait les
fichiers communs (les clercs de notaires venaient d'être publiés).

**Fait.** Le correctif du dossier (66 fichiers) appliqué sur `main` ; seul
conflit, deux lignes de `data/derive/certification.json` sans rapport avec
les marins, gardées comme sur `main`. Trois fiches récrites, une version par
texte (`marins_salaire_de_reference`, `marins_ouverture_cinquante_ans`,
`marins_bonification_enfants`), la fiche du régime aux lignes datées au jour,
la cotisation du marin lue de 1941 à 1992, et 1 560 salaires forfaitaires
(1 499 certifiés) tirés de 54 transcriptions du Journal officiel. Quatre
entrées du journal de veille, du 24 au 30 novembre.

**Ce qui bouge.** Deux témoins au scénario 1. Un marin né en 1935 parti à
64 ans en 1999 : salaire de référence 26 445,40 € (12e catégorie, arrêté du
29 décembre 1998, 173 470,48 F) au lieu de 27 139,50 € estimés ; pension
19 834,05 € au lieu de 20 354,62 € par an (−2,56 %). Né en 1925, parti en
1989 : 20 299,34 € (11e catégorie, arrêté du 26 janvier 1989) au lieu de
19 597,98 € ; pension 15 224,51 € au lieu de 14 698,49 € (+3,58 %).

**Vérifié.** Tests de la zone (628) et suite rapide (7 336) verts.
Vérification indépendante aux seuls textes, hors du code du modèle, sur
quatre témoins, avec cinq fautes volontaires toutes détectées ; Z3 prouve
que les versions des trois fiches couvrent chaque date depuis 1930 une fois
et une seule (`architecture/integration-des-fiches/marins/` du dossier du
projet). Relecture à l'aveugle sur Fable 5.2 avant l'envoi.

**Reste.** Les grilles de 1951 et de 1978, et le rectificatif de 1983 de la
9e catégorie (complémentaire n° 14), non lus. La fiche suivante : la
complémentaire des huissiers (CAVOM), dont les quatre patchs sont prêts.
