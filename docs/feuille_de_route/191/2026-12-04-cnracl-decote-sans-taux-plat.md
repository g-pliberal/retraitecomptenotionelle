# La CNRACL de 2004 à juin 2011 : la décote sans taux plat

La relecture du lot 2 de l'étape 7 (`2026-12-02-etape-7-renvois-lourds-lot-2.md`)
laissait « la ligne de la CNRACL de 2004 garde un taux plat de 1,25 %, que le
barème remplace » ; le relevé du 4 décembre l'inscrit (écart A11).

**Le texte.** Décret n° 2003-1306, article 65, III (LEGIARTI000006400937,
en vigueur du 1er janvier 2004 au 1er juillet 2011) : le taux du coefficient
de minoration est « Sans objet » jusqu'en 2005, 0,125 % en 2006, 0,25 % en
2007, 0,375 % en 2008, et n'atteint 1,25 % qu'en 2015. Le 1,25 % plat des
lignes de 2004 et de 2009 était faux.

**Le modèle.** Il ne s'en servait pas : `decoteOpposable`
(`moteur/js/droit/liquider.js`) rend le barème `fonction_publique` dès que la
période le nomme, même quand la table ne donne rien, sans repli sur le taux
plat. Les deux lignes portent désormais `decote_par_trimestre: null`. Le
paquet ne change que de ces deux champs ; aucun témoin ne bouge. Sonde du
relecteur, fonctionnaire territorial : aucune décote en 2005, 0,125 % par
trimestre en 2006, 0,25 % en 2007, 0,375 % en 2008, avant comme après.

**Relu** sur Fable 5.2, à l'aveugle du raisonnement : conforme.

**Reste, hors de la CNRACL** (règle 2) : le même 0,0125 mort sur 2004-2009
dans `fonction_publique_etat.yaml`, `fspoeie.yaml` et `canssm_personnel.yaml`.
La ligne de la CNRACL de juillet 2011 à août 2023 le garde aussi ; il n'y est
juste qu'à partir de 2015, et reste sans effet.
