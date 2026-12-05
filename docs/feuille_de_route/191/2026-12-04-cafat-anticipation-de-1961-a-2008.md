# La CAFAT de Nouvelle-Calédonie : l'anticipation de 1961 à 2008, dès 55 ans

**La demande.** Le 4 décembre, le propriétaire demande d'intégrer d'abord les régimes
préparés dans les fichiers du projet. La note du matin
(`2026-12-04-cafat-anticipation-depuis-2009.md`) laissait les versions de 1961
à 2008 à une seconde lecture. Sur Opus 5.5, relu sur Fable 5.2 ; règle 1 du
propriétaire, le texte étant clair. La naissance du régime en 1958 et les
services d'avant 1961 (`affiliations.yaml`) croisent le chantier de la
complémentaire des salariés de 1961 à 1972 : laissés.

**Relu au texte.** Les fac-similés du JONC de la préparation
(`architecture/cafat-nouvelle-caledonie/sources/jonc/`) : délibération n° 300
du 17 juin 1961, article 3 (« à partir de 55 ans », « 5 p.cent par année ») et
article 48 ; n° 51 de 1963 (« 4 taux trimestriels de 1,25 % », la fraction
comptant pour un trimestre) ; n° 262 de 1976 (sans abattement avec 25 ans) ;
n° 74 de 1985 (1,50 % des points, 30 ans) ; n° 264/CP de 1998 (31 ans au
1er juillet 1998) ; n° 128 et son erratum (suspension). Aucun autre texte du
dossier, de 1961 à 1996, ne touche l'article 3. La préparation tient.

**Fait.** Fiche `cafat_pension_de_base` : six versions lues de 1961 à 2008,
la version supposée réduite aux liquidations d'avant le 1er septembre 1961 ;
la durée sans abattement peut être datée dans une version
(`ouvrir.anticipationDeLaFiche`). Fiche de régime : périodes coupées au
1er septembre 1961 et au 1er juin 1985 (1,25 % puis 1,5 %). Tests : onze cas
de `tests/test_cafat_anticipation.py`, posés à la main.

**Le filet.** Le paquet refait, `test_regle_de_chacun.py` voyait l'âge
d'une génération changer avec l'année de départ de 2009 à 2014 et après 2026 :
le fil de la note du matin l'a déclaré au texte (948d992), sur les plages que
celui-ci lui avait relevées ; les versions d'avant 2009 n'en ajoutent aucune.
`test_coupures_au_mois.py` compte la CAFAT parmi les régimes coupés en cours
d'année (1er septembre 1961, 1er juin 1985). Témoins refaits.

**La relecture sur Fable 5.2** a confirmé chaque paramètre et chaque valeur
attendue ; trois lectures sont déclarées à la fiche : la borne du 1er juin
1985 (l'article 25 de la n° 74 vise la date de la demande), celle du
1er septembre 1998 (l'erratum du 22 septembre seul nomme l'article 2), la durée
comptée en trimestres entiers (30 ans exacts peuvent en compter 119).

**Ce qui bouge.** Né en juin 1935, 28 ans d'activité, parti à 57 ans et
2 mois en août 1992 : le départ était refusé (pension à 60 ans) ; il est servi
dès le départ, abattu de 18 % (douze trimestres). Avec 30 ans et 6 mois : sans
abattement. Aucune pension des 973 témoins ne bouge au scénario 1.

**Reste.** (1) La majoration du report au-delà de 60 ans jusqu'en mai 1985
(1 % du salaire moyen utile par trimestre, 20 % de la pension acquise à 60 ans
au plus) : une étape, qui demande la pension à 60 ans et le salaire moyen
utile. (2) Les services d'avant 1961 et la naissance du régime, après le
chantier de la complémentaire. (3) Le rendement, après les décisions 1 et 2.
Au lot du propriétaire : la fraction d'année de 1961 à 1963 (comptée au trimestre).
