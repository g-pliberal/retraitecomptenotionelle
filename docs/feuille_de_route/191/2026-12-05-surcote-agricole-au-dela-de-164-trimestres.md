# La surcote des exploitants agricoles de 2007 et 2008 : 1 % au-delà de cent soixante-quatre trimestres

Le 5 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Le premier des deux
mots que le troisième lot de l'étape 7
(`2026-12-02-etape-7-renvois-lourds-lot-3.md`) laissait au propriétaire ;
tranché le 5 décembre par la lecture la plus fidèle, déclarée (Q117 du lot du
4 décembre), la question partant à la MSA.

**Le texte.** D. 732-42 du code rural, rédaction du décret n° 2006-1611
(LEGIARTI000006597433), pensions prenant effet en 2007 et 2008, assurés nés
avant 1949 : « a) 3 % par année jusqu'à ce que l'assuré justifie d'une durée
d'assurance et de périodes reconnues équivalentes égale à cent soixante-quatre
trimestres ou 0,75 % par trimestre » ; « b) 4 % par année au-delà de cent
soixante-quatre trimestres ou 1 % par trimestre » ; « c) [...] 1,25 % par
trimestre » après soixante-cinq ans. Le modèle suivait D. 351-1-4 : 1 % au
cinquième trimestre de surcote.

**Relu à l'aveugle** (Opus, contexte neuf, 2 décembre) : lecture A, la durée
totale tous régimes (L. 732-25), cumulée trimestre par trimestre, jugée la
plus fidèle (« justifie d'une durée d'assurance ») ; lecture B, défendable :
la durée minimale plus les seuls trimestres de surcote. Texte jugé ambigu :
la correction a attendu la décision.

**Ce qui change.** Champ de période `surcote_seuil_de_duree` (164, cité), sur
la période 2004-2009 de `msa_non_salaries.yaml` ; `coefficientSurcoteDatee`
passe à chaque trimestre la durée totale à son terme, les trimestres d'une
année pris depuis janvier comme pour la durée requise ; le barème ouvre la
ligne de rang minimal supérieur à un au-delà du seuil, au lieu du rang.
Pensions de 2004 à 2006 et d'après 2008 : rien ne bouge.

| Exploitant, carrière continue | Avant | Après (A) | Lecture B |
|---|---|---|---|
| né le 15/01/1940, installé en 1958, effet au 1er février 2007 | 12,75 %, 13 810 € | 13,75 %, 13 933 € | 12,5 % |
| né le 15/01/1944, installé en 1965, effet au 1er février 2008 | 14 %, 14 185 € | 13,25 %, 14 092 € | 12 % |

**Contrôles.** Test vu rouge (1,1275 pour 1,1375). Contrôle hors du dépôt
(`essais/2026-12-02-controle-renvois-lourds-lot-3/reference.py`, D. 732-42
écrit depuis les textes) : 732 carrières, 0 écart (152 avant) ; une faute
volontaire en donne 84. Relecture Fable : publiable ; trois oublis de
documentation, corrigés (schéma, fiche du régime général, cette note).
Cas limite relevé : dans une année incomplète où la surcote commence en cours
d'année, deux trimestres peuvent porter la même durée, à un ou deux
trimestres de 164 ; convention de la durée requise, gardée.

**Reste.** « La première année » (Q118), l'autre mot du lot 3, à une autre
session. La lecture B, si la MSA la confirme : rang minimal de
165 − durée minimale au lieu du seuil.
