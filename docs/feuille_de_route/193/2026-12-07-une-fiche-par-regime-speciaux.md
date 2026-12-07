# Une fiche pour chaque régime : cinq régimes spéciaux de plus

*Action 193, 7 décembre 2026.*

**La demande.** Gilles, le 7 décembre : « J'aimerais que tous les régimes
soient traités de la même façon. Il faudrait connaître le ratio
cotisants/retraités. » Suite de `2026-12-07-une-fiche-par-regime-liberaux.md`.

**Ce qui est fait.**
- Le FSPOEIE et la CRPN (tranche 1) étaient déjà aux compléments du COR de
  juin 2024 : cotisants, retraités, financement, comptes de 2010 à 2070, et
  pour la CRPN ses réserves (5,1 Md€ fin 2025, 70 mois). Ils entrent dans
  `caisses_du_site.CAISSES` et ont la fiche entière des dix-huit.
- La Cavimac, l'Opéra de Paris et la Comédie-Française, que le COR ne suit
  pas : `caisses_du_site.CCSS` lit `effectifs_ccss.csv`, le tableau 1 du
  chapitre 4 des rapports à la Commission des comptes de la Sécurité sociale
  (octobre 2024, octobre 2025, mai 2026 : années 2023 à 2025). Les
  « retraités » y sont les bénéficiaires d'une pension de vieillesse, droit
  direct et réversion ; la fiche le dit. Source `dss_ccss_effectifs_regimes`.
- Financement, réserves, comptes : la fiche dit « pas encore relevé », sans
  le renvoi aux caisses de libéraux, propre aux sections.

**Exemple chiffré.** Cavimac 2025 : 17 610 cotisants pour 30 746
bénéficiaires (35 857 en 2023). FSPOEIE 2024 (COR) : 17 349 cotisants pour
63 318 retraités, 3,6 retraités par cotisant ; l'État verse 76,7 % de ses
ressources.

**Ce qui reste.**
1. Les régimes fermés du fichier (ex-SEITA, CRRFOM, CRCFE) : zéro cotisant,
   que `personnagesDeLaCaisse` ne sait pas dessiner ; puis les 53 autres,
   famille par famille (IRCEC, CPS, CAFAT, CSSM, MSA RCO, CNBF
   complémentaire, ASV...).
2. Le financement des régimes de la Commission : ses tableaux de charges et
   produits (Cavimac, tableau 13 du rapport d'octobre 2024).
3. Les régimes absents du tableau (Assemblée nationale, Sénat : « nd »).
