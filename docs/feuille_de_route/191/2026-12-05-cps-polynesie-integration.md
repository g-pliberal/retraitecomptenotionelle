# Les salariés de Polynésie française : les deux tranches de la CPS au texte, et le plafond du territoire

Le 5 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Le dossier préparé
hors du dépôt les 24 et 25 novembre (fiches au format de la note 0009),
intégré avec l'étape du moteur qu'il demandait.

**Le texte** (fiches `cps_polynesie_pension_des_salaries`, douze versions,
`cps_polynesie_pension_de_tranche_b`, six, et
`cps_polynesie_cotisation_vieillesse`, six ; table
`cps_polynesie_cotisations.csv`, les 54 changements de taux et de plafond de
1968 à 2026, chacun à son arrêté). Délibérations n° 67-110, 87-11 AT et
95-180 AT, lois du pays n° 2012-22 et 2019-6, arrêté n° 993 CM, lus sur
LexPol, hors de l'index de la DILA.

**Ce qui est fait.** Les deux fichiers de régime refaits depuis les fiches :
pensions en points de 1968 à 1986 (1,7 % par année), annuités depuis 1987,
départs anticipés et abattements de chaque époque, abattement sur la durée
seule depuis le 1er juillet 2019 ; taux et plafond du territoire année par
année ; tranche B depuis le 1er janvier 1996 (et non 1995). Puis le moteur :
le salaire de référence de la tranche A s'arrête au plafond du territoire
(`plafond_polynesie` du paquet, `plafondDeCotisations`), et non plus au
plafond national, sans quoi la bande entre les deux plafonds comptait deux
fois, en tranche A et en tranche B. La relecture a relevé que ce plafond,
prolongé après 2026 comme le plafond national, dépassait le plancher gelé de
la tranche B : il reste gelé de même. 32 cas posés à la main
(`tests/test_cps_polynesie.py`), 26 vus rouges avant.

**Ce qui bouge.** À 4 000 euros par mois en 2026 : 6 365 euros de
cotisation de tranche A au lieu de 11 294, et la tranche B cotise 3 651
euros sur 20 949 au lieu de rien. Le témoin du statut, né en 1975, parti en
2039 : 3 677 euros par mois avant, 3 432 après (tranche A 44 062 → 27 658
euros par an, tranche B 60 → 13 525). Sept témoins de simulation sur 988
bougent, tous `salarie_polynesie` : scénario 1 de −10,5 % à +2,1 %, −6,7 %
en médiane ; scénario 2 de −15,7 % à −81,5 %, le compte notionnel recevant
désormais le taux réel de chaque année (4,5 % de 1968 à 1986) sous le
plafond du territoire. Une page, celle des caisses.

**Reste.** Le plafond de l'abattement de la tranche A depuis 2019 : le texte
n'en écrit pas, le CLEISS dit 30 % ; la pratique de la caisse n'est pas
connue (au lot de décisions). Les salaires de référence du texte (cinq
dernières années, puis 60, 120 et 180 meilleurs mois) ; la bonification
au-delà de la durée ; le départ dès 57 ans depuis 2019 ; les taux historiques
de la tranche B, faute du salaire horaire de référence de 1996 à 2023.
