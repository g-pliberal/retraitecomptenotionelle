# 185 : la CAFAT, des points au prix de l'année et une pension au point de la caisse

Suite de `2026-12-31-le-minimum-vieillesse-outre-mer.md`, qui l'avait relevé. Deux règles
de la caisse des salariés de Nouvelle-Calédonie manquaient.

- **L'achat.** Chaque cotisation achète des points à la « valeur de référence » de son
  année (Lp. 100-12). Le modèle portait toutes les cotisations aux prix du départ, et leur
  appliquait le rendement de l'année du départ, 9 % en 2026 : les points d'avant 2008 en
  perdaient jusqu'au cinquième.
- **Le service.** La pension vaut ses points à la valeur du point (Lp. 100-13), que la
  caisse fixe chaque 1er avril, gelée depuis avril 2023. Le modèle la menait comme celles
  du régime général : 17 % de hausse de janvier 2018 à 2026, au lieu de 6,9.

Le moteur savait faire l'un et l'autre, comme pour l'Agirc-Arrco : il lui manquait les
valeurs, que `scripts/fetch/cafat_points.py` écrit, avec leur source et leur calcul.

| Années | Valeur du point | Prix d'achat, à 14 % |
|---|---|---|
| depuis 2015 | lue (2015, déduite d'une moyenne) | lu |
| 2006 à 2014 | 190,02 F en 2006, 195,30 en 2008, 232,88 en 2014 | au rendement de l'avis n° 12/2008 |
| 1985 à 2005 | celle de 2006, ramenée par les prix | au rendement de 2001 |
| 1958 à 1984 | 0,375 fois le SMIG horaire : 18 F en 1960, 26,25 en 1969 | 3,5 SMIG horaires jusqu'en 1974, puis l'entre-deux |

**Les rendements d'avant 2015 sont ceux du dossier de novembre** : les 12,45 %, 10,98 % et
10,35 % du conseil économique et social se mesurent à 13 % de cotisation, le taux de janvier
1999 à mars 2009, lu dans deux délibérations, soit 13/14 de ce que porte le modèle, qui en
projette 14.

**Trouvés en chemin**, au dossier des fac-similés : le salaire horaire de référence de 1958
à 1960, 48 F (arrêté n° 61/472), et le SMIG de novembre 1969, 70 F (arrêté n° 69-488). Le
point de 1961 est donc celui d'aujourd'hui, en francs par an. Le doute du dossier sur la
« valeur mensuelle du point » de 1974 est levé : en 1976, l'élément annuel de la pension reste
1,5 % du salaire à côté d'elle ; et 2 394 points par an remplacent en 1985 les 6 000 F par
mois de mars 1969 du minimum de dix années. Ce passage recoupe la série à 2 % près en 1985.

**Exemples**, au salaire moyen depuis 22 ans, pension de la caisse par an :

| Né en janvier | Départ | Au départ | En 2026 |
|---|---|---|---|
| 1940 | 2000, 60 ans | 12 117 € au lieu de 12 934 | 18 257 € au lieu de 19 093 |
| 1958 | 2018, 60 ans | 19 659 € au lieu de 16 812 | 21 010 € au lieu de 19 679 |
| 1964 | 2026, 62 ans | 22 124 € au lieu de 19 802 | 22 124 € au lieu de 19 802 |
| 1990 | 2052, 62 ans | 36 362 € au lieu de 36 489 | |

**La majoration du report** (1961 à mai 1985) cherchait le dernier salaire parmi les seules
cotisations portées au rendement : elle le trouve désormais parmi les points aussi, comme
trois tests l'ont montré.

**La page** ne prête plus la tranche de 2020 du régime général à qui n'a que des pensions en
points, et dit que les valeurs non lues sont déduites ou estimées.

**La relecture**, par un second Opus 5.6 : rien de bloquant, séries et pension de 2018
retrouvées par un autre chemin. Elle a fait relire l'origine du recoupement de 1985, lire le
taux de 13 % dans ses textes, et poser le rendement de 2015 sur le point d'avril, non sur la
moyenne de l'année : 0,4 % de points de plus en 2014.

**Restent** : la fiche des paramètres d'avril 2027 ; les séries de la caisse d'avant 2014, à
lui demander ; les taux de cotisation d'avant avril 2009, lus et non portés, que le compte
notionnel ignore ; la hausse des pensions polynésiennes, qui suivent encore le régime général.
