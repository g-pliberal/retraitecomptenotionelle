# Action 194 : neuf règles que rien ne gardait, un test chacune

Le 23 décembre 2026. La mesure des filets a été refaite : on fausse les nombres
d'une version de règle, et l'on regarde si un cas témoin ou un test s'en
aperçoit. Neuf versions, qui touchent des départs récents ou courants,
passaient inaperçues. Chacune a maintenant son test, dont la valeur attendue
vient du texte, non du modèle. Le détail de la mesure est au dossier du projet,
`architecture/194-neutralisation-du-23-decembre/`.

- Le supplément de l'aide-soignant (loi n° 2003-1199, article 37) : dix-sept
  ans de services l'ouvrent, seize non.
- L'indemnité de feu depuis le 2 janvier 2025 : le même seuil, au prorata.
- La décote des civils opposée au militaire (L. 14, I), avant puis depuis
  septembre 2023 : vingt trimestres au plus.
- Le complément de retraite agricole de 2026 : 1 214,40 € par mois pour une
  carrière complète, montant publié par la MSA ; rien à soixante-neuf
  trimestres de chef, la formule de D. 732-166-4 à soixante-dix.
- La limite d'âge du contractuel en 2022, et celle de l'ouvrier de l'État de
  2013 à 2023, génération par génération.
- Le versement unique de l'Agirc-Arrco, tables de 2024 et de 2025.

**La preuve.** Les nombres de chaque version ont été faussés un à un : les
vingt-cinq cas, verts au repos, rougissent pour les neuf versions.

**Ce qui bouge.** Rien : les tests n'ont révélé aucune erreur du modèle.

**Reste.**

- La circulaire Agirc-Arrco de 2024 n'a pas pu être relue, son site refusant le
  téléchargement : le test reprend la table saisie le 8 octobre 2026. De celle
  de 2025, les coefficients de 50, 55, 60 et 62 ans ont été revus.
- Des nombres de ces fiches ne changent rien quand on les fausse. Dans
  `decote_des_militaires`, le taux par trimestre vient de
  `decote_fonction_publique.csv`, et les dix trimestres du II sont écrits dans
  le code (`TRIMESTRES_DECOTE_MILITAIRE`). Le plafond de 10 % de la prime de
  l'aide-soignant n'est atteint par aucun de ces cas.
- Seize autres règles attendent la décision du propriétaire.
