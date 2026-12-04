# La CAFAT de Nouvelle-Calédonie : la majoration du report au-delà de 60 ans, d'avril 1963 à mai 1985

**La demande.** Le 4 décembre, Gilles demande d'intégrer d'abord les régimes
préparés dans les fichiers du projet ; la note du même jour
(`2026-12-04-cafat-anticipation-de-1961-a-2008.md`) laissait la majoration du
report à une étape. Sur Opus 5.5, relue sur Fable 5.2 ; règle 1 du
propriétaire pour d'avril 1963 à mai 1985, où le texte est clair.

**Relu au texte.** Délibération n° 300 du 17 juin 1961, article 5 (JONC
n° 4986, p. 554) : « majorée de 4 p.cent du salaire moyen utile par année
postérieure à ces âges. En aucun cas cette majoration ne pourra dépasser vingt
pour cent ». Délibération n° 51 du 20 février 1963, article 5 nouveau (JONC
n° 5078, p. 172 et 173) : « vingt pour cent de la pension liquidée sur la base
des points acquis à l'âge de 60 ans », « 4 taux trimestriels de 1 % », le
salaire moyen utile « après 1963 celui de la dernière année de salariat ».
Délibération n° 74 du 22 mai 1985, article 4 (JONC n° 6350, p. 664), au
1er juin 1985 : les points d'après 60 ans s'ajoutent, sans majoration ; son
article 25 ne réserve pas cet article aux liquidations demandées après la
publication. Aucun texte du dossier, de 1964 à 1984, ne touche l'article 5.

**Fait.** Fiche `cafat_pension_de_base`, versions de 1963 et de 1976 :
`majoration_du_report` (1 % par trimestre, 20 % de la pension à l'âge).
Moteur : `majorationDuReport` (`moteur/js/droit/liquider.js`), ajoutée au
montant des points, son terme dit dans la formule (que
`test_toute_formule_affichee_retrouve_le_montant_de_sa_ligne` sait refaire).
Lectures du dépôt, déclarées à la fiche : le trimestre révolu après 60 ans ;
la dernière année, les douze derniers mois de salaire au régime, sous le
plafond ; la pension à 60 ans, celle des cotisations d'avant l'anniversaire
au rendement de la liquidation ; les âges de 55 et 50 ans des activités
pénibles non portés. Tests : six cas de
`tests/test_cafat_majoration_du_report.py`, posés à la main.

**Ce qui bouge.** Né en janvier 1922, au salaire moyen, à la CAFAT depuis 1958,
parti à 61 ans en janvier 1983 : quatre trimestres, 1 % chacun de 12 504 €,
+500 € ; 4 665 € au lieu de 4 165 € (+12 %). Parti à 62 ans et 1 mois : huit
trimestres, mais le plafond de 20 % de sa pension à 60 ans (4 217 €) arrête la
majoration à 843 €. Les témoins, nés après 1940, ne bougent pas.

**Relu sur Fable 5.2.** Bornes, taux et plafond tiennent au texte ; un
bogue corrigé (l'année des 60 ans d'une entrée en cours d'année, comptée
avant l'anniversaire : test ajouté) ; lectures déclarées à la fiche : le
salaire des trois années de référence d'avril à décembre 1963, la demande
sans activité après 60 ans, l'article 25 de la n° 74 (pensions déjà
liquidées). Une ambiguïté lourde, au lot : la majoration s'ajoute-t-elle aux
points d'après 60 ans, ou les remplace-t-elle ? L'article 5 de 1985, qui
« majore » les points acquis « du nombre de points procuré par l'activité
salariée exercée postérieurement à ces âges », et le plafond de 1963 assis
sur les points acquis à 60 ans plaident pour le remplacement ; l'article 8 de
1961 (« l'ensemble des salaires […] perçus durant la carrière ») et « la
pension est majorée », pour le cumul. Le code ajoute.

**Reste.** Au lot de Gilles : le cumul ou le remplacement, ci-dessus ; de septembre 1961 à mars 1963, « vingt pour
cent » de quoi (du salaire, soit cinq années, ou de la pension) et quel
salaire moyen, le texte de 1961 ne le dit pas : la majoration n'y est pas
portée. Puis les services d'avant 1961 et la naissance du régime, après le
chantier de la complémentaire ; le rendement, après les décisions 1 et 2.
