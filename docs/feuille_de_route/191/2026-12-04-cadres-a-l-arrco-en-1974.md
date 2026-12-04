# Le cadre à l'Arrco en 1974 seulement : ses années de 1961 à 1973 en services passés

**La demande.** Le 4 décembre, l'étape 1 des trois que laisse la note
`2026-12-04-complementaire-generalisee-en-1973.md` : les cadres, que le
modèle faisait cotiser à l'Arrco dès 1961. Sur Opus 5.5, relu sur Fable 5.2.
Aucun autre chantier ce jour sur l'Arrco ni l'Agirc ; celui des non-cadres
de 1973 ne fait plus que surveiller la suite.

**Le texte.** Lu au fac-similé du JO du 29 décembre 1974 (p. 13222-13223) :
le protocole du 6 juin 1973 affilie les cadres à l'Arrco à 4 % sous le
plafond (art. 1er et 2), au 1er janvier 1974 si leur taux de tranche B est
d'au plus 12 %, en 1975 jusqu'à 15 %, en 1976 au-delà (art. 3) ; l'avenant
n° 7 l'inscrit à l'annexe I, effet au 1er janvier 1974. La validation des
années d'avant tient à la règle générale (annexe A, art. 21, § 2, de 2018).

**Fait.** Sur `salarie_prive_cadre` et `salarie_prive_cadre_entreprise_recente`,
la période de 1961 à 1973 porte `services_passes: {regimes: [arrco],
pension_depuis: 1974}` ; 1974, du taux contractuel de 8 % de la fiche de
l'Agirc. Fiche neuve `services_passes_cadres_1974`, limite de
`regimes/arrco.yaml` récrite, compteur de `test_services_passes.py` de 13 à
15, test `test_cadres_arrco_1974.py`. Aucun code.

**Ce qui bouge.** Cadre né le 15 janvier 1930, au double du salaire moyen,
de 21 à 65 ans : scénario 1 inchangé (21 100,73 €) ; compte notionnel
rétroactif de 3 630,75 € à 3 414,15 € (−6,0 %). Né en 1915 : de 1 096,67 €
à 999,47 € ; en 1945 : de 7 652,15 € à 7 417,79 €. Né en 1908, parti en 1973 :
164,92 € d'Arrco en moins au scénario 1, qu'il n'avait pas. La garantie de
2024 monte de 37 346 à 37 504 M€ par ce seul changement (`test_controle_drees_panorama.py`,
bornes remesurées). La fiabilité de l'Arrco du cadre parti depuis 1974 passe
de « moyenne » à « estimée », par le mécanisme des services passés.

**La relecture.** Fable 5.2 : la règle conforme au fac-similé, et le scénario
1 identique sur 144 cas (deux statuts, nés de 1905 à 1960, débuts à 16, 18
et 21 ans, départs à 60 et 65 ans). Bloquant : les fichiers fabriqués non
refaits, d'où `regenerer.py` avant l'envoi. Ajoutés à la fiche : l'art. 4,
1°, qui retire au compte des cotisations versées ; les années 1947-1960 du
cadre sans point Arrco ; le cadre déjà retraité en 1974.

**Reste, étapes à ouvrir.** 2. Les années d'avant 21 ans de 1962 à 1973 à
l'Arrco, cotisées à tort pour tous les non-cadres (code : borner une
affiliation par l'âge ; le champ `age_du_regime` ne vaut que pour les
services passés). 3. L'allocation des anciens salariés partis avant 1973.
