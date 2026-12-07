# Une fiche pour chaque régime : les dix complémentaires des libéraux d'abord

*Action 193, 7 décembre 2026.*

**La demande.** Gilles, le 7 décembre : « Pourquoi 71 régimes sans fiche ?
J'aimerais que tous les régimes soient traités de la même façon. Il faudrait
connaître le ratio cotisants/retraités et toutes les autres informations qui
existent pour les gros régimes. » Les dix-huit fiches venaient toutes des
compléments du COR de juin 2024, qui ne suit que ces régimes.

**Ce qui est fait.** Les complémentaires des dix sections de la CNAVPL (Cipav,
CARMF, CARPIMKO, CAVP, CARCDSF, CAVAMAC, CAVEC, CPRN section C, CARPV, CAVOM)
ont leur bulle et leur fiche aux sept questions. `caisses_du_site.SECTIONS`
les lit dans `effectifs_sections_cnavpl.csv` (recueil 2025, exercice 2025) :
cotisants, allocataires de droit direct, et leur suite sans trou jusqu'en
2025 ; le point de 2026 là où prix et valeur sont publiés (CARMF, Cipav,
CARCDSF, CARPV). Chaque entrée du paquet porte `source` (« COR » ou
« CNAVPL ») et `annee`. Ce que le dépôt n'a pas pour elles, financement,
réserves une à une, recettes et dépenses, la fiche le dit
(`PAS_ENCORE_RELEVE`), au lieu d'un « Aucune réserve » faux. Le budget de
lecture de `/caisses` passe de 300 à 400 mots, pour 373 lus.

**Ce qui reste, une session par étape.**
1. Les 61 autres régimes vivants, famille par famille : fiche et bulle, texte
   tiré de leur fiche de règles, chiffres là où le dépôt les a déjà (DREES :
   FSPOEIE, Cavimac, MSA RCO, CNBF complémentaire ; COR : CRPN cotisants).
2. Les cotisants et les retraités qui manquent, aux sources officielles :
   rapports annuels des caisses (IRCEC, CRPN, CPS, CAFAT, CSSM), Commission
   des comptes de la Sécurité sociale, annexes du budget (CAS Pensions,
   régimes sociaux et de retraite).
3. Financement, recettes, dépenses et réserves de chaque section (recueil
   CNAVPL, rapports des caisses).
4. Ce qui manque aux dix-huit : la pension moyenne (EACR, colonne `mont`).
   Le budget de lecture grandira avec les bulles : 89 en tout.
