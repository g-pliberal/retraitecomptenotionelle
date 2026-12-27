# Le minimum de pension de la RATP, et les agents de la SNCF et de la RATP entrés avant dix-huit ans (action 193, 27 décembre 2026)

Suite de `2026-12-27-les-annees-ajoutees-a-la-sncf-et-a-la-ratp.md`, dont elle ferme les deux premiers restes.

**Le minimum de pension de la RATP.** Le modèle n'en servait aucun. L'article 27 de son règlement (décret n° 2008-637)
donne à vingt-cinq ans de services le minimum garanti des fonctionnaires, et 4 % de moins par année qui manque.

| Pension prise | Qui l'a |
|---|---|
| jusqu'en 2016 | toute pension |
| depuis 2017 | le taux plein ; l'âge où la décote s'annule, moins neuf trimestres en 2017, un en 2021 ; le parent d'un enfant invalide |
| depuis 2017, à l'ancienne règle | qui avait avant 2017 l'âge de l'ancien article 6, avancé d'un an par enfant né avant juillet 2008 |

L'agent des bureaux parti en octobre 2017 après vingt-cinq ans, à 30 % du salaire moyen, a 963,04 € par mois : le montant
que la Cour des comptes relève à cette date (rapport de juillet 2019, tableau n° 5). La mère d'un enfant née en juillet 1957,
entrée en juillet 1986 et partie en juillet 2018, a 11 556 € par an, et non 6 985.

**Les pensions de la RATP d'avant juillet 2008** se comptaient au semestre, et non au trimestre (ancien règlement, article 30,
II) ; le temps partiel y comptait pour sa fraction. Entré en septembre 1974 et parti en mars 2007, l'agent a 130 trimestres,
et non 129 ; avec dix ans à mi-temps sur trente, 100, et non 120.

**Les années d'avant dix-huit ans.** Jusqu'en juin 2008, la SNCF et la RATP n'affiliaient leur agent qu'à dix-huit ans : il
cotisait avant au régime général (décret n° 2008-639, article 37 ; décrets n° 2008-47 et n° 2008-48 du 15 janvier 2008 ;
question n° 20561 à l'Assemblée nationale). Le modèle les comptait au régime spécial. Elles vont désormais au régime général et
à l'Arrco, et la page de résultat le dit. À la RATP, la condition tombe le 1er juillet 2008 pour tous ; à la SNCF, pour les
seuls agents admis depuis.

Pension de la SNCF de l'agent né en janvier 1955, admis à seize ans, passé au privé en 1997, parti en février 2010 :

| Salaire | Avant | Après |
|---|---|---|
| Au salaire moyen | 14 553 € | 13 433 € |
| À 30 % du salaire moyen | 13 653 € | 4 030 € |

Le second n'a plus les vingt-cinq ans que demande le minimum de pension de la SNCF : il en a vingt-quatre.

**Au passage**, un décompte de la fonction publique d'avant 2004 : les années ajoutées aux policiers s'arrondissaient à part,
au trimestre, quand l'article R. 26 arrondit le tout au semestre. Un trimestre de trop ou de moins, selon les cas.

**Les vérifications.** Un second Opus a relu les règles contre les textes, puis les corrections. Il a trouvé que l'ancienne
règle de 2017 oubliait l'âge avancé des mères : c'est corrigé. Sur 662 carrières tirées au hasard, 285 ne bougent pas, et
chaque écart s'explique par l'une de ces règles. Sur 750 autres, l'agent admis avant dix-huit ans a les mêmes pensions que
celui qui déclare deux emplois, sauf les points de la seconde tranche de l'Arrco, à 1,6 fois le salaire moyen. Les attendus sont
posés à la main (`tests/test_minimum_garanti_ratp.py`, `tests/test_services_ratp_avant_2008.py`,
`tests/test_affiliation_a_dix_huit_ans.py`).

Les règles sont dans les fiches `minimum_garanti_ratp`, `decompte_des_services_regimes_speciaux` et
`affiliation_a_dix_huit_ans_sncf_ratp` ; le code, dans `liquider.js` (`regleDuMinimumGaranti`), `compter.js` et `preparer.js`
(`affilierALAge`).

**Reste** :

- l'année d'un changement d'emploi va entière au métier le plus long, dans tous les régimes (fiche `un_statut_par_annee`) :
  l'agent né en juillet 1955, admis à dix-sept ans et parti à cinquante-cinq, a 146 trimestres à la SNCF, quand on lui en doit
  148. C'est l'étape suivante ;
- les services d'avant dix-huit ans à l'Opéra (décret n° 68-382, article 6, danseurs à part) et à la Comédie-Française (décret
  n° 68-960, article 6), que le modèle compte ;
- la pension de réforme, à tout âge et sans décote, et l'agent handicapé, à la SNCF et à la RATP ;
- le minimum garanti du fonctionnaire, parent d'un enfant invalide, qui part après l'âge ordinaire : L. 17 en parle comme
  l'article 27 de la RATP, et le modèle ne le sert qu'avant cet âge ;
- l'agent de la SNCF recruté avant 2020 dont la pension d'invalidité commence depuis : une petite pension du régime général y
  prend un plancher qui ne lui revient pas (`regimeDeLaPensionDInvalidite`, qui ne lit pas la date d'entrée).
