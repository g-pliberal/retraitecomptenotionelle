# La complémentaire de la CARPIMKO : les cotisations achètent des points au prix de l'année

Correction au titre de la règle 1 du projet, relevée le 31 décembre 2026 par
l'examen des tests qui figeaient une erreur. Même défaut, même remède que pour
les dentistes (`2026-12-05-carcdsf-points-au-prix-de-l-annee.md`).

## Ce qui était faux

Quatre choses, toutes dans les données ; le moteur n'a pas bougé.

- **Le rendement de l'année du départ, appliqué à toute la carrière.** Le modèle
  portait chaque cotisation aux prix de l'année du départ et la servait à 5,49 %
  (2026). Le règlement compte des points (arrêté du 10 juillet 2026, III, articles
  1er et 8, JORFARTI000054435915) : quatre par an de 1956 à 1967, six en 1968,
  huit de 1969 à 1995 ; huit de forfait et vingt-deux au plus de proportionnelle
  de 1996 à 2025 ; depuis 2026, la cotisation divisée par le coût du point. La
  caisse servait 23,07 % en 2000 et 14,06 % en 2009, écrit la CNAVPL.
- **Les forfaits de 1984 à 2001**, ramenés de celui de 2002, quand le Journal
  officiel publie chacun d'eux.
- **Les montants de 2005 et de 2006** : les décrets les écrivent sans unité, le
  récupérateur les sautait, et la fiche en avait mis d'autres.
- **Les années 1956 à 1983** : non comptées, à qui partait ensuite.

## Ce qui les remplace

- Le prix du point : le forfait de l'année divisé par ses points. Il se vérifie :
  3 % de l'assiette entière y font vingt-deux points, chaque année de 1996 à 2025.
- La valeur du point : le document que la caisse lie à sa page « Calcul de ma
  retraite » (2010 à 2025) et la page elle-même (2026) ; pour 2009, puis 2000 à 2008,
  le document n° 11 de la CNAVPL pour la séance du COR du 8 avril 2009 (annexe 5 et
  graphique de la p. 16).
- `scripts/fetch/carpimko_points.py` les saisit, trois sources de
  `verifier_donnees.py` les confrontent (`haute`, `moyenne`, `estimee`) ;
  `tests/test_carpimko_complementaire.py` part des montants des décrets et de la
  valeur publiée, jamais de ce que rend le moteur.

**La caisse donne un exemple entier** (page « Cumul emploi-retraite ») : quarante-deux
ans de cotisation, un revenu constant de 47 429 €, une retraite demandée au 1er janvier
2025, 9 576 € par an de complémentaire. Le modèle servait 5 155,87 € ; il sert 9 622,76 €.

## Ce qui bouge

Infirmière ou kinésithérapeute au salaire moyen, aux réglages ordinaires du site, en
euros de 2026 par an.

| Cas | Complémentaire avant | Après | Pension totale avant | Après |
|---|---|---|---|---|
| Née le 15 mai 1959, installée en janvier 1983, partie le 1er juillet 2026 | 3 991,06 € | 9 195,31 € (398,22 points × 21,48 € × 1,075) | 20 913,19 € | 26 117,44 € |
| La même, partie le 1er janvier 2025 | 4 584,88 € | 8 270,55 € | 20 042,21 € | 23 727,88 € |
| Née en mai 1945, de 22 à 65 ans | 3 822,92 € | 8 594,67 € | 20 957,17 € | 25 728,92 € |
| Née en mai 1965, de 22 à 64 ans | 3 974,18 € | 7 948,66 € | 18 458,48 € | 22 432,95 € |
| Née en mai 1980, de 23 à 64 ans | 6 072,25 € | 7 890,58 € | 19 734,20 € | 21 552,53 € |
| Née en mai 1990, de 23 à 64 ans | 7 526,00 € | 8 327,82 € | 21 365,43 € | 22 167,25 € |

Plus la carrière est ancienne, plus elle monte : inflation déduite, le point
coûtait en 2000 près de quatre fois moins qu'en 2026, et en 1980 cinq fois moins.

Les pensions prises avant 1984 ont maintenant leur complémentaire, aux règles de 1984,
présumées. Qui partait avant 65 ans voit du même coup sa base et son ASV attendre cet
âge, au lieu d'être servies tout de suite : née en mars 1918, partie à 60 ans en avril
1978, 2 562,24 € par an d'alors au lieu de 874,08 €, dont 542,68 € de complémentaire.

Quatre valeurs attendues de `tests/test_sections_liberales.py` figeaient
l'ancien calcul (3 octobre 2015, nés avant 1956, statuts de 1984, trimestre
civil) : elles se posent désormais en points du règlement fois la valeur publiée.
Dans la fiche `carpimko_ages_2015`, les cas posés sont refaits, et une erreur que
le moteur ne faisait plus depuis le 21 novembre (les nés avant 1930) est rayée.

Relu par un second Opus 5.6 : rien de bloquant. Ses remarques sont reprises ; l'une
d'elles fait la suite.

## La date d'effet, au trimestre civil

Le modèle servait la complémentaire le premier du mois qui suit l'âge pour toute date du
5 juin 1987 au 17 juillet 2026, faute d'avoir lu les statuts d'alors. Ceux d'août 2022
(article 13, [sur le site de la caisse](https://www.carpimko.com/Portals/0/Les%20statuts%20du%20regime%20complementaire%20d%27assurance%20vieillesse%20-%20janvier%202023_1.pdf))
ont les mots de 1984 (article 11) et de 2026 (article 7) : « fixée au premier jour du
trimestre civil qui suit la demande ». La caisse l'illustre : une demande du 5 juillet
prend effet le 1er octobre. La règle vaut donc depuis 1984 (`effet_au_trimestre_civil`) ;
que la phrase n'ait pas changé entre 1984 et 2022 est présumé, quatre arrêtés n'étant
qu'au Bulletin officiel.

Né le 10 mai 1959, entré à 26 ans, au salaire de deux Smic, 67 ans en mai 2026 :
12 659,45 € par an dès le 1er juin 2026 auparavant, 12 813,84 € dès le 1er juillet
maintenant, un trimestre civil d'ajournement de plus étant entier (1,0375). Cinq tests
figeaient le premier du mois.

Relu par un second Opus 5.6 : deux tests de plus figeaient l'ancienne date, et six
phrases des fiches la disaient encore ; corrigés.

## Ce qui reste

- La valeur du point d'avant 2000 n'est publiée nulle part : le moteur ramène
  celle de 2000 par les prix, soit un rendement d'environ 30 % de 1986 à 1989, quand
  la CNAVPL l'écrit « supérieur à 30 % à la fin des années 80 » : un minimum.
- Le décret de 1982 (JO du 30 juillet 1982) et ceux de 1956 à 1979 ne sont pas lus,
  ni leurs numéros du Journal officiel rangés. Les points n'en dépendent pas ; les
  cotisations des scénarios notionnels, si.
- L'année commencée ou finie en cours de route est au prorata, sans texte qui le dise.
- Ne sont pas servis : les classes facultatives d'avant 1996 et le supplément de
  points des kinésithérapeutes, orthophonistes et orthoptistes affiliés avant le
  31 décembre 1982.
- Les cotisations d'après 2026 restent au rendement, faute de prix publié.
- La pension de base, que R. 643-6 du code de la sécurité sociale date aussi du trimestre
  civil, et l'ASV restent servies au premier du mois : la règle de la base est écrite et
  attend le propriétaire (action 192, étape 3).
