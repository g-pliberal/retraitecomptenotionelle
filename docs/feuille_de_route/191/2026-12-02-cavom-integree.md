# La complémentaire de la CAVOM entre au modèle : ses classes de 1979 à 2015, comptées en points

**La demande.** Le 2 décembre, deuxième des fiches préparées hors du dépôt
que le propriétaire fait intégrer une à une, après les marins : la complémentaire des
huissiers et des officiers ministériels (dossier du projet
`architecture/cavom-complementaire/`, préparé du 24 au 29 novembre). Sur
Opus 5.5 ; aucun autre chantier ne touchait les fichiers communs (les marins
venaient d'être publiés, suite verte).

**Fait.** Les quatre commits du dossier, appliqués sans conflit : la grille
des classes de chaque rédaction de l'article 2 du décret n° 79-265 et la
classe spéciale du décret de chaque exercice, de 1979 à 2015 ; les lignes de
cotisation du régime renvoyant à la fiche `cavom_assiette_2016` et ses cinq
versions de plus ; les décrets de 1979 à 1983 et les régimes de 1953 et de
1955 lus au fac-similé (note `191/2026-11-24-cavom-les-classes-de-1979-a-2015.md`).

**Et les points, dans le même envoi.** Le dossier le recommandait : les
classes seules baissaient la pension, quand la caisse sert les points de la
classe à la valeur de service, et un point de 1984 coûtait 8,72 €, quand le
modèle servait la cotisation revalorisée aux prix au rendement de 2016
(6,12 %). Comme la Cipav le 20 novembre, `scripts/fetch/cavom_points.py`
saisit le prix du point de 1979 à 2015 — la classe spéciale de l'exercice
divisée par ses points, vingt d'aujourd'hui jusqu'en 2012, dix-huit ensuite —
et la valeur de service (3,3745 € en 2026, 3,1163 € en 2023, 2,91 € en 2021,
guides de la caisse ; 2,55 à 2,80 € de 2012 à 2016, mémoire d'actuariat,
`estimee`) ; `verifier_donnees.py` les verse dans `valeurs_point.csv`. Aucune
ligne du moteur ne change : depuis 2016, faute de prix publié de 2016 à 2024,
la cotisation reste servie au rendement publié.

**Ce qui bouge.** Officier ministériel né en 1959, carrière plate de 25 à
67 ans, au double du salaire moyen : 24 120,03 € avant, 17 011,37 € avec les
classes seules, 32 140,63 € avec les points (le dossier estimait 30 000 €
environ). Au salaire moyen, 12 060,02 €, 4 229,81 € et 8 767,90 € : la
classe spéciale ou A cotise moins que les 12,5 % d'avant. Sept témoins de
simulation bougent, tous des officiers ministériels, de −8,3 % à −16,2 % de
pension totale au scénario 1 : leurs revenus sont modestes. Trois années de classe (1979,
1984 au plafond, 2014 à 47 000 €), parti en 2026 : (80 + 40 + 126) points ×
3,3745 € = 830,13 €.

**Vérifié.** Tests de la zone et suite rapide (7 410) verts. Vérification
indépendante aux seuls textes, hors du code du modèle, sur trois cas (dont un
départ de 2021, à 2,91 €), avec cinq fautes volontaires toutes détectées ;
Z3 prouve que les versions de la fiche couvrent chaque année une fois et une
seule, et que le prix du point couvre 1979 à 2015, et eux seuls
(`architecture/integration-des-fiches/cavom/` du dossier du projet). Le
contrôle Z3 des renvois tenait la première ligne d'un régime, qui cite le
texte qui le crée, pour une surprise l'année d'avant : corrigé, avec son
test. Relecture à l'aveugle sur Opus 5.5 (consigne du propriétaire du
1er décembre) : chiffres et points justes ; trois phrases de la fiche, qui
disaient encore les points non comptés, et le facteur dix de 2013, lu en fait
à l'article 3 du décret n° 2012-1522, corrigés. La ligne 1979-2015 de
`rendements_points.csv` ne sert plus, le prix du point la précédant.

**Reste.** La valeur de service avant 2012 (le modèle ramène celle de 2012
aux prix) et de 2017 à 2020, en 2022, 2024 et 2025 (la dernière connue) ; les bornes de revenu, aux
statuts du Bulletin officiel, connues pour 2014 seulement ; l'option, le
conjoint collaborateur, les exonérations ; les régimes de 1953 et de 1955,
lus mais non servis, étape à décider. La fiche suivante : la Caisse des
Français de l'étranger.
