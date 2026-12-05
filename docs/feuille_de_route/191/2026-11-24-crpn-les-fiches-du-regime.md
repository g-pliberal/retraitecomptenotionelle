# Les navigants de l'aviation civile : la caisse en sept fiches, au format de la note 0009

**Reprise, au 5 décembre 2026.** Les sept fiches de la
caisse des navigants sont sur `main`. Le moteur en lit six : le talon, la
majoration temporaire, la décote de 2012 à 2021, la limite des annuités
(« a »/360, sans descendre sous trente), les vingt annuités de l'ouverture
depuis 2012 et la bonification pour trois enfants ; la cotisation suit le
taux appelé de chaque exercice depuis 2012, au minimum du texte de 2017
à 2021, en attendant la réponse de la caisse. Reste le modèle, une règle à la
fois : la limite de la première tranche, les vingt-cinq meilleures années ;
puis la majoration de 1995 et l'ouverture d'avant 2012. Attendent le
propriétaire : la majoration de 1984, la rédaction de 2012 aux pensions
liquidées avant, et la notice de la caisse (« a » simplifié, TV) contre
R. 426-16-1. Commencer par la note
`191/2026-12-04-crpn-la-bonification-pour-enfants.md`.

Le 24 novembre 2026, sur Opus 5.5, à la demande du propriétaire : une
session par régime, chaque fiche remplie en entier au format de la note
0009. Non relue sur Fable 5.2. Préparée sans envoi sur `main`, à la
consigne du coordinateur : l'étape 7 de la note tient les compteurs des
cliquets, les cas témoins et les sorties figées.

**Ce qui est fait.** Les versions se coupent au jour, sur la date d'effet de
la pension, sauf la cotisation, coupée sur l'année des revenus.

| Fiche | Versions | État | Textes |
|---|---|---|---|
| `crpn_pension_des_navigants` | 8, de 1984 à 2027 | approchée | R. 426-5, R. 426-16-1-1, décret n° 2011-1500, art. 26, IV, R. 6527-36 à R. 6527-44 |
| `decote_crpn` | 5 | approchée | R. 426-18, R. 426-11, art. 26, II et III, R. 6527-21 à R. 6527-23 |
| `crpn_ouverture_du_droit`, neuve | 4 | approchée | R. 426-15-1, R. 426-11-1, R. 426-11, art. 26, I, R. 6527-21 |
| `crpn_cotisation`, neuve | 8 | approchée | R. 426-6 à R. 426-8, D. 6527-11 à D. 6527-15 |
| `crpn_majoration_temporaire`, neuve | 7 | manquante | R. 426-16-1, R. 6527-46, R. 6527-46-1 |
| `crpn_bonification_enfants`, neuve | 4 | manquante | R. 426-16-1, R. 6527-45 |
| `crpn_talon`, neuve | 3 | manquante | R. 426-16-3, R. 6527-47 |

La table `data/reference/legislation/crpn_par_version.csv` est écrite par
`scripts/fetch/dila_legi_crpn.py` depuis l'index LEGI : les coefficients de
minoration, les annuités et les âges de l'article 26, les limites des
tranches et les taux d'appel. `tests/test_crpn_par_version.py` tient les
bornes, les textes cités, les lignes désignées et les montants de 2026 :
0,12 % du plafond mensuel par annuité (120,15 € pour vingt-cinq), 0,8 %
(801 €), les taux de 7,668 % et 13,632 % appelés à 111 %.

**Les écarts au texte**, mesurés par le portage ou calculés à la main :

- le talon manque : trente annuités à 0,8 fois le salaire moyen, départ en
  mars 2026 ; le modèle sert 16 911,54 € par an, le minimum en garantit
  27 687,74 € (+64 %) ;
- la majoration temporaire manque : 801 € par mois en 2026 pour vingt-cinq
  annuités, de cinquante-cinq ans à l'âge légal ;
- la pension est bornée à trente annuités depuis 2012 : avec quarante
  annuités en 2026, le modèle sert 40 459,91 €, le texte environ 54 000 €
  (+33 %) ;
- la décote de 2012 à 2021 ne suit pas l'année d'effet : vingt-cinq annuités
  en février 2016, le modèle sert 20 840,14 €, le texte 27 786,85 € (+33 %) ;
