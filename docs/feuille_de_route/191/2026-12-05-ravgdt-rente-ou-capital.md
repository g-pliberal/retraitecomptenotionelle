# Les gérants de débits de tabac : la rente ou le capital depuis 2006

**La demande.** Quatrième pièce du branchement du RAVGDT, le 5 décembre. Sur
Opus 5.5, relue sur Fable 5.2. Seul chantier sur le régime ; l'âge
d'ouverture n'est pas touché (question au propriétaire).

**Fait.** `renteOuCapitalTabac` (`moteur/js/droit/liquider.js`), sous le
renvoi neuf `rente_ou_capital: ravgdt` (schéma, chargeur, paquet ; fiche
`ravgdt_rente_ou_capital`, qui entre au paquet) : article 16, rédaction de
2005, pour une date d'effet depuis 2006. Quinze ans de services, la rente sur
400 points au moins ; de sept à quinze ans et plus de 300 points, les
quinzièmes ; sinon un capital de dix annuités proratisées, que la pension
porte (`capital`), réduction d'âge comprise. Les années : `anneesDExercice`,
complètes, une au moins. Les points : le montant avant réduction sur la
valeur de service, ceux d'avant 2005 au rendement compris. Test d'abord.

**Relecture.** Fable 5.2 a trouvé deux défauts, corrigés par leur test : une
date d'effet de 2005 rendait `NaN` (la version de 1991 a un minimum de
points), et un compte sans point depuis 2005 sautait la règle.

**Hors champ.** Avant 2006 ; l'allocation du second époux ; le capital
compté en rente aux totaux (dit à la fiche).

**Ce qui bouge.** Cas 3 du dossier, 11 exercices à 40 000 € de 2015 à
2025 : 1 177,40 € au lieu de 1 605,55 €. Cas 4, 6 exercices à 20 000 € :
un capital de 1 992,23 €. Cas 5, 16 exercices à 8 000 € : 968,00 € au lieu
de 835,00 €. Aucun témoin ne bouge : ceux des buralistes ont tous quinze ans
et plus de 400 points.
