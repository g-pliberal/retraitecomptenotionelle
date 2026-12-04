# La complémentaire des non-cadres des secteurs généralisés en 1973

**La demande.** Le 4 décembre, l'intégration du dossier du projet
« complementaire-1961-1972 » (23 novembre), parmi les régimes restés hors
de GitHub. Sur Opus 5.5, relu sur Fable 5.2. Aucun autre chantier ce jour
sur l'UNIRS ou l'Arrco ; celui de l'UNIRS a fini le 3 au soir.

**Fait.** Le statut `salarie_prive_non_cadre_generalise_en_1973` : le
non-cadre d'un secteur que l'accord du 8 décembre 1961 n'avait pas atteint.
Ses années de 1949 à 1972 sont des services passés, servis à une pension
prise depuis 1973 (loi n° 72-1223, art. 1er, 5 et 6 ; arrêté du 25 juin
1973) ; le compte notionnel n'en porte rien. Le dossier datait d'avant
l'UNIRS au modèle : les périodes suivent celles du non-cadre d'aujourd'hui
(UNIRS de 1958 à 1961, Arrco depuis 1962). Fiche
`services_passes_generalisation_1973` ; limite de `regimes/arrco.yaml`
récrite ; compteur de `test_services_passes.py` de 10 à 13.

**La relecture.** Fable 5.2 a trouvé un bloquant : de 1958 à 1961, un
service passé valait l'année entière avant 21 ans, quand le salarié couvert
n'a rien (l'UNIRS n'affilie qu'à 21 ans). Corrigé par le test, puis par le
champ `age_du_regime` d'une règle `services_passes` : l'année où le régime
existait vaut une année cotisée, âge compris (`acquerir.js`). Le
Calédonien, sans ce champ, ne bouge pas. Trois textes corrigés (salaire
moyen et non plafond ; le « million d'actifs » du Sénat compte aussi
l'Ircantec et l'agricole ; l'égalité des points est une convention).

**Ce qui bouge.** Rien pour les statuts existants. Né le 15 janvier 1930,
au salaire moyen, de 21 à 65 ans : scénario 1 de 13 792,62 € dans les deux
statuts ; compte notionnel rétroactif de 2 757,86 € à 2 504,79 € (−9,2 %).
Né en 1915 : de 780,43 € à 665,91 € ; en 1945 : de 5 335,66 € à 5 118,73 €.

**Reste, étapes à ouvrir.** 1. Les cadres : l'Arrco obligatoire en 1974,
1975 ou 1976 seulement (protocole du 6 juin 1973), en services passés de
1961 à 1973, sur les deux statuts de cadre (données). 2. Les années d'avant
21 ans de 1962 à 1973 à l'Arrco, cotisées à tort pour tous les non-cadres
(code). 3. L'allocation des anciens salariés partis avant 1973, non servie.