- l'ouverture n'oppose pas les vingt annuités : quinze annuités en mars 2019,
  13 778,56 € servis quand le texte attend soixante ans ; le départ anticipé
  de quarante-cinq à cinquante ans, d'avant 2012, est refusé ;
- le taux d'appel de 2022 à 2025 manque : de 4,1 % à 5,4 % de cotisation en
  moins ;
- la bonification pour enfants manque : 120,15 € par mois pour trois enfants
  et vingt-cinq annuités ;
- la limite de la première tranche est de quatre plafonds à toute date :
  +3,1 % en 2010 et +9,3 % en 2005 à quatre plafonds ;
- la carrière entière remplace les vingt-cinq meilleures années : +4,8 % sur
  une carrière qui croît de 1 % par an.

**Lectures à trancher** (`lectures_divergentes` des fiches) : le « 1 p. 100
du plafond » de 1984, annuel ou mensuel ; le renvoi de R. 426-16-1 au
R. 426-11, II, A, 1°, sans objet de 2022 à 2023, quand la caisse applique
cinquante-cinq ans ; « à titre onéreux », écrit en 2023 seulement ; la décote
que la caisse applique à la bonification ; l'arrondi au centième, parti de
D. 6527-14 et D. 6527-15 en novembre 2023 ; le « a » de la formule de la
caisse, qui s'annule au-delà de 9 000 jours.

**Introuvable** : les taux d'appel de 2017 à 2021 ; l'indice corrigé de
variation des salaires avant 2026 (39,0668 en 2026) ; la valeur N du fonds
de 1995 à 2011 ; la formule de R. 426-18-1 ; les formules du salaire moyen
et du coefficient TV, en image au Journal officiel et lues dans les notices ;
l'annexe du « a » de R. 6527-40 ; R. 6527-35, absent de l'index ; les textes
d'avant 1984 ; le talon de 2020 à 2025.

**Pour l'intégration** :

- `citees_sans_reponse` de `data/reference/textes/perimetre.yaml` baisse de
  quatre (429 à 425 au 24 novembre) ;
- le tableau de bord compte 1 010 parties de la carte de justesse, et non 978 ;
  GitHub le refait ;
- `tests/cliquets_de_justesse/filets_rapport.yaml` nomme deux versions de
  la pension passées à `decote_crpn` ; `scripts/filets.py` le récrit ;
- les limites de `crpnpac.yaml` et `crpnpac_tranche_2.yaml` renvoient à la
  fiche de la pension pour la majoration, les enfants et le minimum, qui ont
  leurs fiches : les renvois changent le paquet et le témoin des pages ;
- les exemples de la caisse à porter à `tests/temoins/exemples_officiels.yaml`
  et les réformes à déclarer sont dans le dépôt du correctif, avec ces
  écarts.

## L'intégration, le 4 décembre 2026

Sur Opus 5.5, relue sur Fable 5.2. Le correctif s'est appliqué sans
conflit sur `main` (`4a360ac`). Le compteur `citees_sans_reponse` passe de
428 à 424 ; le fichier de régime `crpnpac.yaml` renvoie ses limites aux
fiches `crpn_majoration_temporaire`, `crpn_bonification_enfants` et
`crpn_talon`. La version de 1984 de la majoration temporaire garde ses
citations, mais la fiche ne lit plus le plafond annuel : le choix entre
plafond annuel et mensuel est soumis au propriétaire, et la version ne
s'exécutera pas avant sa réponse. Aucun résultat ne bouge : les témoins,
refaits, sont identiques.

La relecture sur Fable 5.2 a trouvé un défaut, corrigé avant l'envoi : de 2012
à 2023, la majoration temporaire commence aux annuités de l'ouverture de
l'année d'effet (seize en 2012 à dix-neuf et demie en 2019, décret
n° 2011-1500, art. 26, I), que la fiche lit maintenant dans la table, et non
aux vingt annuités. Restent, non bloquants : `decote_crpn` date du
1er janvier 2022 deux rédactions que `redactions.csv` date du 16 décembre
2021 ; l'âge sans décote de soixante ans, tenu de la page de la caisse
(L. 6521-4 absent de l'index) ; quelques paramètres et faits que les
citations, abrégées par « [...] », ne portent pas.
