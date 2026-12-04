# Action 191 — la section B de la complémentaire des notaires, préparée hors du dépôt (24 novembre 2026)

Note de feuille de route, à déposer sous `docs/feuille_de_route/191/` le jour
où la préparation entre dans le dépôt. Rien n'a été publié sur `main` : l'étape
7 de la note 0009 occupe les fichiers communs (compteurs des cliquets, cas
témoins, sorties figées).

## Ce qui a été fait

- La fiche `cprn_section_b_classes` (six versions, de 1949 à 2026), au format
  de la note 0009 : chaque version lue cite son texte avec sa date de lecture et
  une citation exacte ; les deux de 2014 et 2026 ont leurs exemples officiels,
  les quatre autres disent ce qui a été cherché. Contrôlée contre le contrat des
  fiches (aucun constat), le partage des dates (aucun trou), les cliquets
  (`_a_ses_deux_preuves`, `_dit_ce_qui_manque`, `_lecture_tracee`) et le code
  (`outils_carte.ecarts`, vide). Mise un temps dans le dépôt, la suite rapide
  n'a refusé que les quatre identifiants d'exemples, absents des témoins, et le
  compte des parties du tableau de bord (984 au lieu de 983).
- Les montants de la classe 1 de 2002 à 2026, décret par décret ; le coût
  d'acquisition et la valeur de service du point B de 2004 à 2026 ; les
  coefficients d'âge de l'annexe 1 (2013 et 2026, égaux) ; le coût et la valeur
  du point C de 2004 à 2026.
- 20 tests qui recoupent ces données à leurs sources, verts avec elles, en
  erreur sans elles.

## Ce que le texte dit et que le modèle ne fait pas

Voir le LISEZ-MOI de la préparation, « Écarts au texte » : la section B absente
à toutes les époques (exemple 1 : 60 points, 1 066,26 € par an, 14 807,63 € de
cotisations, pour les six premières années d'un notaire assermenté en 2014) ;
la section C assise sur l'année même au lieu de la moyenne N-4 à N-2 ; la
section C servie par le rendement de secours, faute de lignes CPRN dans
`valeurs_point.csv`.

## Ce qui reste

L'intégration, un régime à la fois, dans l'ordre du LISEZ-MOI ; la relecture
sur Fable 5.2 avant publication (règle du scénario 1).
