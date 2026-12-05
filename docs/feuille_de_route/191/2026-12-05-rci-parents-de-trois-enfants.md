# RCI : le parent de trois enfants servi sans abattement à soixante-cinq ans

**La demande.** L'écart voisin de A4 (liste des écarts ouverts du 4 décembre) :
de 2013 au 26 juin 2024, le règlement du RCI (arrêté du 9 février 2012,
article 12, LEGIARTI000054891893) sert la retraite « sans aucun abattement :
a) A partir de l'âge fixé à l'article L. 161-17-2 [...] et à partir de la
première liquidation à taux plein de la retraite de base ». Le parent de trois
enfants né de juillet 1951 à 1955 a sa base au taux plein dès soixante-cinq ans
(IV de l'article 20 de la loi n° 2010-1330) ; le modèle abattait encore ses
points. Règle 1 ; le reste de A4 (aidant, parent d'enfant handicapé) attend.

**Fait.**

- Test d'abord : `test_le_rci_sert_ces_parents_sans_abattement`
  (`tests/test_taux_plein_a_soixante_cinq_ans.py`), vu rouge (0,95 servi).
- `categorieSansCoefficient` (`moteur/js/droit/liquider.js`) lit la fiche
  `taux_plein_a_soixante_cinq_ans` dans `categories_sans_coefficient` ; les
  périodes qui renvoient à `abattement_rci` (RCI depuis 2013, RCO des
  artisans 2008-2012, NRIC 2005-2012) la nomment.
- Fiches `taux_plein_a_soixante_cinq_ans` (l'approximation du RCI ne garde que
  ce que le texte ne tranche pas : l'âge d'où se compte l'abattement avant
  soixante-cinq ans) et `abattement_rci`, schéma des régimes.

**Ce qui bouge.** Artisane née le 15 mars 1953, trois enfants, partie à 65 ans
le 1er avril 2018 : RCI (704,98 points × 1,187 €) et RCO des artisans
(5 320,93 points × 0,329749 €) sans coefficient au lieu de 0,95, soit
2 591,38 € au lieu de 2 461,81 € par an (+129,57 €). Commerçante de même :
+105,03 € (RCI et NRIC). Née en mars 1955, partie en 2020 : 1 au lieu de 0,92.
Le parent de deux enfants garde 0,95 ; parti à 64 ans, 0,91.
