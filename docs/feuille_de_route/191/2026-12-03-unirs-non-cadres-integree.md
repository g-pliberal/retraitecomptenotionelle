# L'UNIRS des non-cadres entre au modèle : 1958 à 1961, trois plafonds, points à 4 %, services passés

**La demande.** Le 3 décembre, dixième des fiches préparées hors du dépôt que
le propriétaire fait intégrer une à une, après la Compagnie générale des eaux : la
complémentaire des non-cadres avant la généralisation (dossier du projet
`architecture/unirs-non-cadres-avant-1962/`, préparé le 24 novembre). Sur
Opus 5.5, relu sur Fable 5.2 ; aucun autre chantier ne touchait les fichiers
communs, `main` vert sur `26a5191`. Les diffs du dossier s'appliquaient tels
quels ; `regimes/unirs.yaml` n'avait pas bougé depuis.

**Fait.** `regimes/unirs.yaml` : le régime cotise du 1er janvier 1958 au
31 décembre 1961 (CEE 1967, p. 51 ; accord du 8 décembre 1961, art. 1er,
« avec effet du 1er janvier 1962 »), à 2,5 % jusqu'à trois plafonds
(règlement, art. 10), points comptés à 4 % (accord du 18 novembre 1965) ;
une ligne de 1949 à 1957 sans taux donne le prix des services passés. Les
statuts du non-cadre (droit commun, entreprise récente, maître du privé,
chemins de fer secondaires) : services passés de l'UNIRS de 1949 à 1957,
servis à une pension prise depuis 1958, l'UNIRS de 1958 à 1961, l'Arrco dès
1962 ; le Calédonien lit l'UNIRS jusqu'en 1961. Deux fiches neuves :
`services_passes_unirs` (quatre versions) et
`coefficients_anticipation_unirs` (qui ne change aucun calcul). Quatre tests
existants suivent le routage (dossier, § 4).

**Ce qui bouge.** 36 témoins sur 952 au scénario 1, tous en hausse, +5,05 %
en médiane. Né en 1930, salaire moyen, entré à 21 ans, parti à 64 ans en
1994 (`generation_1930`, euros de 2026) : UNIRS 278,45 € → 1 211,15 €,
Arrco 4 457,73 € → 4 383,12 € (1961 passe à l'UNIRS), 21 884,27 € →
22 742,36 € tous régimes, +3,9 %. Né en 1940 : +41,68 € (l'UNIRS de 1961).

**La relecture.** Sur Fable 5.2 : citations, série `unirs` et calculs
rejoués exacts ; pas de double compte avec l'Arrco ; les statuts fermés
routent comme leur relais. Laissés, non corrigés : (1) le début en 1958, que
la CEE donne, quand le COR (colonne « 1957-1965 ») et la valeur du point de
l'IPP au 1er janvier 1957 le mettent en 1957, texte ambigu, au lot du
propriétaire ; (2) l'adhésion « au plus tôt à partir du 21e anniversaire » (CEE,
p. 50), que le modèle ne lit pas : cotisations et points dès 16 ans de 1958
à 1961, CODE ; (3) le retraité d'avant 1958, sans services passés (aucun
assuré du simulateur) ; (4) le forfait de 65 points, dont la condition se lit
à l'article 31, non au 21 (ne joue dans aucun calcul) ; (5) l'Arrco tranche 2
du mineur dès 1961 (fiche CARCOM, accord de 1961, annexe A, art. 19), les
cadres à l'Arrco dès 1961, `creation: 1961` de l'Arrco ; (6) la ligne des
points gratuits de l'inventaire des avantages, `creation: 1962`.

**Vérifié.** `tests/test_unirs_non_cadres_avant_1962.py`, cinq cas rouges
puis verts ; `regenerer.py` ; la suite complète en local, 11 024 verts.
Trois chiffres que l'UNIRS déplace, remis à leur mesure : la correction de
l'indexation de la page Méthode, +5,4 à +5,0 points pour la génération 1920
(`test_web.py`) ; le taux de remplacement du salarié au SMIC né en 1940,
81,07 % contre 78,76 % publiés par la DREES, la marge passant de deux points
à deux et demi, faute de la borne des 21 ans ; la garantie de 2024, facteur
0,7199 au lieu de 0,7224, 30 573,56 au lieu de 30 487,63
(`test_controle_drees_panorama.py`).

**Reste.** Les services passés d'avant 1949 (aucun salaire de référence),
la borne d'âge, la table de 1958 à 1964 choisie à la date d'effet, les
pensions de 1958 à 1965 avant leur revalorisation de 1966, les majorations
et la réversion propres à l'UNIRS : dossier, § 5. La coupe de la CAFAT de
1958 à 1960 attend l'intégration de sa fiche (dossier, § 6).
