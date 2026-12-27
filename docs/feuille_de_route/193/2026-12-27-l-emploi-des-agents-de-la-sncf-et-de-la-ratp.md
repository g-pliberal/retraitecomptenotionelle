# L'emploi des agents de la SNCF et de la RATP (action 193, 27 décembre 2026)

Suite de `2026-12-27-l-age-de-depart-a-la-sncf-et-a-la-ratp.md`. Le formulaire n'offrait que « SNCF » et « RATP », et le
calcul prenait l'agent pour un conducteur de train ou un agent du tableau B, qui partent dès cinquante à cinquante-quatre
ans. En 2017, moins d'un départ sur dix à la SNCF était d'un agent de conduite (Cour des comptes, juillet 2019).

**Le formulaire demande l'emploi.** Deux statuts à la SNCF, la conduite des trains et les autres emplois ; trois à la
RATP, le tableau B (stations, conduite), le tableau A (ateliers, entretien, magasins) et les emplois sédentaires (décret
n° 2008-637, article 2 et annexe). L'agent change d'emploi en ajoutant un métier, même après la fermeture du régime : le
contrat est le même, et il y garde ses droits. Un relevé de carrière ne dit pas l'emploi : la page prévient, et dit quel
statut écrire à la place.

**L'âge de chacun**, que les réformes de 2011 et de 2023 relèvent de deux ans chacune, génération par génération :

| Emploi | Le droit s'ouvre | La décote s'annule | Années faites dans l'emploi |
|---|---|---|---|
| Conduite des trains | à 50 ans, puis 52 et 54 | à 55 ans, puis 57 | 15, puis 17, ou conduire encore |
| Tableau B de la RATP | à 50 ans, puis 52 et 54 | à 55 ans, puis 57 | 25, puis 27 |
| Tableau A de la RATP | à 55 ans, puis 57 et 59 | à 60 ans, puis 62 | 25, puis 27 |
| Autres emplois de la SNCF | à 55 ans, puis 57 et 59 | à 60 ans, puis 62 | aucune |
| Emplois sédentaires de la RATP | à 60 ans, puis 62 et 64 | à 65 ans, puis 67 | aucune |

**Plusieurs emplois à la RATP** (article 8). L'âge des sédentaires baisse de dix ans au plus pour le tableau B, de cinq
pour le tableau A, au prorata des années qu'on y a faites ; il faut trente à trente-deux ans de services en tout, cinq de
moins au plus. Depuis septembre 2023, la règle va aussi à qui n'a tenu qu'un emploi et l'a quitté trop tôt. De 2025 à
2033, l'âge où la décote s'annule reste celui que l'agent avait avant la réforme de 2023 (article 51-1, VII, 2°).

**La dérogation de juin 2024.** À qui a changé d'emploi, les ministères ont laissé la caisse n'étaler la réforme de 2023
que de trois mois par année où le droit devait s'ouvrir, de 2025 à 2031 (lettre aux actifs n° 13). Le décret n'en dit
rien ; le modèle la suit, tant que l'agent garde l'emploi qu'il tenait le 1er août 2024.

Pension de l'entreprise en euros par an, au salaire moyen, à qui est né en janvier 1970 et entré en janvier 1995 :

| Emploi | Son droit s'ouvre | Départ | Avant | Après |
|---|---|---|---|---|
| SNCF, hors conduite | à 57 ans et 9 mois, et non 51 ans et 4 mois | 60 ans | 32 569 € | 29 370 € |
| Le même | | 62 ans | 36 451 € | 36 022 € |
| RATP, tableau A | à 57 ans et 9 mois, et non 51 ans et 4 mois | 62 ans | 36 451 € | 36 022 € |
| RATP, sédentaire | à 64 ans, et non 51 ans et 4 mois | 64 ans | 40 500 € | 33 625 € |
| RATP, quinze ans au tableau B, puis sédentaire | à 57 ans, et non 51 ans et 4 mois | 60 ans | 32 569 € | 29 772 € |
| RATP, tableau B de 2000 à 2019, puis le privé | à 58 ans et 4 mois, et non 64 ans | 64 ans | 15 659 € | 18 530 € |

L'agent de conduite et celui du tableau B qui a ses années de services gardent leur âge et leur pension.

- **La limite d'âge** était de soixante ans, de 1954 à janvier 2010, à qui conduit ou a conduit quinze ans, et à qui tient
  à soixante ans un emploi du tableau B : le modèle leur prêtait soixante-cinq ans, et leur servait une surcote. Depuis
  septembre 2023, le maintien jusqu'à soixante-dix ans ne va plus qu'aux emplois qui n'abaissent pas l'âge.
- **Le minimum de pension de la SNCF** (décret n° 2011-291, article 18, II) garde ses anciennes conditions à qui avait
  avant 2017 l'âge de son emploi : cinquante-cinq ans, et non cinquante, à qui ne conduit pas. À 30 % du salaire moyen,
  l'agent né en janvier 1964, entré à vingt ans et parti à cinquante-six, avec décote, a 6 073 € par an, et non 14 911.
- **La mère de trois enfants** partie avant septembre 2023 ne lit plus une règle postérieure à sa pension ; à la RATP, faute
  des années de son tableau, elle doit la durée de ses soixante ans.

**Les exemples de la caisse de la RATP** (`exemples_officiels.yaml`). Le modèle rend la date de trois d'entre eux : l'agent
du tableau B né le 18 janvier 1973, janvier 2028 ; le sédentaire né le 1er août 1966, août 2029 ; Régis, passé par trois
emplois, avril 2032 s'il quitte l'entreprise en 2025. Resté, Régis part au modèle en novembre 2030, par la dérogation ; la
caisse dit avril 2031, au simulateur de son site, qui « n'affichera pas » la dérogation, et le modèle aussi, sans elle. Ce
site refuse nos requêtes : les lettres n'ont été lues que par les extraits d'un moteur de recherche.

**Les vérifications.** Un second Opus a relu trois fois les règles contre les textes. L'âge de 1 750 carrières tirées au
hasard, refait par un calcul à part, est le même ; l'âge où la décote s'annule à la RATP, sur 600 carrières, aussi. Sur
2 900 carrières comparées avant et après, un millier hors des deux entreprises : aucune de celles-là ne bouge.

Les autres attendus sont posés à la main sur les décrets (`tests/test_emploi_sncf_ratp.py`). Le code est dans
`moteur/js/droit/sncf_ratp.js` et `limite_age.js` ; les statuts, dans `affiliations.yaml` (`emploi`, `meme_contrat_que`) ;
les règles, dans les fiches `age_ouverture_sncf_ratp`, `depart_anticipe_parents_ratp`, `limite_age_sncf_ratp` et
`minimum_pension_sncf`.

**Reste** :

- les années que les règlements ajoutent aux services de conduite et des tableaux, à qui est entré avant 2009 (SNCF,
  article 9 ; RATP, article 20) ;
- le minimum de pension de la RATP (article 27) ;
- la pension de réforme, servie à tout âge et sans décote (SNCF, article 2 ; RATP, article 6) ;
- l'agent handicapé, que les deux règlements laissent partir plus tôt.
