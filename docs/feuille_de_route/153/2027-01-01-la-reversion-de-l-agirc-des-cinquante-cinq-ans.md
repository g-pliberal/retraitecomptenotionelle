# Action 153 : la réversion de l'Agirc dès cinquante-cinq ans, et celle de l'assuré mort en activité

Le 1er janvier 2027. La note du 31 décembre 2026 sur la réversion d'un décès d'avant
2019 laissait deux erreurs, toutes deux à l'Agirc : le modèle attendait les soixante
ans du conjoint, et ignorait l'avenant de décembre 2023 sur les assurés morts en
activité.

**Les sources.** La convention du 14 mars 1947, « Textes mis à jour au 18 février
2015 », que le site de la caisse ne sert plus : lpa-association.fr en garde une copie,
déposée au dossier du projet (`sources/agirc-arrco/`). Le guide réglementaire de mars
2016, titres VIII et X. L'avenant n° 19 du 14 décembre 2023, lu en entier dans l'index
KALI, avec les articles 109, 112 et 113 qu'il complète. Le guide salariés n° 8 de
l'Agirc-Arrco, de février 2020. Une fiche de la CFE-CGC de novembre 2010, déposée au même
dossier. La circulaire 2024-5-DRJ, qui diffuse l'avenant, ne répondait toujours pas.

**La règle**, à l'Agirc, pour un décès de mars 1994 à décembre 2018 :

| Le conjoint | Reçoit | Texte |
|---|---|---|
| a soixante ans, est invalide, ou avait deux enfants à charge au décès | 60 % | annexe I, article 12, § 1er |
| a cinquante-cinq ans et la réversion du régime général, des salariés agricoles ou des mines | 60 % | même article ; délibération D 49 |
| a cinquante-cinq ans, sans elle | 52 % à 55 ans, 53,6 à 56, 55,2 à 57, 56,8 à 58, 58,4 à 59 | même article ; guide, VIII.4.4, 2 |
| obtient ensuite la réversion du régime de base | 60 % depuis lors | guide, VIII.4.4, 4 |

Quand l'assuré est mort avant sa retraite, et que la réversion est liquidée depuis le
1er décembre 2023, les règles de l'Arrco du jour du décès valent aussi pour ses points
de l'Agirc : 60 % sans autre condition à cinquante-cinq ans, à cinquante pour la veuve
d'un décès d'avant juillet 1996, et sa majoration pour enfants entière (avenant n° 19 ;
guide, VIII.4.2, VIII.4.3 et X.3.3.4.2).

**Ce qui change.** La fiche `reversion_agirc_arrco` porte les cinq taux
(`taux_minores`), les réversions qui donnent le taux plein (`minoration_levee_par`) et
la date de l'avenant (`regles_de_l_arrco_aux_actifs_depuis`). Le moteur chiffre l'Agirc
une seconde fois quand il sait si le régime général sert sa réversion, et depuis quand
(`ouvertureAgircArrco` et `premierJourServi`, `moteur/js/droit/reversion.js`). La page
montre le taux, 55,2 % par exemple, dit pourquoi il est réduit, quand il remonte, et
qu'il serait de 60 % à soixante ans.
`tests/test_reversion_agirc_avant_soixante_ans.py` pose les montants à la main, vus
échouer d'abord.

**Un calcul à la main.** La cadre de la note du 31 décembre, morte en mai 2016, laisse
3 631,83 € de droits à l'Agirc, et 290,55 € de majoration. Son conjoint, né en mars
1959, a cinquante-sept ans. Avec 60 000 € de revenus, le régime général ne lui sert
rien : 55,2 % de 3 922,38 €, soit 2 165,15 € par an. S'il cesse de travailler en mars
2021, le régime général lui sert sa réversion en juillet, et l'Agirc 60 % : 188,27 € de
plus par an.

**Ce qui bouge.** Réversion de l'Agirc par an, en euros de l'année du décès, trois
enfants :

| Le défunt | Son conjoint | Avant | Après |
|---|---|---|---|
| cadre né en mars 1941, parti en 2003, mort en mai 2005 | né en avril 1965, sans ressources | 5 892,52 € dès mai 2025 | le même montant dès mai 2020 |
| cadre née en mars 1950, partie en 2012, morte en mai 2016 | né en mars 1963, sans ressources | 2 353,43 € dès avril 2023 | le même montant dès avril 2018 |
| la même | né en mars 1959, 60 000 € par an | 2 353,43 € dès avril 2019 | 2 165,15 € dès juin 2016 |
| cadre née en mars 1956, morte en activité en mai 2016 | né en janvier 1969 | 7 941,69 € dès février 2029 | 8 345,65 € dès février 2024 |

Aucun des 1 072 témoins de simulation ne bouge : aucun n'avait ce cas. Trois s'ajoutent.

**Ce que le modèle suppose.** Le conjoint demande sa réversion dès cinquante-cinq ans,
même minorée. Attendre cinq ans les 60 % ne lui rapporterait davantage qu'après
quatre-vingt-douze ans ; attendre un anniversaire proche, si : trois ans rattrapent chaque
mois attendu. Elle revient à 60 % le jour où la réversion du régime général commence,
quand la caisse attend le mois qui suit la demande. L'assuré mort « actif » de l'avenant
est celui qui n'avait pas pris sa retraite, et la réversion « liquidée » depuis le 1er
décembre 2023, celle qui prend effet depuis ce jour. La fiche déclare chacun de ces choix.

**La relecture.** Un second modèle a relu les textes, le calcul, la fiche et la page, et
refait neuf montants à la main. Il a trouvé une erreur de calcul : le conjoint dont le
régime général avait suspendu la réversion avant ses cinquante-cinq ans, parce qu'il
gagnait trop, recevait 60 % et non 52. La page disait « sans réversion du régime de base »
à qui en recevait une de l'État ; elle nomme maintenant le régime général et les salariés
agricoles. Cinq choix que la fiche taisait ou justifiait mal y sont déclarés. Il a
ensuite vérifié ces corrections, et trouvé le calcul juste. Chaque correction du calcul et
de la page a son test.

**Reste.**

- Deux questions à poser par écrit à la caisse, sur l'avenant n° 19. L'ancien salarié mort
  sans emploi, avant sa retraite, est-il « actif » ? Ses textes opposent l'actif au
  retraité, mais son guide de septembre 2024 écrit « travaillait au moment de son décès ».
  Et « liquidées à compter du 1er décembre 2023 » vise-t-il la demande ou la date d'effet ?
- Le partage entre le conjoint marié avant le 13 janvier 1998 et deux précédents
  conjoints, l'un divorcé avant juillet 1980, l'autre après : le modèle partage au
  prorata, quand le texte ajoute à la part du conjoint celle du premier divorcé. La
  formule, qui manquait, est à l'annexe I, article 13 quinquiès, § 2, à l'article 113 de
  l'accord de 2017 et, en un tableau, à la fiche pratique de l'Agirc-Arrco du 2e
  trimestre 2006, « Pension de réversion, règles de partage » (sha256 5a4b7089…, même dossier).
- La réversion anticipée des chirurgiens-dentistes, que la fiche `reversion_carcdsf`
  déclare ne pas servir.
- Les autres points laissés par la note du 31 décembre 2026, que la fiche déclare.
