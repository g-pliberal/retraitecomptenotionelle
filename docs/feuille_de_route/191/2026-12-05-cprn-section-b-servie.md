# Le moteur sert la section B des notaires

**La demande.** L'étape qui suit `2026-12-04-cprn-section-b-integree.md` :
brancher au moteur la section B de la complémentaire des notaires, que la
fiche `cprn_section_b_classes` transcrit, faire reproduire les quatre
exemples de la caisse et retirer leurs écarts connus. Règle 1 : correction
sans accord préalable, compte rendu ensuite.

**Ce qui est fait.**

- **Un régime à part, `cprn_section_b`**, à côté de la section C
  (`cprn_complementaire`), avec son point et sa valeur de service
  (`valeurs_point.csv`, 2004 à 2026) ; mêmes périodes de liquidation que la
  section C. Le statut `notaire` le porte depuis 1962 (décret n° 62-502).
- **Le mécanisme des classes** (`classes_cotisation_epoques.yaml`, bloc
  `cprn_section_b`) apprend quatre choses, dans `ClassesCotisation` (Python et
  JavaScript, jumeaux) : les points de la classe servis tels quels
  (`points_de_la_classe`, que `acquerir.js` crédite au prorata des mois) ;
  les montants lus dans `cprn_section_b_parametres.csv`
  (`montants_fichier`) ; une classe sans borne (`sans_bornes`) ; des règles
  selon l'année d'entrée (`entres_avant`, `entres_depuis`, `annees` nul) et
  une majoration de la cotisation (`majoration`, les 115 % du notaire
  assermenté depuis 2014), que `compte.js` et `acquerir.js` appliquent.
- **La classe servie** : la classe de base d'office au notaire assermenté
  avant 1983, qui y reste jusqu'en 2013 (question ouverte de la fiche, lue
  ainsi) ; la classe 1 à celui qui l'est depuis ; la classe 1 à tous depuis
  2014, exacte les six premières années, plancher au-delà, faute des bornes.
- **L'oracle** mesure `cotisation_section_b`, `classes_section_b` et
  `point_section_b` ; les quatre exemples de la caisse sont reproduits et
  leurs écarts connus retirés. La fiche passe de `manquante` à `approchee`,
  ses approximations dites une à une.

**Ce qui bouge.** Né en janvier 1959, notaire assermenté le 1er janvier 2014,
parti le 1er février 2026 : 120 points B et le douzième de janvier 2026,
2 147,33 € de pension annuelle de plus, au point de 2026 (17,7710 €). Le
débutant de 2026 cotise 3 209,88 € en section B. Tous les cas témoins de
notaire gagnent leur section B (`servis`, `sorties`, `simulations`).

**La question du lot, non tranchée.** Depuis le 1er juillet 2026, le décret
écrit que le notaire « peut » cotiser en classe 1 les six premières années :
le modèle garde la lecture de la fiche, la classe 1 du débutant qui ne dit
rien, et le déclare.

**Relu sur Fable 5.2** : rien de bloquant ; les chiffres de prose corrigés,
la signature du cache des classes complétée. Un défaut déclaré, laissé à une
étape : la fiche de paie du site (`remuneration.py`, `remuneration.js`)
prend la première classe de la grille, sans la classe d'office ni les 115 %
que le compte applique (le débutant de 2026 : 2 791,20 € au lieu de
3 209,88 €).

**Reste.** La fiche de paie du notaire, à aligner sur le compte ; les bornes des classes depuis 2014 (le huitième de la loi des
revenus, estimé dans la préparation du 24 novembre) et la montée d'une
classe par an des assermentés d'avant 2014 ; l'assiette N-4 à N-2 de la
section C et sa limite ; le point C dans `valeurs_point.csv` ; les réformes
de 2013 et de 2026 dans `reformes.yaml`.
