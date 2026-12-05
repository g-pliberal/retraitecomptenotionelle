# Les gérants de débits de tabac : la réversion depuis 2006

**La demande.** Cinquième pièce du branchement du RAVGDT, le 5 décembre. Sur
Opus 5.5, relue sur Fable 5.2. Seul chantier sur le régime ; l'âge
d'ouverture n'est pas touché (question au propriétaire).

**Fait.** `reversionTabac` (`moteur/js/droit/reversion.js`), pour la fiche
`ravgdt_reversion`, que `Reversions.FICHES` porte (JavaScript et Python), et
l'inventaire des avantages : articles 20 et 24, rédactions de 2005 et de
2018, pour un décès depuis 2006. La moitié des points que retient
l'allocation du défunt (sa pension au départ, que l'échéancier passe,
`pensionsAuDepart`, sans la réduction de l'article 11, sur la valeur de
service de sa date d'effet), servie à la valeur du décès ; deux ans de
mariage sauf enfant ; soixante ans ; le trimestre civil qui suit la demande,
le mois qui suit le décès pour le conjoint d'un allocataire de 2006 à 2018.
Plus de quinze ans, 200 points au moins ; de sept à quinze ans, la rente à
150 points, sinon un capital de dix annuités, compté en rente (motif
`capital`, aussi dans `pages.js`). Avant 2006 : `non_portee`. Test d'abord.

**Relecture.** Fable 5.2 a trouvé deux défauts, corrigés par leur test : les
points lus sur la pension revalorisée, non sur celle du départ (422,00 € et
non 437,29 € en 2015), et les années d'un gérant mort avant son départ
comptées jusqu'au départ déclaré.

**Hors champ.** Avant 2006 ; l'enfant à charge avant soixante ans ; les
orphelins ; l'allocation du conjoint qui continue le débit. Au propriétaire :
le capital de réversion quand le gérant a reçu le sien ; la réduction (lue
hors des points).

**Ce qui bouge.** Cas 6 du dossier : 1 006,89 € par an au veuf, au lieu de
rien. Cas 4 : un capital de 996,11 €. Aucun témoin ne porte de réversion de
buraliste.

**Réparé après l'envoi.** Le contrôle Z3 trouvait le renvoi `rente_ou_capital`,
cité depuis 2006, sur une ligne de liquidation partie de 2005 : la ligne est
coupée au 1er janvier 2006, sans effet sur un calcul. La garde des
présomptions rejetait une égalité de la pension du défunt dans un test de la
réversion, qui n'en vérifie plus que le montant.

**Lot du 4 décembre (Q94, Q95).** Lectures retenues par les sources, déclarées
à la fiche et posées à la Caisse des dépôts : la réversion garde la réduction
définitive de l'article 11 (cas 2 : 896,13 € par an, non 1 006,89 €) ; le
gérant payé en capital ne laisse rien à reverser (`rien_apres_un_capital` ;
cas 4 : rien, non 996,11 €). Tests d'abord.
