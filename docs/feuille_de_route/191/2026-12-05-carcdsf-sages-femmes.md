# La complémentaire de la CARCDSF : les sages-femmes entrent en 2009, les dentistes cotisent depuis 1955

Première étape de l'intégration du dossier de la CARCDSF préparé le 24 novembre
2026 hors du dépôt (fiche au format de 0009, séries du point, tableaux de
minoration). La fiche de `main` n'avait pas bougé depuis : rien n'en était entré.

## Ce qui change (règle 1)

- **Les sages-femmes n'ont de complémentaire que depuis le 1er janvier 2009.** La
  CARSAF n'en avait pas : le décret n° 2008-1423 du 19 décembre 2008 ne fait
  reprendre par la CARCDSF que sa base, son invalidité-décès et ses prestations
  complémentaires de vieillesse (article 2). Le statut `sage_femme` cotisait au
  barème des dentistes dès 1949.
- **Les points d'intégration** (article 3) : 1,5 point par année civile complète
  d'exercice libéral antérieure à 2009, 45 au plus, sauf aux sages-femmes qui
  avaient liquidé leur base au 1er janvier 2009. Clé `statuts` de
  `points_gratuits` (schéma, chargeur, paquet), fonction `pointsDIntegration` du
  portage ; le chemin de la RCO agricole est inchangé.
- **Ces points se paient à la valeur de service** que la caisse publie chaque
  année, de 23,05 € en 2009 à 31,82 € en 2026 (bloc `servi` de la fiche, sources
  ligne à ligne ; 2013, 2015, 2016, 2018 et 2019 interpolées). Le reste de la
  pension demeure au rendement des cotisations.
- **Les chirurgiens-dentistes ne cotisent qu'à partir de 1955** (décret n° 55-16 ;
  « mise en route le 1er janvier 1955 », brochure de la caisse). Le décret n'est
  connu de l'index que par son titre : le seuil tient à la caisse.

## Ce qui bouge

| Cas (née en janvier, départ au 1er janvier) | Avant | Après | Au texte (calcul du dossier) |
|---|---|---|---|
| Sage-femme née en 1955, libérale de 1985 à 2021, partie à 67 ans | 6 366,90 € | 3 235,95 € (dont 36 points à 27,55 €, 991,80 €) | 3 140,70 € |
| Sage-femme née en 1975, libérale dès 2005, partie à 67 ans | 9 762,08 € | 9 020,93 € | |
| Chirurgien-dentiste né en 1925, installé en 1950, parti à 65 ans | 4 129,35 € | 3 614,25 € | |
| Chirurgien-dentiste né en 1955, installé en 1981 | 14 860,51 € | inchangé | |

Témoins : la sage-femme née en 1920 partie à 58 ans perd ses 619 € de
complémentaire (`servis.json`) ; deux entrées des sorties figées et le témoin des
prestations complémentaires de vieillesse suivent.

Relu sur Fable 5.2 avant l'envoi : ses quatre défauts (points sans valeur,
seconde phrase de l'article 3, inventaire périmé, fiche agricole citée au relevé)
sont corrigés.

## Ce qui reste

- **Le tableau de minoration de 2011 et de 2012** (`minoration_par_trimestres`),
  transcrit de l'image du Journal officiel dans le dossier.
- **Les points achetés au prix de l'année** : prix d'achat et valeur de service
  dans `valeurs_point.csv` par une source de `verifier_donnees.py`, l'assiette
  `tranche_1_5_pass` (1997-2011), le revenu de N-2 puis N-1, le remplacement de
  la fiche par celle du dossier (points fixes de 1981 à 1996). C'est l'écart le
  plus lourd : la dentiste née en 1955 reçoit 14 860 € au lieu de 18 202 € au texte.
- Une année d'interruption (maternité) ne compte pas comme année d'exercice ; la
  saisie par relevé compte l'année d'installation comme pleine.
