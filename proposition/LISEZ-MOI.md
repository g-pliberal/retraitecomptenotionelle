# La proposition du parti, dans son dossier

Ce dossier réunit ce qui n'est qu'à la proposition du Parti libéral français : son
scénario, ses règles, ses études et ses documents. Le reste du dépôt se lit et calcule
sans lui : le droit en vigueur (scénario 1) et les quatre comptes notionnels théoriques
(scénarios 2 à 5), que chacun peut reprendre sans reprendre un programme.
`tests/test_dossier_de_la_proposition.py` tient la frontière des deux côtés : rien de ce
dossier ne sert aux scénarios 1 à 5, et aucun document, aucune étude du parti ne reste
ailleurs, hors la liste qui ferme cette page.

## Ce qu'on y trouve

Le dossier répète l'arborescence du dépôt : un fichier y a le chemin qu'il aurait à la
racine.

| Où | Ce que c'est |
|---|---|
| `data/reference/univers/` | le scénario 6 : la pile de couches posée sur le droit en vigueur |
| `data/reference/couches/` | ce qu'il ajoute aux comptes théoriques : un régime unique, un taux unique, une part capitalisée, une garantie vieillesse, un âge légal, le passage des pensions en cours, un fonds pour les mauvaises années |
| `data/reference/regles/proposition/` | les fiches de ces règles, qui citent le texte de la proposition |
| `data/reference/variantes/` | les scénarios de ses études, qui ne sont pas sur le site |
| `data/reference/etudes/` | les voies d'indexation qu'une étude compare |
| `docs/` | le chiffrage pour un projet de loi de finances, la feuille de route du programme, ce que le site du parti doit savoir du simulateur, le parcours d'une présentation, les diaporamas des réunions d'adhérents |
| `scripts/` | ses études, et les chiffres que son accueil cite |

Une étude se lance depuis la racine du dépôt :
`python proposition/scripts/chiffrage_plf.py`, par exemple. Son en-tête dit ce qu'elle
cherche et ses options.

## Un ancien chemin

Ces fichiers étaient à la racine jusqu'au 1er janvier 2027. Les notes, les archives et le
journal de veille les citent là où ils étaient, et ne se récrivent pas : il suffit
d'ajouter `proposition/` devant. `docs/chiffrage_plf.md` est devenu
`proposition/docs/chiffrage_plf.md`.

## Comment elle se branche

- **Les données.** Le modèle lit chaque sorte de fichier dans deux dossiers, le sien puis
  celui-ci (`src/retraite_notionnelle/noyau/univers.py`,
  `src/retraite_notionnelle/noyau/carte.py`). Sans ce dossier, il ne trouve que les
  scénarios 1 à 5, et n'a rien à redire.
- **Le paquet du site.** La fabrique y porte les six scénarios (`moteur/donnees.json`).
  Le moteur ne nomme pas la proposition : il la reconnaît à ce qu'elle ajoute au compte
  (`moteur/js/simulateur.js`), et sans elle rend les mêmes scénarios 1 à 5
  (`tests/js/proposition-branchee.test.js`).
- **Une autre proposition** peut prendre cette place : un univers, des couches et des
  fiches sous les mêmes noms, qui citent leur propre texte.

## Ce qui est à elle, et reste ailleurs

Le second temps de la séparation, qui attend l'accord du propriétaire, les sortira du
dépôt avec ce dossier (`docs/feuille_de_route.md`, action 200).

- **Son texte** : `README.md`, que ses fiches citent mot pour mot.
- **Les notes de son chantier** : `docs/feuille_de_route/186/`, avec celles des autres
  actions, que `scripts/reprise.py` et `scripts/pousser.sh` lisent toutes au même endroit.
- **Son édition du site** : les pages de la racine, que l'hébergeur sert de là, son logo
  (`moteur/logo-plf.svg`), l'image de partage (`moteur/apercu.png`), et ce que
  `moteur/js/pages.js` et `moteur/js/edition.js` disent d'elle. L'édition sans elle est
  dans `neutre/`.
- **Son calcul** : ses réglages (`src/retraite_notionnelle/config.py`,
  `moteur/js/config.js`), ce qu'elle rend au salaire (`moteur/js/restitution.js`), sa
  garantie (`moteur/js/garantie.js`), son indexation
  (`src/retraite_notionnelle/indexation_programme.py`), et sa part du coût, mêlée à celle
  des autres scénarios (`src/retraite_notionnelle/cout.py`).
- **Ses tests**, dans `tests/`, avec ceux du modèle.
