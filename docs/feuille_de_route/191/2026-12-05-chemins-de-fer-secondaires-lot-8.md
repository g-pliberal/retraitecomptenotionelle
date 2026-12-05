# Les chemins de fer secondaires, huitième lot : coefficients de 1984 à 1992 et part des employeurs

**La demande.** Le dernier lot de `SUITE-APRES-LE-LOT-1.md` : la part des employeurs
et les coefficients de majoration des salaires de 1984 à 1992 ; aucun autre chantier
sur ce régime (règle 2). Sur Opus 5.5, relu sur Fable 5.2.

**Le texte.** Arrêté du 22 décembre 1983, article 1er (deux fractions par an) ;
articles 2 des arrêtés du 30 décembre 1983, du 5 avril 1985, du 20 février 1986 (et du
3 octobre 1986, II), du 26 février 1987, du 1er février 1988, du 29 décembre 1988, du
26 décembre 1989, du 22 janvier 1991, du 1er juillet 1991 et du 23 mars 1992 : chacun
revalorise « les coefficients résultant de » l'arrêté précédent d'un pourcentage, et
fixe celui de l'année qui précède l'entrée en jouissance. Pour la part des employeurs,
la fiche `cotisation_chemins_fer_secondaires`, déjà lue.

**Fait.** Dix-huit tableaux semestriels dans
`legislation/coefficients_salaires_chemins_fer_secondaires.csv`, nés du tableau de
l'arrêté du 13 septembre 1983, à six décimales ; une `table` sur chaque version de
janvier 1984 à juillet 1992 de `pension_chemins_fer_secondaires`, sans
`salaires_comme_le_regime_general` ; `depuis_juillet_1992` coupée au 1er octobre 1992
(`ecretement_de_juillet_1992`, `depuis_octobre_1992`, qui garde les coefficients du
régime général sous la CNAV). La part des employeurs : deux certifications de
`verifier_donnees.py` tirées de la fiche, 1923-1954 au niveau `haute` (l'État « au
moins » 1 %), 1955-1992 `certifiee` ; depuis le 1er octobre 1992, l'État verse
l'équilibre de la caisse (D. 715-4), et le dernier taux se prolonge au niveau `estimee` ; `contribution_employeur_public.csv` appliqué,
`docs/limites/4-regimes-incomplets.md` récrit. Trois tests.

**Ce qui bouge.** Sédentaire né en janvier 1930, agent de 1950 à 1989, payé 15 000,
16 000 et 17 000 € ses trois dernières années : 10 714,66 € par an dès février 1990,
au lieu de 10 712,87 € ; entrée en jouissance en août 1986 (coefficients de janvier,
l'arrêté du 16 juin 1986 ayant supprimé la fraction de juillet) : 7 512,16 € au lieu
de 7 466,55 € (+0,6 %). Aux scénarios 4 et 5, la part patronale de ce régime est
celle des textes, 21 % à 24,6 % du salaire depuis 1956, et non plus l'effort estimé
d'un salarié du privé. Les témoins des agents nés en 1925 et 1935 bougent ; GitHub
les refait.

**La relecture** (Fable 5.2) : coefficients et bornes justes ; corrigés, les notes du
CSV à virgule non protégée et la série des employeurs certifiée au-delà de 1992.
Déclarés : l'arrondi de la caisse (fiche, `a_relire`) ; 1955 compté à 29 % au
1er janvier, quand la loi n° 55-359 le ramène à 21 % dès le 5 avril.

**Reste** : le remboursement du compte avant quinze ans, la réforme, l'accident de
service, l'allocation des veuves d'avant 1960, la majoration de la veuve d'avant mars
1970 ; le champ de saisie de la catégorie et l'affichage des orphelins, au chantier
des pages.
