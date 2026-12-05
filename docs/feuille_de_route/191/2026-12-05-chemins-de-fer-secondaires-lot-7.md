# Les chemins de fer secondaires, septième lot : les orphelins

**La demande.** Après le lot 6 (cd74f05), les orphelins et le correctif de la fiche
de réversion sur le veuf (Q164) ; aucun autre chantier sur ce régime (règle 2). Sur
Opus 5.5, relu sur Fable 5.2.

**Le texte.** Loi du 22 juillet 1922, article 18 (1922, 1928) ; ordonnance du
2 décembre 1944, article 10 (article 18, 4° et 5°), effet au 1er janvier 1943 ;
rédactions de 1960 et 1961, aux alinéas des orphelins identiques.

**Fait.** `orphelinsDe1922` (moteur/js/droit/reversion.js), appelée par
`reversionDe1922` ; un champ `orphelins` sur `ReversionRegime` (JS et Python) : ce que
les orphelins reçoivent ensemble, par an, `[jour, montant]` depuis chaque changement,
hors du montant de la veuve, écrit dans `donnees()` seulement s'il y en a. Depuis 1943,
10 % chacun jusqu'à vingt et un ans, la veuve et eux sous la pension du père ; sans
veuve habile, sa moitié et les 10 % du deuxième ; avant 1943, la demi-pension jusqu'à
dix-huit ans à défaut de veuve habile. Rien aux enfants de l'agente (« attribuée au
père »), comme au veuf. Paramètre nouveau : `orphelins.taux_sans_veuve`. Sept tests.
La fiche dit du veuf que la question est posée à la CNAV (Q164). Le témoin du droit
refait : le champ vide change l'empreinte des réversions, aucun montant.

**Ce qui bouge.** Agent à 10 000 € de pension, mort le 10 juin 1995, enfants nés en
mars 1976 et septembre 1980 : 2 000 € par an aux deux dès le 1er juillet 1995, 1 000 €
depuis mars 1997, rien depuis septembre 2001 ; la veuve garde 5 000 €. Veuve mariée
moins de trois ans au décès (1988), deux enfants : rien à elle, 6 000 € aux orphelins.

**La relecture** (Fable 5.2) : le bruit de flottant à trois orphelins (3 000,0000000000005),
corrigé sous un test ; déclarés à la fiche : l'enfant posthume, les naissances
présumées, la majoration de la veuve hors du plafond, « mineur » lu à vingt et un ans
après 1974, la version lue à la date d'effet (mort en décembre 1942 : régime de 1943).

**Reste** : le remboursement du compte avant quinze ans, la réforme, l'accident de
service, l'allocation des veuves d'avant 1960, la majoration de la veuve d'avant mars
1970, les orphelins de l'agente (question à la CNAV) ; la part des employeurs, les
coefficients de 1984 à 1992, le champ de saisie de la catégorie. Les orphelins ne
sont pas encore montrés sur le site.
