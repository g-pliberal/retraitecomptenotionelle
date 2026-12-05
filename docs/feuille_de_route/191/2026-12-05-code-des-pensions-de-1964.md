# Le code des pensions de 1964 lu au Journal officiel : son régime transitoire

**Reprise, au 5 décembre 2026.** La loi n° 64-1339 et le code annexé
(L. 1 à L. 26) sont transcrits du fac-similé ; ses articles 7 (âge des mères
réduit jusqu'en décembre 1967) et 9 (l'officier radié avant 1967 attend ses
vingt-cinq ans) sont servis. Restent, une session chacune, dans cet ordre :
l'article 5, la liquidation de 1964 accordée par quarts jusqu'en décembre
1967 (le modèle surpaie ces pensions) ; l'article 6, la pension sans quinze
ans de l'agent en fonctions au 1er décembre 1964 qui atteint soixante ans ;
la pension militaire de la loi de 1948 (art. 9 et 24, II, à transcrire) ;
l'article 8, faute de saisie, reste une limite. Les écarts sont aux
approximations des fiches `decompte_des_services_fonction_publique` et
`ouverture_pension_militaire`. Détail : cette note.

**La demande.** L'audit des fac-similés du 4 décembre a trouvé, parmi les
fac-similés du projet, le JO du 30 décembre 1964 (loi n° 64-1339 et le code
qu'elle annexe) et celui du 3 janvier 1978 (loi n° 78-2), jamais transcrits.
Les transcrire, puis confronter le modèle des fonctionnaires de l'État et des
militaires. Mené sur Opus 5.5, relu sur Fable 5.2. Aucun chantier en cours ne
touchait ces années : le code de 1948 était clos le 4 décembre (c290aa9,
e30e4cf).

**Les textes.** `loi_1964_12_26_code_des_pensions_civiles_et_militaires` :
la loi entière (art. 1er à 14) et le code, L. 1 à L. 26 ; les articles 1er à
9 de la loi relus sur l'image, le code sur la couche texte, d'où
`confrontee_a_l_image: false`. `loi_1978_01_02_generalisation_de_la_securite_sociale` :
le titre II (art. 14 à 18), relu sur l'image. Le code de 1964 confirme ce
que les fiches lisaient dans l'index LEGI pour L. 4, L. 13 à L. 18, L. 24 et
L. 25 ; L. 24, II, nomme en plus la réforme hors mesure disciplinaire, que la
saisie ne porte pas.

**Corrigé (règle 1).**

- *Art. 7* : « jusqu'à la date d'expiration de la troisième année à compter
  de la date de la promulgation de la présente loi, l'âge exigé pour l'entrée
  en jouissance d'une pension civile est réduit pour les femmes
  fonctionnaires d'un an pour chacun des enfants qu'elles ont eus ». Version
  `code_de_1964_regime_transitoire` du décompte (dates d'effet du 1er décembre
  1964 au 26 décembre 1967), `ageDesMeresDe1964` (`ouvrir.js`), qui ne réduit
  que si l'âge réduit est atteint avant la borne. *Exemple* : une mère de
  deux enfants née en 1908, trente et un ans de services sédentaires, partie
  en janvier 1966 à cinquante-huit ans, n'avait rien avant 1968 ; elle touche
  sa pension de l'État dès son départ.
- *Art. 9* : l'officier sans vingt-cinq ans de services, radié du 1er
  décembre 1964 au 31 décembre 1966, entre en jouissance « au jour où [il
  aurait] atteint vingt-cinq ans de services ou la limite d'âge », et non à
  cinquante ans. `officierRadieAvant1967` (`ouvrir.js`), paramètre
  `officiers_radies_avant_1967` de la version `code_de_1964` de
  `ouverture_pension_militaire`, que le paquet porte désormais. *Exemples* :
  radié en janvier 1965 à quarante ans avec vingt ans de services, il
  liquidait à cinquante ans, il liquide à quarante-cinq ; radié à
  cinquante-quatre ans avec vingt ans, il liquidait à cinquante-quatre, il
  attend sa limite d'âge présumée, cinquante-sept ans (8 320 € par an au
  modèle, servis trois ans plus tard).

Tests : `tests/test_code_des_pensions_de_1964.py`, neuf cas posés à la main.

**Relecture sur Fable 5.2.** Un bloquant, corrigé : l'article 9 s'appliquait
aussi à l'officier radié avant le code ; il ne vaut que depuis le 1er décembre
1964 (art. 2, « qui seront radiés »). Corrigés aussi : la mère qui n'atteint
l'âge réduit qu'après 1967 ; les approximations du décompte étendues à la
version neuve ; les articles 5, 6 et 8 consignés. Remarques laissées : la
limite d'âge lue à la date où elle est atteinte, non à la radiation (sans
effet, cinquante-sept ans dans les deux versions présumées) ; la lecture
littérale de l'article 9, sans le plancher de cinquante ans.

**Lectures.** La date de l'article 7 est celle de l'entrée en jouissance, la
date d'effet. L'article 9 se lit à la lettre. La loi n° 78-2 ne change rien
au modèle : son article 15 récrit L. 244 (l'infirme « médicalement reconnu »,
non plus titulaire d'un avantage pour tierce personne), mais « dans des
conditions fixées par décret », décret qui n'arrive qu'en juillet 1980 ; la
fiche `assurance_volontaire_tierce_personne`, d'un chantier en cours, n'est
pas touchée.

**Au propriétaire, faits notés.** La loi de 1948 ouvrait à l'officier sa
pension d'ancienneté après trente ans de services (vingt-cinq pour le
non-officier), et sa proportionnelle, après quinze ans et trente-trois ans
d'âge, différée jusqu'au jour de l'ancienneté : le modèle lui prête les
vingt-cinq ans et les cinquante ans du code de 1964.
