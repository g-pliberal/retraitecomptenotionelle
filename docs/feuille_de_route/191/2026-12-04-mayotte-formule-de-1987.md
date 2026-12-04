# Mayotte : la pension du décret de 1987, liquidée à nouveau au 1er janvier 2003

**La demande.** Suite de l'intégration de Mayotte (étape 5 du dossier
`architecture/salaries-de-mayotte/` des fichiers du projet), sans décision du
propriétaire : règle 1. Sur Opus 5.5, relu sur Fable 5.2 ; aucun autre
chantier sur Mayotte.

**Les textes.** Décret n° 87-175, articles 8, 9, 11 et 27 : 1,5 % du salaire
moyen des cinq meilleures années par année civile liquidable, 120 trimestres
au plus, sans minoration. Ordonnance n° 2002-411, article 21, I, et décret
n° 2003-589, article 16 (rédaction de 2003) : les pensions servies au
1er janvier 2003 sont liquidées à nouveau aux règles des pensions de 2003 si
c'est plus favorable. Article 7, II : cinq années de 2003 à 2005.

**Fait.** Deux champs de période : `nombre_de_meilleures_annees`, qui prime
les 10 ou 25 de `salaire_reference`, et `liquidee_a_nouveau_le`. La période
de 1987 de `cssm_mayotte` : 45 % × trimestres ÷ 120, cinq années, sans
décote. `liquideeANouveau` (liquider.js) calcule à la liquidation le montant
aux règles du jour, au taux plein seul, sur les salaires de la première
liquidation revalorisés jusqu'en 2003 ; `liquideeANouveauALEcheance`
(revalorisation.js) l'ajoute à la pension servie depuis ce jour
(`a_nouveau`), aussi au mensuel de décembre 2019, à `menerAuMois` et à la
majoration de 2023. Fiche de règle : textes, approximations, historique.

**Ce qui bouge.** 6 000 € par an de 1987 à 1999, parti en février 2000 :
1 390,90 € au départ, non 735,80 € ; 3 068,33 € servis en 2003 (50 % × 52/64),
non 1 474,56 €. Témoins : les salariés de Mayotte de 1925 et 1935 (pension
de 1935 servie aujourd'hui : 14 153,67 €, non 7 281,17 €).

**La relecture.** Fable a trouvé, et la session a corrigé : les lignes de
l'année du départ lues par la liquidation à nouveau ; le mensuel de décembre
2019 sans l'ajout ; les chiffres de l'historique ; les approximations non
dites (le minimum de l'ordonnance, les coefficients, la majoration pour
enfants) ; quatre tests manquants.

**Vérifié.** `tests/test_mayotte.py`, quarante-deux cas ; la suite rapide.

**Reste.** Le minimum de Mayotte (étape 1 du dossier), qui s'appliquerait à
toute pension liquidée à nouveau ; le nombre d'années de 2006 à 2027
(étape 2, le champ neuf le porte) ; le plafond d'avant 2005 et les
coefficients (étape 3) ; les conditions d'ouverture de 1987 ; la majoration
pour enfants, sans texte. La minoration et le Smig d'avant 2002 attendent le
propriétaire.
