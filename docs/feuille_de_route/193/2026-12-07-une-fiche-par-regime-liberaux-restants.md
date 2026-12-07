# Une fiche pour chaque régime : les libéraux restants, et les buralistes

*Action 193, 7 décembre 2026.*

**La demande.** Gilles, le 7 décembre : « J'aimerais que tous les régimes
soient traités de la même façon. » Suite de
`2026-12-07-une-fiche-par-regime-polynesie.md`, après la fusion des bulles
dans les fiches de régime (action 196).

**Ce qui est fait.**
- Une fiche peut dire qu'aucun effectif n'est publié à part :
  `caisses_du_site.SANS_CHIFFRES`, une fiche tout entière vide de chiffres,
  et un champ `effectifs_manquent` du bloc `caisse`, qui nomme la source
  cherchée. La page met sa bulle à la plus petite taille (« effectifs ? »),
  écrit « ? » à la première question et la source à la sixième.
- Six fiches ainsi : les PCV des auxiliaires médicaux (CARPIMKO), des
  dentistes et des sages-femmes (CARCDSF), des biologistes (CAVP) ; la
  section B des notaires ; le RAAP à demi-taux des auteurs du RACD et du
  RACL. Chacune cite les textes de sa ligne d'inventaire.
- Les gérants de débits de tabac (RAVGDT) entrent dans `PROPRES` : une ligne
  de `effectifs_caisses_propres.csv`, source
  `pap_2026_regimes_sociaux_retraite` (`data/sources.yaml`), PAP de la
  mission « Régimes sociaux et de retraite » du PLF 2026, programme 195,
  action 08 (p. 61).
- Budget de lecture de `/caisses` relevé de 450 à 505 (501 lus), expliqué
  dans `tests/test_web.py`, la décision attendant toujours Gilles.

**Exemple chiffré.** RAVGDT, 2022 : 25 078 cotisants pour 37 696
pensionnés, un cotisant pour 1,5 retraité (le PAP écrit un ratio de 0,67).

**Cherché sans résultat, ce jour-là.**
- Saint-Pierre-et-Miquelon : le rapport annuel 2024 de l'IEDOM donne les
  dépenses de la branche vieillesse de la CPS (17,4 M€), pas ses effectifs ;
  le rapport IGAS de 2020 reste inaccessible du conteneur.
- Wallis-et-Futuna : le rapport IEOM 2021 compte 833 retraités de la CPSWF
  (822 en 2020), sans cotisants ; les rapports plus récents restent à lire.
- La Commission des comptes (mai 2026, tableau 1 du chapitre 4) n'a rien de
  plus : l'Assemblée nationale et le Sénat y sont « nd ».
- Le rapport annuel 2024 de la direction des politiques sociales de la
  Caisse des dépôts nomme ses fonds (RAVGDT, ATC-ICNA, SUDAC, PREF-HR...)
  sans leurs effectifs.
- Les PAP d'avant 2026, pour une série du RAVGDT, ne sont pas lus.
