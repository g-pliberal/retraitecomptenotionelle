# La CNBF : le forfait gradué et la remise à l'accouchement, dans les droits comme dans le compte

**La demande.** Le 4 décembre, l'écart A19 de la liste des écarts ouverts
(avocats, régime de base), et le reste de
`2026-12-04-forfait-des-liberaux-au-prorata.md` : le compteur des droits
(`moteur/js/droit/acquerir.js`) lisait `cotisation_forfaitaire_euros` brut,
non `forfaitDeLExercice`, que le compte lit. Sur Opus 5.5. Aucun autre
chantier sur la CNBF ; `acquerir.js` à jour de `main`.

**Le texte.** L. 652-7 : le forfait croît avec l'ancienneté d'exercice, la
dernière valeur dès soixante-cinq ans ; L. 652-8 : un quart remis l'année
d'un accouchement ; barèmes de la caisse de 2016 à 2026, déjà au fichier du
régime (2025 : 351, 705, 1 106, 1 505, 1 505, 1 921 €).

**Fait.** Le forfait des droits passe par `forfaitDeLExercice`. Test :
`tests/js/forfait-gradue-de-la-cnbf-dans-les-droits.test.js`, joué par
`tests/test_forfait_gradue_de_la_cnbf_dans_les_droits.py`, vu rouge (rapport
1 au lieu de 705/351, 0,75 et 337/1 845), attendus tirés du barème.

**Ce qui bouge.** Les cotisations de la CNBF que les droits portent : le
relevé et leur cumul. La pension de base, forfaitaire, ne les lit pas : aucun
montant de pension ne bouge. Avocate née en 1995, installée en 2024 à
40 000 € de revenu, un enfant en 2025 : 18 790 € de cotisations de 2024 à
2026 au relevé, 12 039 € désormais (2024 : 5 617 → 2 871 € ; 2025 :
5 774 → 3 262 €).

**A19, non traité.** Le III de l'article 4 du décret n° 2004-1449 garde les
modalités d'avant 2004, si plus favorables, à qui comptait 169 trimestres au
31 décembre 2003 ; la seule différence connue serait la « majoration au-delà
de 220 trimestres » des barèmes (4 811 € en 2026), dont la règle n'est ni au
code ni dans les décrets lus (n° 55-413, n° 60-883, au seul sommaire de
l'index) : texte manquant, soumis au propriétaire.

**Relecture**, sur Fable 5.2 : publiable ; aucun autre régime à forfait ne
bouge, l'ASV comprise. Suite : un quatrième essai, l'année du départ depuis
2023, gradué et proratisé (705 × 6/12 contre 351 × 9/12), vu rouge quand on
retire le prorata. La fiche de paie (`remuneration.js`, et son jumeau
`remuneration.py`) garde le forfait de croisière : elle ne connaît ni le rang
d'exercice, ni l'âge, ni les naissances ; les y porter est un chantier des
deux jumeaux, soumis au propriétaire.

**A19, suite.** Les décrets n° 55-413 et n° 60-883, lus aux fac-similés du
projet (JO du 14 avril 1955, p. 3703-3706 ; du 23 août 1960, p. 7831-7832), ne
portent aucune majoration au-delà de quarante ans : le montant est fixé par
l'assemblée générale (art. 32), les modalités par le règlement intérieur
(art. 38). Le III de l'article 4 du décret n° 2004-1449 compare la règle
d'avant 2004 à R. 723-39, la surcote : c'est un supplément par année au-delà
de quarante, fixé par la caisse, hors du Journal officiel. En chemin : la
pension proportionnelle demande TRENTE ans d'exercice dès 1955 (art. 30), et
encore en 1960 ; le modèle n'en sert aucune avant 1959, puis l'ouvre à vingt
ans en citant le décret n° 60-883. L'index du JORF date le passage à vingt ans
du décret n° 69-1059 (JO du 28 novembre 1969) ; les décrets n° 62-905
(art. 30, alinéa 1) et n° 76-1060 (art. 29 à 35) le touchent aussi. Ces trois
textes sont à lire avant de corriger.

**Reste.** A19, la délibération de la caisse sur la majoration au-delà de
220 trimestres ; le seuil de trente ans, de 1955 à 1969, après lecture des
décrets n° 62-905, n° 69-1059 et n° 76-1060 ; le forfait gradué de la fiche de
paie.
