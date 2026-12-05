# Marins : l'ordonnance de 1945 et la loi de 1950, lues et transcrites

**La demande.** Le relevé du 4 décembre
(`2026-12-04-textes-deja-dans-les-fac-similes.md`) trouvait, parmi les
fac-similés du projet, deux textes que les fiches des marins disaient non
lus : l'ordonnance n° 45-2050 du 8 septembre 1945 (JO du 9 septembre 1945,
p. 5623-5625) et la loi n° 50-1028 du 22 août 1950 (JO du 24 août 1950,
p. 9047-9048). Les lire, les transcrire, et confronter le modèle à ce qu'ils
disent. Aucun autre chantier ne touchait aux marins ce jour-là.

**Les transcriptions.** `textes/apportes/ordonnance_1945_09_08_pensions_des_marins.md`,
les seize articles et le tableau de l'article 12, lus sur l'image à 300 points
par pouce ; `textes/apportes/loi_1950_08_22_pensions_des_marins.md`, la loi
entière, relue sur l'image. Les deux PDF restent hors du dépôt, leur empreinte
au `LISEZ-MOI.md` du dossier.

**Ce qu'ils disent.** L'ordonnance valide la loi de 1941 ; compte les
dix-huit mois de la pension proportionnelle sur les dix dernières années et
non plus les trois (article 3) ; triple au 1er avril 1945 la pension de base,
les seuils du supplément et les salaires forfaitaires (articles 7 à 9, 12,
15) ; ne touche pas à l'article 16, la bonification pour enfants. La loi de
1950, au 1er juillet 1950, étend l'exception au report de jouissance à la pêche
saisonnière en deuxième zone (article 1er), compte double les services de
guerre à la mer (article 2), ouvre la pension de veuve après six ans de
mariage, trois avec un enfant (articles 3 et 4). Elle ne touche ni la
catégorie ni le plafond du salaire : la réserve de la note du 2 décembre
(`2026-12-02-marins-integres.md`) tombe.

**Ce qui change au modèle : rien.** Aucun paramètre des fiches ni de la fiche
de régime ne bouge, et aucun cas témoin. La règle de 1941 à 1947 ne sert
aucune carrière que le site saisit (naissance en 1900 au plus tôt, cinquante
ans en 1950) ; l'exception au report ne joue pas, le modèle liquidant au
départ ; la réversion des marins n'a pas de fiche. Les fiches
`marins_ouverture_cinquante_ans`, `marins_salaire_de_reference`,
`marins_bonification_enfants` et `regimes/marins.yaml` citent les deux textes
et ne les disent plus non lus ; `tests/test_marins_textes_de_1945_et_1950.py`
tient les articles touchés et les passages cités.

**Reste.** Le temps de guerre compté double n'est pas servi : il demande les
dates et les mers de la navigation de 1914 à 1918 et de 1939 à 1946, que la
saisie ne porte pas ; il rejoint les bonifications de service de
`docs/limites/ecarts-au-droit-positif.md`. La réversion des marins attend sa
fiche. Les lois n° 46-2240 et 47-1683 (article 55) restent à lire.
