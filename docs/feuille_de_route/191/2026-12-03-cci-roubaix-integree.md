# L'ancienne CCI de Roubaix entre au modèle : la rente garantie du régime général

**La demande.** Le 3 décembre, septième des fiches préparées hors du dépôt que
le propriétaire fait intégrer une à une, après le personnel de la CANSSM : le régime
spécial de l'ancienne chambre de commerce et d'industrie de Roubaix (dossier
du projet `architecture/cci-roubaix/`, préparé le 24 novembre). Sur Opus 5.5 ;
aucun autre chantier ne touchait les fichiers communs, `main` vert sur
`b6b10b3`.

**Fait.** Le statut `agent_cci_roubaix` : de 1930 à 1997 au régime
`cci_roubaix` pour le recruté d'avant 1967, au régime général et à l'Arrco
pour celui d'après (circulaire Cnav n° 34/98, préambule), au droit commun du
salarié depuis 1998 (loi n° 97-1164, art. 20). Le fichier du régime, au
format de la note 0009 : forfaitaire, 9 474,71 € (62 150 F) au millésime 1998
pour cent cinquante trimestres, en cent-cinquantièmes au-dessous, taux 100 %,
sans décote (décret n° 98-183, art. 5 et 7), à l'âge légal du régime général,
par génération depuis 2011 ; cotisation de 25,75 %, dont 7,35 % de l'agent
(décret n° 91-613, art. 16-1). Au moteur, `forfaitALaLiquidation`
(`liquider.js`) : le forfait de `FORFAITS_REVALORISES_COMME_LES_PENSIONS` suit
les coefficients des pensions du régime général parus après son millésime
(circulaire, § 325), et non les prix ; servi, il est revalorisé comme une
pension du régime général (`REGIMES_REGLE_GENERALE`). La rente est un régime à
part : elle n'entre pas au prorata de la pension de droit commun, ses
trimestres comptent pour le taux plein (§ 12, § 31215). La fiche
`cci_roubaix_transfert_1998`, celle du dossier, passe `approchee` ; elle
répond à D. 173-1 (art. 7, 2°) et déclare sans effet l'article 18,
d'exécution.

**Ce qui bouge.** Aucun témoin existant : le statut est neuf. Ce que le modèle
servait faute de statut, saisi en salarié du privé à 75,5 % du plafond, et ce
qu'il sert : né en mars 1940, à la chambre de 1960 à 1989, pension à 60 ans
en 2000, 7 709,08 € de rente (120/150, sans décote) contre 3 074,72 € au
régime général à 25 %, plus 1 608,71 € d'Arrco et d'Unirs ; né en mars 1945,
à la chambre de 1965 à 1997 puis au régime général jusqu'en 2004, 9 325,76 €
de rente et 2 030,92 € de droit commun (28/154 au taux plein), 11 356,68 €
contre 10 158,50 €, mais l'Arrco tombe de 3 598,31 € à 832,34 €, faute du
complément.

**Vérifié.** `tests/test_cci_roubaix.py`, neuf cas rouges, puis verts ; la
suite rapide, les tests des données, les confrontations et le site. Trois
cliquets relevés, à décider par le propriétaire comme ceux de la CANSSM : les
valeurs de repli, de 385 à 387, et les renvois sans texte, de 232 à 233
(l'âge légal par génération) ; les régimes calculés, de 81 à 82. Les six
exemples de la circulaire restent au dossier du projet : l'oracle ne sait pas
rejouer des périodes au jour ni les trois grandeurs de la rente.

**Reste.** Le règlement du régime spécial (1911) : la pension d'avant 1998,
supposée égale à la rente ramenée par les prix, et le complément de l'Arrco
et de l'Agirc qui la refait depuis 1998, non servi ; le remplacement, à
l'échéance du 1er janvier 1998, de la pension du pensionné de 1997 par la
rente immédiate ; la durée de date à date ; la revalorisation de 2020 par
tranche, qui lit la rente seule.

**Le rouge de l'envoi.** La course de GitHub sur `f254c55` a rougi d'un seul
test : le balayage des témoins de simulation, qui veut chaque statut témoigné
(`test_le_balayage_des_temoins_couvre_tous_les_statuts`, de la suite du site,
non de la rapide). Le statut entre à `scripts/construire_temoins.py`, et ses
témoins sont faits ; réparé dans la demi-heure.
