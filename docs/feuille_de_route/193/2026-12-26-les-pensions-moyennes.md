# La pension moyenne de chaque régime, toutes les années publiées (action 193, 26 décembre 2026)

Le propriétaire, sur un troisième classeur de ChatGPT : « on s'accroche un peu trop aux données
d'une année précise alors qu'il faudrait les chiffres pour toutes les années ». Le classeur
n'apportait qu'une nouveauté, une pension moyenne par régime, à une seule année chacune. La DREES
les publie toutes dans un fichier que le dépôt lisait déjà pour compter les retraités.

**Ce qui entre.** `data/reference/regimes/pensions_moyennes.csv`, 330 montants pour 25 caisses et
pour tous les régimes réunis : la colonne `m1` de l'enquête annuelle auprès des caisses, version
du 26 mai 2026. Sept caisses y ont leurs vingt et une années, de 2004 à 2024 ; les autres, de deux à
seize. Et `data/reference/macro/ipc_decembre.csv`, les prix de chaque mois de décembre, sans
lesquels deux années ne se comparent pas.

**Ce que le montant compte**, lu dans la notice de l'enquête, p. 8 à 10 : la pension brute du
31 décembre, minimum de pension compris, sans la réversion, ni la majoration pour trois enfants, ni
le minimum vieillesse. Mayotte n'a que le total, réversion comprise. Le régime de base des
libéraux et ses complémentaires n'ont aucun montant dans le fichier diffusé.

**Comment c'est vérifié.** Le panorama de la DREES de 2026, un autre classeur, donne pour vingt
lignes la pension de 2024 et son évolution depuis 2014, 2020 et 2023, prix déduits
(`tests/test_pensions_moyennes.py`). Les vingt montants sont les mêmes à l'arrondi, et les
évolutions aussi, à un dixième de point ; la RAFP à deux, sa pension de 37 € n'étant publiée qu'au
dixième.

**Ce que montrent les fiches.** Une question de plus, « Quelle pension elle verse, d'année en
année », sur les 107 : 22 y répondent, avec la courbe et le tableau de toutes leurs années, en
euros de chacune et en euros de 2024 ; les autres disent que la DREES ne publie pas la leur.

| Régime | Première année publiée | La même, en euros de 2024 | Fin 2024 |
|---|---|---|---|
| SNCF | 1 510 € (2004) | 2 082 € | 2 410 € |
| RATP | 1 746 € (2004) | 2 407 € | 2 824 € |
| Électriciens et gaziers | 2 035 € (2004) | 2 806 € | 3 154 € |
| Fonctionnaires civils de l'État | 1 900 € (2010) | 2 388 € | 2 342 € |
| Militaires | 1 542 € (2010) | 1 938 € | 1 907 € |
| Territoriaux et hospitaliers | 1 232 € (2011) | 1 511 € | 1 470 € |
| Clercs de notaires | 926 € (2009) | 1 184 € | 1 036 € |

**Deux séries que rien ne relie** à la Cnav : la DREES n'y compte les artisans et les commerçants
que depuis 2019. La série d'un seul trait monterait de 8,5 % de 2014 à 2024, prix déduits ; la
DREES, sur un même champ, trouve 2,8 %.

**Deux hausses que la fiche explique.** La complémentaire des exploitants agricoles gagne la moitié
de sa pension en 2021 : la garantie passe de 75 à 85 % du Smic net agricole le 1er novembre. Le
Gouvernement annonçait 100 € par mois pour 208 000 personnes, soit 33 € des 41 € de hausse, une fois
répartis sur 625 000 retraités. La MSA salariés monte depuis juillet 2017, quand les régimes alignés
n'ont plus versé qu'une pension à eux tous (notice de l'enquête, p. 34).

**Ce que le classeur de ChatGPT vaut là-dessus.** Ses 24 montants tirés de la DREES sont exacts.
Les autres comptent souvent autre chose, 831 € à la Cnav ou 3 308 € aux électriciens avec les
majorations, ou sont des calculs à lui : aucun n'entre dans une série.

**Ce qui reste.** Les régimes que la DREES ne publie pas : leur pension moyenne est, au mieux, au
rapport annuel de leur caisse, une année par rapport. Les lignes « coordination » de la SNCF et de la
RATP sont dans le tableau, sans fiche pour les montrer. L'INSEE a arrêté à décembre 2025 l'indice que
lit `ipc_decembre.csv` : la pension de fin 2026, que la DREES publiera en 2028, demandera le suivant.
La seconde moitié de la demande, le coût, est l'action 197.
