# Action 194 : 510 citations retrouvées mot à mot dans l'index de la DILA

Première étape du sourçage que l'inventaire du même jour ordonne
(`194/2026-12-06-inventaire-de-la-tracabilite.md`). Bien des versions citent
déjà, dans leur `droit` ou leur `hypothese`, le texte qu'elles lisent, entre
guillemets, sans que le texte nommé dans `textes` porte cette citation. Un
script de passage, non versionné, a pris chaque texte sans date ni citation,
lu son article dans l'index LEGI ou JORF du dépôt, et cherché dans le
texte de l'article chaque passage entre « » de la version, mot à mot. Seuls
les espaces, les apostrophes et les ligatures sont ramenés à une même forme ;
un passage coupé par « […] » doit garder ses morceaux dans l'ordre ; moins de
vingt-cinq caractères ne comptent pas. Le plus long passage retrouvé devient
la `citation` du texte. Aucune date de lecture n'est ajoutée : la
correspondance est vérifiée par la machine, pas relue.

Résultat : 598 textes trouvés dans 107 fiches. Sont laissées de côté les
fiches que d'autres chantiers touchaient depuis le 3 décembre ou que gardent
des branches d'attente (règle 2 du projet : Mayotte, gérants de débits de
tabac, CRPCEN, militaires, chemins de fer secondaires, décote et surcote du
régime général, entre autres), et 30 textes dont la forme dans la fiche ne
se prêtait pas à l'insertion automatique. Des 540 retenus (513 articles LEGI,
25 articles JORF, 2 textes JORF), restent 510 citations, dans 99 fiches.

Aucun paramètre ne change, et aucune contradiction n'est apparue : chaque
citation sort de la fiche elle-même. Les versions qui citent tous leurs
textes passent de 701 à 768 ; celles qui en nomment au moins un sans le
citer, de 514 à 447. Les versions que le moteur lit sans trace de lecture
passent de 154 à 129 ; GitHub abaisse le cliquet.

Ce qui reste : les textes dont la fiche ne cite aucun passage (il faut lire
l'article et choisir la phrase qui fonde la règle) ; les 30 de forme
irrégulière ; les fiches réservées, quand leurs chantiers auront fini.
