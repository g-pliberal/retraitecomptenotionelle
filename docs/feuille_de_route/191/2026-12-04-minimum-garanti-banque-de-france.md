# Le minimum garanti de la Banque de France : la réforme de 2016

**La demande.** L'écart A5 du recensement du 4 décembre
(liste du dossier du projet `ecarts/2026-12-04-ecarts-ouverts-par-regime.md`),
laissé par `2026-11-21-etape-4-taux-plein-de-la-banque-de-france.md` : la
minoration de l'âge du minimum garanti de l'article 72, III, du règlement,
et la date depuis laquelle l'article 34 réserve le minimum au taux plein.
Sur Opus 5.5 ; aucun autre chantier ne touchait la Banque de France.

**Le texte.** Lu dans les index LEGI et JORF du dépôt. L'article 34
d'origine sert le minimum « aux fins de liquidation de la pension », sans
condition, et le c sous quinze ans. Le décret n° 2012-701 le récrit comme
L. 17 (article 27 : taux plein, âge d'annulation de la décote, invalidité ;
le d sous quinze ans) et ajoute le III de l'article 72 (article 38 : neuf
trimestres ôtés à cet âge en 2016, puis sept, cinq, trois, un). L'article 41,
IV, fait valoir l'un et l'autre aux pensions prenant effet à compter du
1er janvier 2016, l'agent qui avait atteint avant l'âge de l'ancien
article 26, a (soixante ans, cinquante-cinq aux emplois classés), gardant
l'ancien article 34.

**Fait.** Le moteur appliquait à la Banque la date de la fonction publique,
2011, sans la minoration ni le d. La fiche datée
`minimum_garanti_banque_de_france` porte trois versions sur la date d'effet ;
`regleDuMinimumBanqueDeFrance` (`liquider.js`) la lit. La fonction publique,
la CNRACL et le FSPOEIE ne changent pas. Tests :
`tests/test_minimum_garanti_banque_de_france.py`, vu rouge sur six cas.

**Chiffre.** Carrière privée de 22 ans, puis la Banque, à 40 % du plafond :

| Agent | Avant | Après |
|---|---|---|
| né en juin 1953, entré à 45 ans, parti en juillet 2015 (décote) | 5 222,70 € par an | 8 850,29 € (minimum, ancien article 34) |
| né en juin 1955, même carrière, parti en juillet 2017 | 5 172,87 € | 8 859,14 € (sauvegarde de l'article 41, IV) |
| né en février 1956, parti à 63 ans en 2019 (décote) | 5 605,31 € | 9 220,23 € (âge minoré : 61 ans et 3 mois) |
| né en mars 1962, entré à 54 ans, 52 trimestres, parti à 66 ans et 9 mois | 8 607,28 € (le c) | 5 346,14 € (le d, 52/168) |

**Laissé.** La sauvegarde à l'âge abaissé de l'ancien article 28 (carrière
longue), approximation déclarée dans la fiche ; aucun exemple chiffré publié
par la Banque de France n'a été trouvé.

**Relecture sur Fable 5.2**, après l'envoi : le code conforme au texte sur
la date, la sauvegarde, la minoration, le c et le d, et les autres régimes
inchangés. Elle a relevé que le décret n° 2023-693 (article 2, 15°) fait du
a de l'article 34, depuis le 1er septembre 2023, « le salaire minimum
interprofessionnel de croissance net » : la fiche le disait à tort inchangé.
Corrigé dans la fiche, qui déclare l'écart (`approchee`) ; le modèle garde
la référence de la fonction publique tant que le propriétaire n'a pas
tranché ce que le texte laisse ouvert (SMIC de quelle date, mensuel ou
annuel, pensions déjà servies). L'invalidité n'est pas portée à la Banque.
