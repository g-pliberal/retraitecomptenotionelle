# Action 194 : les textes des règles présumées

Cinquième étape du sourçage du 6 décembre 2026 : les 107 versions supposées
qui ne portaient aucun texte. Pour chacune, le texte qui la fonde a été
cherché dans les index LEGI, JORF et KALI de la DILA, dans les Journaux
officiels du dossier du projet et du dépôt privé (par `sources/fac_similes.csv`),
dans les statuts et règlements des caisses. Aucun autre chantier ne tournait
sur ces régimes (règle 2) ; `enfants_crpcen`, `reversion_crpcen` et
`majoration_apres_age_crpcen` sont laissées aux branches d'attente.

## Ce qui a été fait

- Environ soixante-dix fiches citent désormais, mot à mot, le texte de leurs
  versions présumées ; chaque citation tirée de l'index y a été retrouvée
  contiguë. Les citations lues sur un fac-similé (loi n° 73-1051, loi
  n° 48-1450, loi du 14 avril 1924, Gallica pour la loi de 1948) portent leur
  date de lecture.
- Quand un article LEGI a des rédactions postérieures que la fiche ne traite
  pas, l'article JORF d'origine est cité à la place (cliquet `sans_un_mot`).
- 32 versions sans texte trouvable disent, dans le nouveau champ
  `textes_cherches` du contrat de fiche, ce qui a été cherché, où et quand.
- `conge_supplementaire_naissance` : le décret est du 30 mai 2026, non du
  30 mars (titre au JORF).
- Restent sans texte ni note : les trois versions CRPCEN, la version d'après
  2026 de l'ISQ des contrôleurs aériens (format de fiche à part) et
  `taux_plein_anciens_deportes_internes` avant 1965.

Aucun paramètre n'a changé : les citations confirment le modèle, ou portent
sur des périodes que le calcul ne lit pas.

## Écarts relevés, non corrigés

- Non-résidents : L. 160-3, rédaction 2016-2019, ouvrait les soins à tout
  pensionné d'un régime de base, sans les quinze ans de 2019. Sans effet : le
  calcul ne regarde que l'échéance de l'année courante.
- IEG : l'annexe 3 du statut de 1946 ne donne la bonification qu'aux « agents
  mères de famille ayant eu trois enfants » ; le modèle donne un an par
  enfant à toute mère. Des décisions non publiées ont pu modifier le texte :
  l'incertitude est notée dans la fiche, la lecture la mieux sourcée attend
  le statut consolidé.
- Fonction publique, loi de 1948 : la réversion (article 32, III) demande deux
  ans de mariage avant la cessation, sauf enfant, sans l'alternative de
  quatre ans du modèle ; les articles 7 et 8 abaissent aussi l'âge des femmes
  d'un an par enfant, que le modèle ne porte peut-être pas. Chacun appelle sa
  propre étape.
- Loi du 14 avril 1924, article 2 : un plafond général de trois quarts du
  traitement et 18 000 F ; rien ne dit que la majoration y tombe, aucun
  plafond n'est retenu.
- Banque de France : le règlement annexé au décret du 29 mars 1968 n'est pas
  au JO du 31 mars 1968. KALI n'a ni la convention Agirc de 1947 ni les
  accords Arrco de 1961 et 1996.
