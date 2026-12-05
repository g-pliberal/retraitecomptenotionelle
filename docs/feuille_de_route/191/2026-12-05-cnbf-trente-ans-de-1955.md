# Avocats : la pension proportionnelle à trente ans de 1955 à 1969

**La demande.** Un écart ouvert du relevé du 4 décembre, sur un régime où
aucun chantier ne tourne : le seuil de la pension proportionnelle de la
CNBF, relevé en chemin par la lecture de A19
(`2026-12-04-cnbf-forfait-gradue-dans-les-droits.md`, « Reste »). Sur
Opus 5.5, relu sur Fable 5.2.

**Le texte.** Décret n° 55-413, article 30, en vigueur le 1er janvier 1955
(article 52 ; fac-similé du JO du 14 avril 1955, p. 3705) : la pension
proportionnelle à soixante-cinq ans après trente ans d'exercice, au prorata
des années sur quarante. Le décret n° 60-883 (JO du 23 août 1960) garde les
trente ans et ajoute le c), l'avocat démissionnaire avant soixante-cinq ans
après le 1er janvier 1959 : c'est de là que vient la date que R. 723-35
gardera en 1985. Le décret n° 69-1059 (JO du 28 novembre 1969) remplace
« le délai de 30 ans » par vingt ans (sommaire de l'index JORF).

**Ce que faisait le modèle.** Rien avant 1959, puis vingt ans dès 1959.

**Corrigé** (`regimes/cnbf.yaml`, fiche `cnbf_pension_de_base`) : trente
ans du 1er janvier 1955 au 28 novembre 1969, vingt ensuite. Né en novembre
1893, trente ans d'exercice, pension au 1er janvier 1959 : 1 109,47 € par
an (30/40 de 1 479,29 €) au lieu de rien. Né en juin 1904, vingt-cinq ans,
pension au 1er juillet 1969 : rien au lieu de 1 460,96 €. Né en novembre
1904, effet au 1er janvier 1970 : 1 417,99 €, inchangé. Test d'abord
(`test_avocats_regime_de_base.py`, trois tests, l'ancien test de janvier
1959 récrit : il lisait R. 723-35 de 1985). Les témoins, GitHub les
refait après l'envoi.

**Relecture (Fable 5.2).** Publiable ; elle a corrigé les pages citées et
fait déclarer deux approximations : l'avocat parti de 1959 à 1969 avec
vingt à vingt-neuf ans, que le texte sert dès 1969 à sa demande et que le
modèle, qui liquide une fois, ne sert jamais ; l'allocation de l'article 40
et les mesures de guerre de l'article 29. La version de 1969 reste
`supposee` : le décret n° 76-1060 n'est lu que par son sommaire.

**Reste.** Les décrets n° 62-905 et n° 76-1060 et le rectificatif du JO du
4 mai 1955 à lire au fac-similé ; A19 (la délibération de la caisse au-delà
de 220 trimestres) ; le forfait gradué de la fiche de paie.
