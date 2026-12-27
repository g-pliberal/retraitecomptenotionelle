# La pension majorée pour enfants plafonnée à la SNCF, à la RATP et aux IEG (action 193, 27 décembre 2026)

Suite de `2026-12-27-le-plafond-de-la-pension-majoree.md`, qui laissait ces trois régimes en reste.

**La règle.** Qui a élevé trois enfants reçoit 10 % de pension en plus, et 5 % par enfant au-delà. Mais la pension ainsi
majorée ne peut dépasser le salaire qui l'a calculée. Trois règlements l'écrivent, et le modèle ne l'appliquait pas :

- **la SNCF** depuis juillet 2008 (décret n° 2008-639, article 16) ;
- **la RATP** depuis juillet 2008 (décret n° 2008-637, article 25) ;
- **les industries électriques et gazières** depuis juin 1946 (statut national, annexe 3, article 5, puis article 21
  depuis juillet 2008).

Les caisses le confirment. Celle des électriciens et gaziers en donne deux exemples (circulaires n° 2024/02 et
n° 2024/04) : 75 % du salaire et sept enfants, dont un handicapé, qui compte double ; 75 %, une surcote d'un quart et
trois enfants. Tous deux finissent à 100 %. Celle de la SNCF écrit : « La pension augmentée de la majoration pour enfants
ne peut pas dépasser la rémunération de base. » Celle de la RATP, dont le site refuse la lecture directe, le dit aussi,
d'après les extraits d'un moteur de recherche.

**La surcote seule, aux IEG.** Leur caisse va plus loin que le statut : la surcote « ne peut pas avoir pour effet de
porter le coefficient total de la pension au-delà de 100 % du salaire de l'agent », avec ou sans enfants. Le modèle
l'applique depuis 2017, quand la limite de vingt trimestres est tombée ; celle des parents compte avec l'autre. Aucun
texte lu ne le dit de la SNCF, de la RATP, des clercs de notaire, de l'Opéra ni de la Comédie-Française.

Montants bruts par an, à la date du départ, pour des agents entrés à vingt ans et payés au salaire moyen :

| Qui | Avant | Après |
|---|---|---|
| Agent de la SNCF ou de la RATP né en janvier 1955, trois enfants, parti à soixante-cinq ans | 42 205 € | 40 926 € |
| Électricien ou gazier, même carrière | 44 794 € | 43 437 € |
| Électricien ou gazier né en janvier 1958, sans enfant, parti à soixante-neuf ans | 54 926 € | 51 848 € |
| Agent de la SNCF ou de la RATP né en janvier 1950, huit enfants, parti à soixante ans | 34 802 € | 34 372 € |
| Électricien ou gazier né en janvier 1935, huit enfants, parti à cinquante-cinq ans | 21 260 € | 20 997 € |

- **Qui est touché.** Avec trois enfants, ceux que la surcote porte à plus de 90,9 % de leur salaire : il y faut dix-sept
  trimestres après une carrière complète. Sans surcote, les parents de huit enfants et plus. Sans enfant, aux IEG, ceux
  qui ont vingt-sept trimestres de surcote.
- **Après une retraite progressive**, la pension complète ne peut être plus basse que la pension provisoire. La Cnav
  compare les deux avec leur majoration pour enfants (circulaire n° 2018/31) ; le modèle le fait désormais dans ces
  régimes aussi, chacune sous le salaire qui l'a calculée. Il bornait la provisoire au dernier salaire, souvent plus
  faible : la majoration d'un musicien de l'Opéra disparaissait ainsi.
- **Une pension servie avant la demande de retraite progressive** n'a pas eu de pension provisoire, et le modèle la
  relevait à une provisoire qui n'avait jamais existé. Un agent de la RATP né en janvier 1957, pensionné par elle en juin
  2022, devenu artisan et en retraite progressive en 2027, y recevait 62 994 € par an au lieu de 45 968 €. Corrigé.
- **Ce qui ne change pas.** La caisse des IEG et celle de la SNCF réduisent la pension et la majoration dans la même
  proportion ; le modèle ne réduit que la majoration, et le total est le même. Une exception, à la SNCF : à partir de
  vingt-sept trimestres de surcote, la page de la caisse ramènerait au salaire la pension d'un père de trois enfants,
  quand le décret ne borne que la majoration. Le modèle suit le décret.
- **Avant juillet 2008**, les règlements de la SNCF et de la RATP ne sont pas dans les index du dépôt, et le modèle ne
  leur prête aucun plafond.

**Contrôle.** Cinq mille carrières tirées au sort, dont 712 avec une retraite progressive, calculées avant et après : les
4 177 pensions de ces trois régimes, des théâtres et de la Banque de France sont refaites à la main à partir de l'ancien
résultat, et la majoration pour enfants des 72 pensions portées à leur provisoire, à partir d'une provisoire liquidée à
part. Rien n'y reste inexpliqué.

Fiches `majoration_enfants_plafond_regimes_speciaux`, étendue, `surcote_regimes_speciaux` et `retraite_progressive`,
corrigées. Tests : `tests/test_plafond_pension_majoree_regimes_speciaux.py`, `tests/test_surcote_regimes_speciaux.py` et
`tests/test_retraite_progressive.py`.

**Reste** :

- le jour où cette majoration commence, quand le modèle la sert dès le départ. À la SNCF, et à la RATP depuis le 26 juin
  2014, c'est aux seize ans de l'enfant ; aux IEG depuis juillet 2008, et à la RATP avant 2014, après neuf ans
  d'éducation ;
- la fraction de la retraite progressive, que le modèle calcule encore sur la pension déjà servie avec les autres
  (28 122 € par an au lieu de 2 323 € à l'agent de la RATP devenu artisan), et la règle à lire : une pension déjà servie
  laisse-t-elle demander la retraite progressive ailleurs ?
