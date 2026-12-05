# Le minimum du libéral, l'année au revenu nul

**La demande.** Noté le 4 décembre par l'action 177
(`../177/2026-12-04-minimum-au-revenu-nul.md`) : le libéral qui déclare 0 €
ne cotisait sur rien, D. 642-4 n'ayant pas été relu sur ce point. Sur Opus
5.5, relu sur Fable 5.2 ; seul chantier sur la CNAVPL.

**Le texte.** Les sept rédactions de D. 642-4 depuis 2004 posent le plancher
(200 SMIC horaires, 5,25 %, 7,7 %, 11,5 % du plafond, 450 SMIC horaires depuis
2023) sans excepter l'année au revenu nul ; L. 642-2 puis L. 642-1 non plus.
Les dispenses de droit commun (RSA, prime d'activité, saisonnier) sont déjà
dans `dispenses_assiette_minimale.yaml`.

**Fait.** `revenu_nul: oui` sur les six lignes du libéral
(`assiette_minimale_independants.csv`). Test :
`tests/test_cnavpl_cotisation_minimale.py` : à 0 € en 2020, 60,95 points
(525 × 0,115 + 25 × 0,115 / 5), autant qu'à 1 €. Aucun cas témoin ne bouge.

**Relecture Fable.** Conforme. Écart déclaré aux approximations, pour le lot
du propriétaire : la ligne à 0 €, cotisée, acquiert aussi les points des
complémentaires et de l'ASV au minimum de leur barème, que leurs statuts ne
disent pas relus.
