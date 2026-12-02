# L'Agirc et l'Arrco à soixante ans, au 1er avril 1983 et non au 1er janvier

**La demande.** Le dernier lot du rangement des renvois sans effet
(`2026-12-02-etape-7-rangement-dernier-lot.md`) a trouvé que l'Agirc,
l'Agirc des entreprises nouvelles, l'Arrco et sa tranche 2 ouvraient au
1er janvier 1983 la ligne de liquidation qui sert la retraite sans
abattement dès soixante ans, quand l'accord du 4 février 1983 ne vaut
qu'au 1er avril. Corrigé sans accord préalable, selon la règle 1 du
propriétaire du 20 novembre 2026.

**Lu au texte.** Le texte de l'accord du 4 février 1983 reste introuvable :
ni KALI, ni le Journal officiel, ni une recherche publique ne le donnent.
Deux sources concordent sur le jour. L'arrêté du 21 mars 1983 qui l'agrée
(JORFTEXT000000286775, Journal officiel du 15 avril 1983), dont l'index
JORF ne garde que la notice : « APPLICATION A COMPTER DU 01-04-1983 ».
L'accord du 23 décembre 1996 (articles 2 et 3, copie du Medef) : « les
modalités en vigueur avant le 1er avril 1983 », et la structure financière
« créée […] à partir du 1er avril 1983 ». La règle des coefficients
(`coefficients_anticipation_agirc_arrco.yaml`, version
`structure_financiere`) portait déjà ce jour.

**Fait.** Les quatre lignes de liquidation se coupent au 1er avril 1983 ;
les sections de cotisation gardent le 1er janvier, où changent les taux.
Chaque note de ligne dit le jour et ses deux sources. Tests :
`test_frontieres_au_jour.py` (quatre frontières de plus, vues rouges),
`test_coupures_au_mois.py` et `test_coefficients_agirc_1947.py`, qui
lisaient l'ancienne borne.

**Ce qui bouge : rien.** Les témoins de simulation et de pages restent au
caractère près. L'abattement suivait déjà la règle des coefficients, bornée
au 1er avril : un cadre né en février 1923, entré à dix-huit ans, parti à
soixante ans, pension du 1er mars 1983, reçoit avant comme après
1 161,70 points Agirc × 0,239345 € × 0,78 = 216,88 € et 4 878,30 points
Arrco × 0,243309 € × 0,78 = 925,81 € par an ; né en mars, pension du
1er avril, sans coefficient : 281,03 € et 1 192,46 €. La correction met la
fiche d'accord avec la règle, et la ligne avec ses textes.

**Contrôles.** Tests rapides et du site verts ; contrôle Z3 sans surprise
(138 s). Relu à l'aveugle sur Opus 5.5 : Fable 5.2 avait atteint sa limite
d'usage.
