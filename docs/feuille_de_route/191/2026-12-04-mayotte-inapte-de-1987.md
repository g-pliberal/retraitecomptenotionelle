# Mayotte : l'inapte du décret de 1987 part à cinquante-cinq ans

**La demande.** Suite de Mayotte, règle 1 du projet, écart A26 de la liste du
4 décembre : les conditions d'ouverture de 1987 laissées de côté. Sur
Opus 5.5, relu sur Fable 5.2 ; aucun autre chantier sur Mayotte.

**Le texte.** Décret n° 87-175, article 6 (LEGIARTI000006770154) : « Les
conditions d'âge fixées à l'article 2 ne sont pas applicables aux salariés
reconnus inaptes au travail » (article 7, LEGIARTI000006770156, 50 %
d'incapacité) ; pension d'ancienneté à cinquante-cinq ans avec 150
trimestres, proportionnelle à soixante avec 40, que l'article 27
(LEGIARTI000006770180) abaisse de cinq ans et ramène à 120 et 20 trimestres.

**Fait.** La période 1992-2002 de `cssm_mayotte` porte
`age_ouverture_de_l_inapte: 55`, que `ouvrir.js` lisait déjà (CAVOM) ; les
20 trimestres restent exigés. La période 1987-1991 ne le porte pas : son
système provisoire (article 26), dont l'arrêté n'est pas lu, n'a au modèle ni
durée minimale ni âge de l'inapte.

**Ce qui bouge.** Née en 1940, inapte, 32 trimestres à 6 000 € par an,
partie à cinquante-cinq ans en 1995 : pension ouverte, 8 × 1,5 % du salaire
moyen des cinq meilleures années, non un départ refusé jusqu'à soixante ans.
Aucun témoin ne déclare d'inapte à Mayotte.

**La relecture** (Fable 5.2) a trouvé : la pension de l'inapte partie avant
soixante ans n'est pas liquidée à nouveau en 2003 (892,76 € servis en 2003
dans l'exemple, 1 853,14 € à la valide partie à soixante ans), l'âge du taux
plein de l'inapte (décret n° 2003-589, article 5) se lisant à la date d'effet
de 1987 ou en 2003 : c'est la question du lot sur la date du recalcul de 2003,
écrite dans la fiche, non tranchée ici. Corrigés : la raison donnée pour
1987-1991 (l'article 5 donne à la mère jusqu'à trois ans), un test qui ne
pouvait être vu rouge, l'aide de test qui perdait les enfants, la prose.

**Vérifié.** `tests/test_mayotte.py` (152), suite rapide.

**Reste, pour le lot.** Le remboursement de la part salariale sous
20 trimestres (article 2), une prestation hors de la pension, mécanisme neuf ;
l'inapte de 1987 à 1991 ; la liquidation à nouveau de l'inapte. A25 : le
modèle n'écrit aucune fiche de paie au salarié de Mayotte (famille
`outre_mer`, hors de `FAMILLES_COUVERTES`) ; seul un test force le profil
`salarie_prive`, qui lui prêterait aussi la CEG, le chômage et la maladie de
métropole. Lui donner une fiche est un profil neuf, un chantier.
