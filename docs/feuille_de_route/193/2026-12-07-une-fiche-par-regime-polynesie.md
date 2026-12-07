# Une fiche pour chaque régime : les deux tranches de la CPS de Polynésie

*Action 193, 7 décembre 2026.*

**La demande.** Gilles, le 7 décembre : « J'aimerais que tous les régimes
soient traités de la même façon. » Suite de
`2026-12-07-une-fiche-par-regime-asv.md`.

**Ce qui est fait.**
- `cps_polynesie` et `cps_polynesie_tranche_b` entrent dans
  `caisses_du_site.PROPRES` : 36 lignes de `effectifs_caisses_propres.csv`,
  source `cosr_polynesie_rapport_2021` (`data/sources.yaml`). Rapport public
  annuel 2021 du COSR de Polynésie française, « source CPS 2021 » : tranche
  A, lignes « Cotisants » et « Retraite + Réversion » (p. 28) ; tranche B,
  « Cotisants » et « Retraites + réversion » (p. 30), de 2003 à 2020.
- Leurs fiches (`moteur/js/pages.js`) citent la loi organique n° 2004-192,
  article 140, 4° (JORFARTI000001668814, lu dans l'index JORF), et les
  délibérations n° 87-11 AT et n° 95-180 AT (JOPF, hors JORF).
- La note des effectifs dit que le rapport date de 2021 et nomme la source
  cherchée : les rapports annuels de la CPS.
- Budget de lecture de `/caisses` relevé de 430 à 450 (444 lus), expliqué
  dans `tests/test_web.py`, la décision attendant toujours Gilles.
- Correction (règle 1, signalée par le coordinateur et par le fil « fiche
  unique ») : la ligne de la RATP citait le décret n° 2008-1514 du 30
  décembre 2008, sous un titre qui n'était pas le sien ; elle cite le
  décret n° 2008-637 du 30 juin 2008 portant règlement des retraites du
  personnel de la RATP (JORFTEXT000019103570), dans `ratp.yaml` et
  l'inventaire. Aucun calcul ne bouge.

**Exemple chiffré.** Tranche A, 2020 : 77 178 cotisants pour 34 613
pensionnés, 2,2 cotisants pour un retraité ; 76 209 pour 15 584 en 2003.
Tranche B, 2020 : 37 024 pour 13 954, 2,7 (le rapport écrit 2,65).

**Ce qui reste.**
- Des chiffres plus récents : cps.pf ne publie pas ses rapports annuels
  (le site ne rend rien sans JavaScript), le site de l'ARASS s'arrête au
  rapport de 2021 ; l'IGAS (2018) ne donne que des ratios.
- Saint-Pierre-et-Miquelon : le rapport IGAS de 2020 (vie-publique, 273653)
  n'a pas pu être téléchargé du conteneur ; Wallis-et-Futuna : rien trouvé.
- Le fil « Étudier une fiche unique par régime » déplace les bulles de
  `pages.js` dans un bloc `caisse` des YAML de régime : les fiches
  suivantes s'y écrivent, après ses deux étapes.
