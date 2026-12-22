# Le dernier chiffre observé en tête de chaque fiche

Lot 3 de l'évaluation du dossier de GPT, décisions 1 et 2 de la note
`docs/decisions/0010-les-definitions-des-regimes.md` (22 décembre 2026). La
tête d'une fiche projetait 2024 d'après le COR de juin 2024 ; elle donne
maintenant le dernier couple observé, cotisants et retraités de la même année,
avec l'année et le mot « observés ». Aucune simulation de contrôle ne bouge.

**D'où viennent les nombres.** Les cotisants, des Comptes de la Sécurité
sociale (`effectifs_ccss.csv`, édition d'octobre 2026) ; les retraités de droit
direct, de l'enquête de la DREES (`effectifs_retraites.csv`) ; ce qu'aucune des
deux ne compte, du rapport de la caisse (`effectifs_caisses_propres.csv`, dont
les colonnes `compte` et `date_compte` disent qui est compté, et quand). Les
veuves et les veufs qui n'ont que la réversion sont donnés à côté
(`effectifs_reversions.csv`, champ `dders` de la DREES). Chaque fiche nomme ses
deux sources sous « Combien de cotisants ».

**Ce qui bouge le plus.** Clercs de notaires, de 1,02 à 0,79 cotisant par
retraité : le COR leur prête 71 544 cotisants en 2024, les Comptes en
comptent 55 263, et le régime est fermé. Cultes, 0,61 : des retraités, au
lieu des bénéficiaires. Avocats, 4,5. Mines, un cotisant pour 123 retraités.

**Le COR contrôlé.** `caisses_du_site.py` le compare à l'observé, année par
année. Cinq fiches s'en écartent de plus de cinq pour cent (`ecart_du_cor`) :
libéraux, avocats, mines, clercs, complémentaire des indépendants. Chacune dit l'écart, et la cause probable ou
qu'il reste inexpliqué. La courbe des clercs s'arrête à l'observé.

**Trois choix à connaître.**

- Complémentaire des artisans et commerçants : de 1,5 à 2,5 cotisants par
  retraité. Les Comptes (octobre 2025, p. 245) gardent tous les
  micro-entrepreneurs, le COR non ; la fiche dit les deux.
- Personnel navigant : 20 400 retraités sont 80 % des 25 491 pensionnés que
  compte la Cour des comptes, part qu'elle donne. Le calcul est de nous. Les Comptes comptent 42 133
  cotisants, la Cour 36 000 : l'écart est écrit, et reste inexpliqué. De même
  pour les retraités de la CNRACL, 9 % de moins aux Comptes qu'à la DREES.
- Le nombre de cotisants de l'Agirc-Arrco (20 059 735) a été relu le
  22 décembre 2026 dans ses « Chiffres clés 2026 » (p. 21 du PDF) : c'est un
  compte de fin d'année, sans les salariés de particuliers. Les Comptes
  d'octobre 2025 l'arrondissent à 20 040 000.

**Reste** : la mise à jour annuelle est dans
`docs/definitions.md` ; en décembre, les tests avertissent d'une édition en
retard, sans bloquer.

Tests : `tests/test_chiffres_observes.py`.
