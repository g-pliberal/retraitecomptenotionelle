# Les gérants de débits de tabac : le taux du décret au moteur, depuis 2006

**La demande.** Le 5 décembre, brancher au moteur les règles du RAVGDT
depuis 2005, pièce par pièce. Première pièce : la cotisation du gérant. Sur
Opus 5.5. Seul chantier sur le régime ; le chantier des conjoints de
commerçants, ouvert en même temps, ne déplace aucun témoin de buraliste.

**Fait.** Le fichier du régime prend une ligne de cotisation par taux du
décret depuis 2006 (fiche `ravgdt_cotisation`) : 2 % en 2006 et 2007, le
taux des autres produits du tabac de 2008 à 2016, le taux unique de 2017 à
2022, celui du continent depuis 2023. Chaque date en cours d'année est rendue
au 1er janvier le plus proche, comme la fiche le dit en approximation. Test
d'abord : `test_le_gerant_cotise_au_taux_du_decret_depuis_2006`, vu rouge à
800,00 € pour 622,00 €.

**Ce qui bouge.** À 40 000 € de remises en 2025 : 622,00 € et non 800,00 €.
Le modèle convertit encore la cotisation en rente par le rendement de 0,49 :
la pension du régime baisse d'autant, jusqu'à ce que les points se comptent
sur les remises. Témoins, scénario 1 : `statut_gerant_debit_tabac`
(−4,97 %), `…_ne_le_20_septembre_1968` (−3,79 %), `…_1965` (−3,05 %),
`…_1955` (−0,96 %), `…_1945` (−0,01 %) ; de −0,26 % à −2,70 % dans les
autres scénarios.

**Reste.** Le plafond des remises jusqu'en 2005 (hors de cette étape) ; les
points depuis 2005, la réduction, la rente ou le capital, la réversion.
