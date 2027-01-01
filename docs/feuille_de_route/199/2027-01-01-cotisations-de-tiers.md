# Les cotisations qu'un tiers paie entrent au compte

Suite de `2027-01-01-apres-2026-chaque-regime-garde-ses-taux.md`. Le propriétaire a répondu
le 1er janvier 2027 à « Compter une cotisation quand l'État ou la Sécurité sociale la
paie ? » : « Oui, quel que soit le payeur ».

## Ce qui était faux

Le compte portait déjà les points que l'Unédic et l'État achètent au chômeur à la
complémentaire (action 141), et rien de ce que la Sécurité sociale verse à la retraite de
base : ni la cotisation de la branche famille pour le parent au foyer, ni celles du fonds de
solidarité vieillesse pour le chômeur, l'appelé et le malade. La même somme comptait ou non
selon celui qui la payait. Les systèmes réels tranchent dans l'autre sens : en Suède, en
Pologne et en Lettonie, l'État cotise au compte pour les années d'enfant (registre, deux
points qui attendaient le propriétaire, `repris`).

## Ce que dit le droit

- **Le parent au foyer** : depuis juillet 1972, la branche famille verse la cotisation, les
  deux parts ensemble, sur une assiette forfaitaire (L. 381-1, R. 381-3), déjà dans
  `assiette_avpf.csv`.
- **Le chômeur, l'appelé** : le fonds de solidarité cotise depuis 1994, « au taux cumulé de
  la cotisation patronale et salariale », sur 60 puis 90 % de 169 heures de Smic par mois,
  et 90 % de 1 820 heures par an depuis 2015 (L. 135-2, R. 135-15 et R. 135-16) ; le chômeur
  non indemnisé depuis 1995.
- **Le malade, l'accidenté, la mère, l'invalide** : depuis le 1er juillet 2010 (R. 135-16-3,
  R. 135-16-4).

- **Le mineur** : l'État versait au régime « une cotisation correspondant à 22 % des
  salaires », à côté d'un complément d'équilibre (décret n° 46-2769, article 52, jusqu'au
  31 décembre 1992). La première est assise sur le salaire, le second est un impôt.

La table `legislation/cotisations_de_tiers.csv` porte chaque motif, sa date, ses heures et
les régimes de base à qui la somme va ; les 22 % des mines sont dans `taux_verses.csv`. Une
période que personne n'a cotisée, la maladie d'avant juillet 2010 ou le service national
d'avant 1994, n'ajoute toujours rien.

## Ce que fait le modèle

Le scénario 2 en reçoit la part au taux du salarié, le 4 les deux parts ; les droits acquis
des scénarios 3 et 5 gardent les trimestres et le salaire de ces années. Dans la proposition,
la branche famille continue de payer pour les parents au foyer (décision 57 du programme),
l'assurance maladie et l'assurance chômage paient pour les malades et les chômeurs
(décisions 97 et 99), au tarif du taux unique sur la même assiette forfaitaire. Les
cotisations « versées » par l'assuré, dans les indicateurs de cycle de vie, ne les comptent
pas : il ne les a pas payées. Sur la page Coût, la recette correspondante reste aux
régimes, puisque la dépense y est ; la compensation que la branche famille paie pour les
majorations d'enfants part toujours avec elles.

**Une question reste au propriétaire** : le prix de ces années dans la proposition, après 2026,
pour les chômeurs et les malades. Le modèle prend l'assiette forfaitaire d'aujourd'hui ;
l'autre lecture, 18 % de l'allocation versée, n'est pas écrite.

## Ce qui bouge

Née en 1975, salariée du privé de 21 à 64 ans, brut par mois en euros constants.

| Carrière | Scénario 2 | Scénario 4 | Proposition, sans l'épargne volontaire |
|---|---:|---:|---:|
| Trois ans au foyer, deux enfants, salaire moyen | 705 → 725 € | 1 743 → 1 793 € | 1 793 → 1 844 € |
| Dix ans au foyer, deux enfants, au Smic | 333 → 409 € | 821 → 1 011 € | 1 185 → 1 284 € |
| Deux ans de chômage indemnisé, salaire moyen | 728 → 741 € | 1 793 → 1 824 € | 1 845 → 1 876 € |
| Deux ans de maladie (2015, 2016), salaire moyen | 715 → 727 € | 1 768 → 1 798 € | 1 819 → 1 849 € |
| Aucune interruption | inchangé | inchangé | inchangé |

Le mineur au salaire moyen de 20 à 55 ans, brut par mois aujourd'hui dans le scénario 4 : né
en 1945, 1 229 → 1 566 € ; en 1955, 1 179 → 1 485 € ; en 1965, 1 073 → 1 289 €.

Le scénario 1 ne bouge pas.

## Ce que la suite complète a fait relire

Un essai de toute la suite sur une branche, avant l'envoi, a montré neuf contrôles qui
attendaient l'ancien calcul. Deux cachaient un défaut. Le tableau « fait central » du
chiffrage du PLF ne sommait plus : il lui manquait la ligne des cotisations que paient les
assurances chômage et maladie. `scenarios_meres.py` comptait deux fois les années au foyer,
au compte et dans l'aide à la naissance : l'aide ne rend plus que le remboursement des
majorations, 5 768 M€ pour 663 000 naissances, 8 700 € par enfant au lieu de 16 386 €.

Les autres sont reposés à la main ou remesurés : ce que le fonds de solidarité verse au taux
du salarié pour une année chômée (1 091,56 € en 2010, 949,16 € en 2005) ; trois ans au foyer,
de 49 à 58 € par mois dans la proposition ; la garantie vieillesse de 2024, 37,9 milliards au
lieu de 38,1 ; et ce qui manque à la proposition, un point et demi de prélèvement jusqu'en
2050 au lieu de près de trois.

## Ce qui n'est pas fait

L'allocation des travailleurs indépendants (R. 135-16-2, depuis novembre 2019) et le chômage
partiel. Les 22 % de l'État aux mines ne sont lus que depuis 1984 : la rédaction d'avant
n'est pas dans l'index, et rien n'est compté pour elle.
