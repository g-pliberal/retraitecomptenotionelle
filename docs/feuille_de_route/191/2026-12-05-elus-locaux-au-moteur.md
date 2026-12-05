# Les élus locaux branchés au moteur : trois statuts, et aucun trimestre sans régime de base

**Reprise, au 5 décembre 2026.** Le moteur suit la fiche de l'affiliation
des élus locaux. L'élu n'a plus qu'un statut par public : maires et adjoints,
affiliés à l'Ircantec dès 1973 ; les autres élus, affiliés en 1992 ; l'élu
qui a cessé son activité, au régime général dès 1992. Une année d'Ircantec
seule ne valide plus aucun trimestre. Reste : les rédactions successives de
L. 2123-9 du code général des collectivités territoriales, à lire dans LEGI ;
la même règle pour les auteurs dramatiques et lyriques, et pour les années
d'avant la première période de quatorze autres statuts, qui appartiennent à
d'autres chantiers ; trois pratiques inconnues, au lot du propriétaire.
Détail : cette note.

**Fait.** `affiliations.yaml` : `elu_local` réduit aux mandats que la loi
n° 72-1201 affilie dès 1973 ; `elu_local_affilie_en_1992` et
`elu_local_ayant_cesse_son_activite` ajoutés, sur la proposition préparée le
25 novembre dans les fichiers du projet (`architecture/elus-locaux/`). Une
période porte `sans_regime_de_base: true` quand aucun régime de base ne
couvre l'année (avant 1973 ou 1992, et les années d'Ircantec seule) ; depuis
2013, l'année dont l'indemnité ne dépasse pas la moitié du plafond n'en a
pas non plus (`sansRegimeDeBase`, `moteur/js/carriere.js`, qui lit l'étage
des régimes). Le seuil se compare au sens strict (D. 382-34, « dépasse »),
en JavaScript et en Python. Tests : `tests/test_elus_locaux.py`, six cas,
vus rouges. Relu sur Fable 5.2 : trois constats, corrigés (l'année sous le
seuil depuis 2013, qui validait encore quatre trimestres ; la première
période avancée de 1930 à 1900 ; la note de l'élu qui a cessé son activité,
avant 1992).

**Limites.** Le modèle compte par année : 1992 compte entière pour les
élus affiliés au 30 mars. Le marqueur ne vaut que pour les élus : les
auteurs dramatiques et lyriques (l'IRCEC seule jusqu'en 1976) et les années
d'avant la première période des autres statuts valident encore quatre
trimestres, à mesurer par leurs chantiers. L'assujettissement sur demande
(depuis septembre 2023) n'est pas porté. Pratiques inconnues : la période
sur laquelle l'Urssaf compare l'indemnité au seuil (le mois ou l'année) ;
les présidents de service d'incendie et de secours ; l'élu salarié qui
remplace le maire (loi n° 2025-1249, article 28).

**Chiffre.** Adjointe d'une commune de moins de 20 000 habitants sans autre
activité de 2002 à 2012, née en 1955, partie à 62 ans : 152 trimestres et
10 579 € avant, 108 et 9 628 € après. Maire à 0,3 salaire moyen de 2015 à
2024, salarié avant, né en 1960, parti à 65 ans : 180 trimestres avant, 140
après. Sept témoins sur 988 bougent au scénario 1, tous des élus locaux, de
−4,0 % à −16,7 %.
