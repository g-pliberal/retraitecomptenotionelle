# L'Arrco n'affilie plus le non-cadre passé 65 ans, de 1962 à 1973

**La demande.** Le 4 décembre, la suite de
`2026-12-04-arrco-avenants-a-l-annexe-i.md` : porter la borne haute de
l'annexe I, art. 4, que le modèle ignorait. Écart au texte, corrigé sans
accord préalable (règle 1). Aucun autre chantier ce jour sur l'Arrco.

**Le texte.** « Le personnel ouvrier et mensuel âgé d'au moins vingt et un ans
et d'au plus soixante-cinq ans » (accord du 8 décembre 1961 ; avenant n° 3 du
25 mai 1967, JO du 26 mars 1968, p. 3129). L'âge se comptant en continu, la
borne tombe au 65e anniversaire, l'âge normal de la liquidation. Au
1er janvier 1974, l'arrêté d'extension de l'avenant n° 7 exclut « et jusqu'à
soixante-cinq ans au plus » (JO du 29 décembre 1974, p. 13222) : plus de borne
obligatoire.

**Fait.** Un champ de période, `affiliation_age_au_plus`, jumeau de
`affiliation_des_l_age`, lu par `partAffiliee` (`moteur/js/droit/acquerir.js`) :
l'année entière avant celle des 65 ans, les mois d'avant l'anniversaire dans
son année, rien ensuite. Posé à 65 sur les cinq périodes de 1961 à 1973 de
`regimes/arrco.yaml` et `arrco_tranche_2.yaml` ; schéma, Python et paquet le
portent. Quatre tests dans `test_arrco_avant_21_ans.py`, vus rouges. Relu sur
Fable 5.2, qui a écarté la première lecture (la veille du 66e anniversaire).

**Ce qui bouge.** Non-cadre né en juillet 1905, au salaire moyen, de 20 à
70 ans : pension au départ de 4 292,29 à 4 211,76 (−1,9 %), dont l'Arrco de
260,36 à 180,51 ; compte notionnel rétroactif de 465,16 à 442,13. Rien pour
qui est né après 1908. Témoins : 3 sur 988 bougent, −0,1 % au scénario 1
(`retraite_majoree_en_1982`, `reversion_majorations_avant_1983`, nés en 1905).

**Reste, au propriétaire.** La lecture « jusqu'à la veille du 66e
anniversaire » reste possible ; la pratique des caisses n'est pas connue.

**Le 5 décembre.** Le lot du 4 décembre, tranché par les sources, retient le
65e anniversaire (Q57) et garde la correction des 21 ans (Q101), déclarés
tous deux. Déclarés dans `docs/limites/ecarts-au-droit-positif.md`, avec
l'avenant n° 6, introuvable dans les JO lus ; les questions partent dans la
lettre à l'Agirc-Arrco.
