# Les chemins de fer secondaires, sixième lot : la réversion

**La demande.** Après les lots 1 à 5 (dernier : fcb7bde), la réversion du régime selon
le texte (règle 1) ; aucun autre chantier sur ce régime. Sur Opus 5.5, relu sur
Fable 5.2. La dernière course GitHub jugée (14dde26) précède le lot 5 ; son rouge
(une entrée absente du témoin des sorties) et celui du contrôle Z3 ne viennent pas de
ce lot. Le témoin des sorties porte une entrée du régime (l'actif né en 1935) que le
lot 5 déplaçait déjà, et que ce lot déplace encore : la fabrique le refait.

**Le texte.** Loi du 22 juillet 1922, article 18, dans ses rédactions de 1922, 1928,
1943 (ordonnance du 2 décembre 1944), 1960 (décret n° 60-142) et 1961 (décret
n° 61-1141) ; décret n° 70-126, article 1er, I, e, et II, article 11.

**Fait.** `reversionDe1922` (moteur/js/droit/reversion.js), branche propre lue dans
les versions de la fiche `reversion_chemins_fer_secondaires`, désormais servie
(`Reversions.FICHES`, des deux côtés) : la moitié à la veuve, rien au veuf
(`veuve_seule`) ; la condition de mariage lue au dernier jour de service au réseau
(`cessationDe1922`, comme `pensionDe1922`), ou au décès qui le précède : trois ans
avant 1960, deux depuis, sauf enfant né avant la cessation ; depuis 1960, un enfant né
au décès et trois ans de mariage, jouissance immédiate, ou six ans de mariage si
l'agent avait l'ancienneté (`ancienneteDe1922` : trente ans, ou vingt-cinq après
quinze d'actif, stage ôté), jouissance aux 55 ans de la veuve ; la moitié de la
majoration pour enfants de l'agent parti après le 30 septembre 1968, si la réversion
prend effet depuis le 1er mars 1970. La fiche se choisit aussi au décès : avant le 14
février 1960 (décret n° 61-1141), l'ancienne règle. Vingt tests.

**Ce qui bouge.** Sédentaire né en 1930, agent de 1950 à 1989, marié en 1955, mort le
10 juin 2000 : sa veuve reçoit 7 177,64 € par an dès le 1er juillet 2000 (la moitié de
14 355,27 €), au lieu de rien. Les témoins des agents nés en 1925 et 1935 bougent par
leur réversion à l'essai.

**La relecture** (Fable 5.2) : la cessation était le départ, non le dernier jour de
service ; la version se choisissait sans le décès (février 1960) ; le champ `effet` de
la fiche était périmé ; trois ans « moins un jour » admis. Corrigé sous sept tests.

**Reste** (déclaré à la fiche) : les orphelins, le remboursement du compte avant
quinze ans, la réforme, l'accident de service, l'allocation des veuves d'avant 1960,
la majoration de la veuve dont la réversion prend effet avant mars 1970. À soumettre
à Gilles : le veuf, que le texte ne nomme pas, la pratique de la CNAV depuis 1992
étant inconnue. Restent aussi du régime : la part des employeurs, les coefficients de
1984 à 1992, le champ de saisie de la catégorie.
