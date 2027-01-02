# Étape 9, suite : le bilan sur la vie entière, relu et corrigé

**La demande.** Le propriétaire a ajouté, le 1er janvier 2027, un bilan de la vie
entière par génération : le module (`bilanDeVie`, `bilanDeVieParGeneration`), le
tableau de `scripts/cycle_de_vie.py --bilan-vie` et la section « Tout ce qu'on
gagne sur une vie » de la page Simuler. Il en a demandé l'avis le 2, puis la
correction de tout ce que l'avis relevait. La section n'a jamais été en ligne
avant cette correction : la suite était rouge.

**Ce qui était faux.**

- Les autres générations, et la ligne « vous », étaient calculées aux hypothèses
  de projection du COR, que le simulateur individuel ne suit pas (décision du
  5 octobre 2026), quand la phrase suivait celles du site.
- La ligne « vous » partait au taux plein et non à l'âge saisi : elle
  contredisait la phrase et le reste de la page.
- Les périodes sans emploi d'un parcours disparaissaient chez les autres
  générations. Des faits datés (naissances, retraite progressive, emploi après
  le départ, séjour à l'étranger) étaient perdus sans être dits.
- Qui était né un 29 février n'avait que deux lignes sur sept.
- La colonne « Retour » mettait les salaires nets en haut et en bas de la
  fraction : tout y valait à peu près 100 %. « Pour 1 € cotisé » la remplace, le
  taux de récupération de TRAJECTOiRE.
- Le tableau interne ne reprenait ni l'âge de départ des cas types — le militaire
  né en 1975 partait à 38,4 ans au lieu de 48,5 — ni leurs années d'interruption.

**Ce qui est prouvé** (`tests/test_cycle_de_vie_references.py`). Les cotisations
du non-cadre suivent la figure 3.1 du rapport du COR à 1 % près, la durée de
retraite sa figure 3.6 à 0,03 année près, et le salaire net la fiche de paie posée
depuis la loi. Le total d'une vie n'a pas de référence publiée : aucune n'a été
trouvée.

**Ce qui bouge.** Aucune pension, aucun scénario : la section seule. Le non-cadre
né en 1982, payé au salaire moyen de 22 à 64 ans, touche 1 994 836 € sur sa vie
dans la phrase et dans sa ligne, qui disait 2 047 000 € à 64 ans et 11 mois. De la
génération 1948 à la génération 2005, ses cotisations montent de 31 % et sa
retraite nette de 4 %, au niveau de vie de 2026.

**Ce qui reste.** La section coûte 0,4 seconde à l'affichage de Simuler, dont les
deux tiers cherchent l'âge du taux plein de chaque génération. Ses conventions
sont déclarées dans `docs/limites/5-ante-ter-net-et-brut.md`, réserve 5.
