# L'IGRANTE : les dix années de services, ou le remboursement des cotisations

**La demande.** Le 5 décembre, l'écart B5 du relevé des écarts : l'arrêté du
17 février 1960, articles 9 et 23, non servis (règle 1). Q92 tranchée par le
propriétaire : la lettre, « services accomplis », sans date. Aucun autre
chantier en cours ne touchait l'IGRANTE, l'IPACTE ni l'Ircantec.

**Lu**, aux fac-similés : l'article 9 (« justifier de dix années de services
accomplis en qualité d'agent non titulaire ») et l'article 23 (« le
remboursement de l'ensemble des cotisations qu'ils ont versées à leur
compte », au plus tôt à 65 ans) au JO du 1er mars 1960 (dépôt privé des
fac-similés) ; l'arrêté du 7 janvier 1963 (JO du 13 janvier 1963), qui compte
les périodes des institutions de l'article L. 4 ; l'arrêté du 12 janvier 1967
(JO du 20 janvier 1967, p. 796), article 1er, qui ajoute celles des régimes
des articles 61 et 65 du décret n° 46-1378.

**Fait** (`moteur/js/droit/anciennete.js`, champs `services_minimum_annees` et
`services_des_autres_regimes` des deux fiches de l'IGRANTE ; tests dans
`tests/test_non_titulaires_avant_l_ircantec.py`, vus rouges) : avant 1971,
sous dix ans de services, l'allocation n'est pas attribuée, et l'agent reçoit
sa part des cotisations, 1 % du salaire sous le plafond, sans intérêt.
Exemple : une seule année 1965 à 9 792 F, pension demandée en 1970 : au lieu
d'un versement unique de 188,31 points (majorés en 1968), 69,47 €, 97,92 F remboursés,
14,93 €. Les services d'avant 1960 comptent ; les années de points Agirc,
Arrco, UNIRS ou IPACTE dès le 15 janvier 1963 ; les années des régimes
spéciaux et de la fonction publique dès le 22 janvier 1967. Aucun cas témoin
ne bouge : ceux de l'IGRANTE partent après 1971.

**Présomptions et limites.** La liste des régimes des articles 61 et 65 du
décret de 1946, non lue, est prise pour les familles `special` et
`fonction_publique`. Le remboursement est versé à la liquidation, et non à
soixante-cinq ans ; la veuve et les orphelins de l'article 23, alinéa 2, et la
cessation de tout emploi de l'article 9, alinéa 1, ne sont pas portés.
L'IPACTE (arrêté du 12 décembre 1951, articles 5 et 17) a la même condition,
non servie : les champs la porteraient.

**La relecture.** Sur Fable 5.2. Corrigés avant l'envoi, chacun par son test :
l'année des 65 ans, tronquée deux fois quand la ligne l'était déjà (dix ans
comptés 9,79, refus à tort) ; l'année du départ, comptée en entier au lieu de
s'arrêter à la date d'effet (« lors de la liquidation »), au décompte comme au
remboursement ; la tranche 2 sans point, qui portait un remboursement nul.
