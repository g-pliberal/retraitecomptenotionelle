# Les clercs de notaires après soixante-cinq ans : la majoration de 5 % par année, de 1970 à aujourd'hui

**La demande.** Le « Trouvé, laissé » de la note du 2 décembre
(`2026-12-02-clercs-de-notaires-en-2008.md`) : la CRPCEN majore de 5 % par
année cotisée après soixante-cinq ans, au plus 25 %, la pension de qui a
atteint le pourcentage maximum ; le modèle ne la servait pas. La note la
bornait au 30 juin 2008. Le 3 décembre, sur Opus 5.5, relu sur Fable 5.2 ;
règle 1 du propriétaire, le texte étant clair. Aucun autre chantier de la nuit
(RETREP, ICNA, ASV, Compagnie générale des eaux, CARCOM) ne touche la CRPCEN.

**Lu au texte.** Décret n° 70-654, article 2 (fac-similé du JO du 22 juillet
1970, en vigueur le 1er août) : 5 % par « année entière d'assurance
postérieure » à soixante-cinq ans, au plus 25 %, pour qui a le maximum de
70 % en soixantièmes ; décret n° 77-44 : le même alinéa sous 75 % en
cinquantièmes (1er février 1977) ; décret n° 90-1215, article 85, ses huit
rédactions de LEGI : depuis le 30 décembre 1990, le prorata des trimestres
révolus ; la rédaction de 2008 garde l'alinéa, et la surcote de l'article 85-1
s'applique à la pension qu'il calcule ; depuis le 19 septembre 2011
(LEGIARTI000024573564), soixante-sept ans, abaissés de 65 ans (nés avant
1957) à 66 ans et 8 mois (1961) ; la rédaction de 2025 la garde. Elle ne
s'arrête donc pas au 30 juin 2008.

**Fait.** La fiche `majoration_apres_age_crpcen`, cinq versions sur la date
d'effet (avant 1970, aucune ; 1970-1977, maximum en 168 trimestres ;
1977-1990, années entières ; 1990-2011, au trimestre ; depuis 2011, l'âge par
génération). Les seize lignes de la CRPCEN y renvoient
(`majoration_apres_age`, champ nouveau du chargeur et du paquet) ; le moteur
(`coefficientMajorationApresAge`, `liquider.js`) multiplie le taux, avant la
surcote, des seuls trimestres cotisés à la caisse depuis l'âge.
`tests/test_majoration_apres_age_crpcen.py`, douze cas posés à la main.

**La relecture sur Fable 5.2** a trouvé deux défauts, corrigés test d'abord :
les cotisations d'autres régimes après soixante-cinq ans étaient comptées (un
clerc devenu salarié à 58 ans gagnait 10 %) ; le maximum de 70 % de 1970 à
1977 n'était pas lu.

**Ce qui bouge.** Un clerc né en 1930, entré à vingt ans, parti à
soixante-sept ans en février 1997 : 75 % majorés de 10 %, 82,5 % ; sur un
salaire de référence de 30 000 €, 24 750 € par an au lieu de 22 500 €. Né en
1945 et parti en août 2011 : 14 % de surcote et 7,5 % de majoration. Aucun
témoin ne bouge : aucun clerc des cas témoins ne cotise après l'âge.

**Reste.** La reprise d'activité après la pension ; un exemple chiffré de la
caisse, qui dirait l'ordre avec la surcote et le maximum atteint après l'âge ;
la « bonification » du règlement intérieur de 1951 à 1970, non publiée.
