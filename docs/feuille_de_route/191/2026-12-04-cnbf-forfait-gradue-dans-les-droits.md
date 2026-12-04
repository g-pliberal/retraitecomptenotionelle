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
l'index) : texte manquant, renvoyé au lot de Gilles.

**Relecture**, sur Fable 5.2 : publiable ; aucun autre régime à forfait ne
bouge, l'ASV comprise. Suite : un quatrième essai, l'année du départ depuis
2023, gradué et proratisé (705 × 6/12 contre 351 × 9/12), vu rouge quand on
retire le prorata. La fiche de paie (`remuneration.js`, et son jumeau
`remuneration.py`) garde le forfait de croisière : elle ne connaît ni le rang
d'exercice, ni l'âge, ni les naissances ; les y porter est un chantier des
deux jumeaux, renvoyé au lot.

**Reste.** A19, le texte de la majoration au-delà de 220 trimestres ; le
forfait gradué de la fiche de paie.
