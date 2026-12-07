# Action 194 : les JO restants que rien ne citait (libéraux, AVTS, mines)

Le 7 décembre 2026, suite des Journaux officiels du dossier du projet que le
dépôt ne citait pas, hors régime agricole (un autre chantier y travaille).

## Ce qui est cité

- **Décret n° 50-109 du 20 janvier 1950** (JO du 22 janvier 1950, p. 833) et
  **décret n° 50-1409 du 31 octobre 1950** (JO du 14 novembre 1950,
  p. 11604) : l'allocation vieillesse des architectes, des experts comptables
  et des vétérinaires est subordonnée à la cessation de l'activité. Cités à la
  version `decret_de_1949` de `cnavpl_allocation_avant_2004.yaml`, avec une
  condition qui le dit. Aucun montant ne bouge : le modèle tient déjà le
  départ déclaré pour la cessation, comme aux versions suivantes.

## Ce qui est confirmé, sans changement

- **Loi n° 51-1126 du 26 septembre 1951** (JO du 27 septembre 1951),
  article 1er et article 7 : l'AVTS à 59 800 F à compter du 1er octobre 1951.
  La ligne 1951 de `minimum_vieillesse_avant_2007.csv` (91,164512 €, soit
  59 800 F, montant au 31 décembre) est juste. La même loi porte le plafond
  de ressources à 188 000 F (personne seule) et 232 000 F (ménage), que la
  série laisse vide avant 1956 : manque noté, la condition de ressources de
  l'AVTS d'avant 1956 relève du foyer, non de ce chantier. La certification
  par `jorf_avts.py` des montants d'avant 1970 reste à l'action 138,
  étape 17.

## Ce qui ne sert pas

- **Décret n° 61-1520 du 26 décembre 1961** : la durée de mariage des veuves
  des mineurs mis à la retraite d'office en 1960. Le modèle n'a aucune fiche
  de réversion des mines : il n'y a rien à corriger, et le cas est trop
  étroit pour en ouvrir une.
- **JO du 25 novembre 1962** : les règlements de l'ASV des médecins et des
  sages-femmes y sont approuvés, non imprimés.
- **JO du 19 juillet 1973** : des départs anticipés propres à des houillères,
  par convention ; rien de général.
