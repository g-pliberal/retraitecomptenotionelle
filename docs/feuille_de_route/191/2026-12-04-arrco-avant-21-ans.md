# L'Arrco n'affilie le non-cadre qu'à 21 ans jusqu'en 1973 : rien avant

**La demande.** Le 4 décembre, l'étape 2 des trois que laisse la note
`2026-12-04-complementaire-generalisee-en-1973.md` : les années d'avant
21 ans, de 1962 à 1973, que le modèle comptait cotisées à l'Arrco pour tous
les non-cadres. Écart au texte, corrigé sans accord préalable (règle 1 du
projet). Aucun autre chantier ce jour sur l'Arrco ; la CAFAT ne bouge pas.

**Le texte.** L'accord du 8 décembre 1961 vise « le personnel ouvrier et
mensuel, âgé de vingt et un ans et d'au plus de soixante-cinq ans »
(annexe I, art. 4, JO du 31 mars 1962, `textes/apportes/`). L'avenant n° 7
du 23 novembre 1973 récrit l'article : « Sont visés [...], dès la naissance
du contrat de travail », effet au 1er janvier 1974 (JO du 29 décembre 1974,
p. 13223, relu au fac-similé ; l'arrêté du 23 décembre 1974 en exclut « et
jusqu'à soixante-cinq ans au plus »). Les avenants n° 2 à 6 à l'annexe I
(1965-1972) ne sont pas lus : le seuil est supposé tenu jusqu'à fin 1973.

**Fait.** Aucun code : le champ `affiliation_des_l_age`, posé la veille pour
l'UNIRS, se pose à 21 sur les cinq périodes de cotisation de 1961 à 1973 de
`regimes/arrco.yaml` et `regimes/arrco_tranche_2.yaml`. Il joue au scénario 1
et au compte notionnel ; le statut généralisé en 1973, par `age_du_regime`,
le suit ; le Calédonien et le cadre, services passés sans ce champ, non.
Test `test_arrco_avant_21_ans.py` (six cas, quatre vus rouges) ;
`test_versements_uniques.py` prend 1971 et 1974 au lieu de 1970 et 1973,
années d'avant 21 ans de ses assurées.

**Ce qui bouge.** Non-cadre né le 15 janvier 1950, au salaire moyen, de 16 à
65 ans : scénario 1 de 24 968,79 € à 24 431,77 € (−2,2 %), dont l'Arrco de
6 563,53 € à 6 026,52 € ; compte notionnel rétroactif de 6 471,63 € à
6 307,33 € (−2,5 %). Né en 1945, dès 18 ans : 21 651,74 € → 21 455,08 €.

**Reste, au propriétaire.** Avec la même question pour l'UNIRS de 1958 à
1961 : ces années, non affiliées, la caisse les valide-t-elle comme services
passés (75 % avant 21 ans au règlement de 1982 et au régime unique) ? Le
modèle n'en donne rien. À ouvrir : la borne de 65 ans de 1962 à 1973 ;
l'allocation des anciens salariés partis avant 1973 (étape 3).
