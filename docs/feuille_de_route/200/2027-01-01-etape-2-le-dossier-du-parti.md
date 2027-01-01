# Étape 2 : ce qui n'est qu'au parti tient dans un dossier

Qui reprend le modèle peut désormais laisser la proposition de côté sans rien casser : ses
fichiers tiennent dans `proposition/`, et les scénarios 1 à 5 se lisent sans eux. Rien ne
change sur le site, ni dans aucun résultat.

## Ce qui a bougé

- Quarante et un fichiers : le scénario 6, ses sept couches, ses six fiches, les cinq
  variantes et les voies d'indexation de ses études ; neuf documents, dont le chiffrage, la
  feuille de route du programme et les diaporamas ; douze études.
- Le dossier répète l'arborescence du dépôt. Un ancien chemin se retrouve en ajoutant
  `proposition/` devant : les récits gelés qui le citent restent lisibles sans être récrits.
- Le modèle lit chaque sorte de fichier dans deux dossiers (`noyau/univers.py`,
  `noyau/carte.py`), et refuse un nom que les deux portent. Deux motifs de la couche
  `comptes_notionnels` citaient encore le README : ils citent le texte de la théorie.
- `proposition/LISEZ-MOI.md` dit comment la proposition se branche, et ce qui est à elle et
  reste ailleurs jusqu'à l'étape 5 : le README, les notes de l'action 186, que
  `reprise.py` et `pousser.sh` lisent avec les autres, l'édition du site, servie depuis la
  racine, sa part du coût et ses tests.

## Ce qui a été vérifié

- `tests/test_dossier_de_la_proposition.py`, vu rouge d'abord : sans le dossier ni le texte
  de la proposition, les univers 1 à 5 et la carte des règles passent leur contrôle ;
  aucune couche, fiche, étude ni présentation du parti ne reste dehors.
- Le paquet du site, les témoins, les pages et le chiffrage, refaits, sont ceux d'avant.
- Aucun paragraphe gelé ne s'est perdu (`scripts/conservation.py`).

## Ce qui reste

Les étapes 5 et 6, après le second accord du propriétaire.
