# Une fiche pour chaque régime : l'IRCEC, la CAFAT et la CSSM

*Action 193, 7 décembre 2026.*

**La demande.** Gilles, le 7 décembre : « J'aimerais que tous les régimes
soient traités de la même façon. Il faudrait connaître le ratio
cotisants/retraités. » Suite de `2026-12-07-une-fiche-par-regime-fermes.md`.

**Ce qui est fait.**
- `caisses_du_site.PROPRES` lit `effectifs_caisses_propres.csv` : cotisants,
  retraités et réserves au rapport de la caisse elle-même, une source par
  ligne (`ircec_rapports_activite`, `cafat_rapport_activite_2025`,
  `senat_avis_609_2025_mayotte`, inscrites à `data/sources.yaml`).
- Le RAAP, le RACD et le RACL (baromètres des rapports d'activité 2023 et
  2024 de l'IRCEC), dans « Indépendants et libéraux » ; la CAFAT (rapport
  d'activité 2025, « Le rapport démographique », 2023 à 2025) et la CSSM
  (avis du Sénat n° 609, fin 2024), dans une famille « Outre-mer ».
- Une caisse qui ne publie pas ses cotisants : la fiche le dit, sans
  rapport inventé, et nomme la source cherchée (`cotisantsManquent`). Une
  seule année relevée : une phrase à la place du graphique.
- Réserves sous le milliard en millions, avec leur année (fin 2024 à
  l'IRCEC, fin 2025 à la CAFAT, 10,4 Md F CFP à 8,38 € les 1 000 F).

**Exemple chiffré.** CAFAT fin 2025 : 63 574 salariés pour 42 748
pensionnés, 1,5 cotisant par retraité, contre 1,87 fin 2023 (76 253 pour
40 862) : 11 765 salariés de moins en 2024, dans la crise que le rapport
décrit. RAAP 2024 : 47 440 cotisants pour 25 554
prestataires, 1,9 ; 824 M€ de réserves, 312 mois de prestations.

**Ce qui reste.**
1. CPS de Polynésie (et sa tranche B), CPS de Saint-Pierre-et-Miquelon,
   Wallis-et-Futuna, CFE : aucun rapport en ligne trouvé avec leurs
   effectifs (COSR polynésien, rapports de la CPS, IGAS sur Saint-Pierre).
2. Le RAAP au taux aménagé, compris dans les effectifs du RAAP : pastille.
3. Les cotisants de la CSSM ; la série 2023 de la CSSM ; les années
   d'avant 2023 de l'IRCEC (rapports 2018 à 2022 en ligne).

**La suite rouge.** Le budget de lecture de `/caisses` (400 mots avant tout
dépliant) cédait depuis les régimes fermés : 459, puis 501 avec ces cinq
fiches. La note des sources passe dans un dépliant, l'introduction se
resserre : 397. Chaque bulle coûte six mots : les 48 régimes qui restent n'y
tiendront pas. À décider avec Gilles : un budget qui suit le nombre de
fiches, comme celui de la page des avantages, ou des familles repliées.
