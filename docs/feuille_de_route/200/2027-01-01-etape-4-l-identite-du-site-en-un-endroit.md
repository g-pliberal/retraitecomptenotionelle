# Étape 4, premier temps : le site tient son identité d'une édition

Le nom du site, le logo et le nom du parti, le menu, l'adresse canonique, l'aperçu de
partage et la signature des images étaient écrits dans le gabarit, le routeur, le
générateur des pages et le pied. Une édition sans le parti ne pouvait pas se fabriquer sans
y toucher partout.

## Ce qui change

- `moteur/js/edition.js` tient, pour chaque édition, ce qui change de l'une à l'autre :
  dossier, nom, marque, site parent, adresse, aperçu, signature, accueil et menu. Il en
  porte deux, celle du parti et la neutre. Le gabarit, le routeur, les adresses et
  `construire_pages.py` lisent `EDITION` sans savoir laquelle c'est.
- L'édition se choisit au lancement : `data-edition` sur `<html>` dans le navigateur,
  `site("neutre")` en Python, un processus node par édition. Sans rien dire, c'est celle du
  parti : ses pages ne la nomment pas, et restent celles d'avant.
- L'accueil n'est plus « / » en dur : c'est la page que l'édition met à sa racine, le
  simulateur pour la neutre. Ses pages vivront dans `neutre/` et partageront `moteur/`.
- `coquille()`, dans `construire_pages.py`, écrit la page autour de son contenu. Une ligne
  du gabarit dont l'édition n'a pas le champ ne s'écrit pas : sans adresse à elle, l'édition
  neutre ne déclare ni adresse canonique ni aperçu, et demande aux moteurs de recherche de
  ne pas la retenir.
- Une image composée dans l'édition neutre se signe du nom du site et de l'adresse où la
  page est servie : qui reprend l'outil chez lui n'a rien à y changer.

## Ce qui a été vérifié

- Les dix pages du parti et son plan du site sont les mêmes, à l'octet, avant et après.
- Le bandeau, le pied et l'en-tête de l'édition neutre ne portent aucun mot du parti ;
  chaque lien d'une édition mène à la page visée (`tests/test_editions.py`).

## Ce qui reste

1. Le texte des pages neutres, dans `pages.js`, quand l'action 199 l'aura rendu :
   `SIGNATURE`, `SIGNATURE_SITE` et `ADRESSE_SITE`, que le gabarit ne reprend plus que pour
   lui et le routeur, se liront alors dans `EDITION`.
2. Le contexte sans la proposition, dans le navigateur et dans `site.mjs`.
3. La fabrique des pages neutres, leur thème — l'habit est encore celui de la charte du
   parti —, et le contrôle sur les deux éditions : aucun mot du parti, et les scénarios 1 à
   5 au centime.
4. L'adresse du dépôt, que le pied donne, porte le nom du compte GitHub du parti : elle
   change avec l'étape 6.
