# Les dates propres des organismes, et leurs retraités selon la DREES

Fin de l'étape 3 de la page « Les caisses », le 6 décembre 2026 : les deux
points que la note `2026-12-06-toutes-les-caisses-dans-le-temps.md` laissait.

**Les dates des organismes.** `_gestionnaires.yaml` porte, pour 21 organismes,
`creation` et `fin` (`annee`, `texte`) : la Cnav (1967), la Caisse des dépôts
(1816), le FSPOEIE (1928), la CNRACL (1945), l'Agirc (1947-2019), l'Arrco
(1961-2019), l'Agirc-Arrco (2019), l'Ircantec (1971), l'IPACTE et l'IGRANTE
(fin 1971), l'ERAFP (2004), la CNIEG (2005), la CRP RATP (2006), la CPRP SNCF
(2007), la CRPCEN (1937), la CNAVPL, la Cancava, l'Organic (1948, les deux
dernières reprises par le RSI en 2006), la CNBF (1948), le RSI (2006-2020), le
CPSTI (2018). La table les préfère aux dates des régimes et cite le texte ; les
56 autres gardent celles de leurs régimes, marquées « dates de ses régimes ».
Le RSI va donc de 2006 à 2020, non plus de 1979. Restent à dater, avec leurs
textes : la Cavimac, l'Ircec, la CRPN, l'ENIM, les sections de la CNAVPL, les
caisses de l'Opéra, de la Comédie-Française, de la Banque de France, la CFE.

**Les retraités.** `caisses_du_site.RETRAITES_DREES` relie 18 organismes à
leurs codes de `effectifs_retraites.csv` (EACR) ; la table donne la dernière
année et la première. C'est la seule démographie de la Cavimac (28 968 en
2024) et du FSPOEIE (62 155). Les sections de la CNAVPL (CARMF, Cipav…) n'ont
aucune série ouverte : la DREES ne dénombre que la CNAVPL entière ; leurs
rapports annuels un par un, chantier à part.

**Les tests.** `test_page_caisses.py` : les dates et les textes des 21, vus
rouges ; les retraités de la Cavimac, du FSPOEIE, de la Banque de France.
