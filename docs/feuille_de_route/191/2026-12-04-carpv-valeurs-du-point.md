# La complémentaire des vétérinaires se compte en points depuis 2001

Le 4 décembre 2026, première pièce de la fiche CARPV préparée le 24 novembre
(dossier du projet, `architecture/carpv-complementaire/`), celle qui ne
dépend d'aucune des quatre lectures que la fiche soumet au propriétaire (D1 à
D4). Règle 1 du projet ; relu sur Fable 5.2.

**Lu.** Décret n° 50-1318, article 2 (version de 1997) : la classe ouvre ses
points, 12, 16, 20 et 24 ; depuis 2026, 12, 17, 21, 25 et 28. Le prix d'achat,
appel compris : la table de la caisse de 2001 à 2015 (« 30 AMO depuis 1997 X
taux d'appel »), le décret annuel de 2016 à 2025 (460 € en 2018, décret
n° 2018-1033, article 1er), 10 234 € pour 17 points en 2026 (livret). La
valeur de service, de la caisse de 1997 à 2015 et de 2023 à 2026 ; 2018 et
2021 de pages de tiers, au niveau `estimee`.

**Le moteur** servait les cotisations portées aux prix au rendement de
l'année du départ. **Corrigé sans une ligne du moteur**, par le chemin de la
CARMF : `scripts/fetch/carpv_points.py` verse 77 valeurs dans
`valeurs_point.csv`, certifiées par `verifier_donnees.py`.

**Ce qui bouge.** Né le 10 janvier 1961, vétérinaire de 1997 à 2026 au salaire
moyen, parti à 65 ans : 16 868,87 € par an au lieu de 14 615,18 € (+15,4 %),
pour 18 514,60 € au texte. Les dix carrières de la fiche passent d'un écart
au texte de -17,9 % à -36,4 % à un écart de -5,8 % à -28,6 % ; aucune ne
baisse. Né en 1961, en classe B de 2019 à 2026 : 4 484,50 € au lieu de
4 239,46 €.

**Reste, dans cet ordre** (étape suivante : « CARPV, la grille et le fichier
de régime »). La grille de 2001 à 2015 au texte (`classes_cotisation_epoques`,
4 160 € en classe B en 2001 au lieu de 3 741,85 €) et la ligne de 2018 de
`classes_cotisation.csv` (7 360 € et non 7 376 €) ; puis le fichier de régime
proposé (bonification de 10 % pour trois enfants depuis 1999, départ sans
minoration de l'inapte et de certaines catégories, règle d'âge lue depuis
2006), qui attend les décisions D1 à D4. Le prorata au trimestre civil de la
première et de la dernière année (statuts de 2021, article 44), que le modèle
fait au mois : 112,25 points au texte contre 113,42 pour le cas de 2019. Le
prix d'achat de 1997 à 2000 n'est pas publié.
