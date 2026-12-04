# Les navigants de l'aviation civile : la majoration temporaire servie depuis 2005

Le 4 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Deuxième règle de la
caisse des navigants que le moteur lit dans sa fiche, après le talon
(`2026-12-04-crpn-le-talon-branche.md`).

**La règle** (fiche `crpn_majoration_temporaire`, R. 426-16-1 puis
R. 6527-46). Par annuité, vingt-cinq au plus, 0,8 % du plafond mensuel :
de cinquante à soixante ans de 2005 à 2011 ; depuis 2012, à la pension sans
décote, de l'âge de l'article 26, II du décret n° 2011-1500 de l'année
d'effet (cinquante-cinq ans depuis 2021) à l'âge légal, si l'affilié a les
annuités de l'ouverture de l'année d'effet (seize en 2012 à dix-neuf et demie
en 2019, vingt ensuite). Le plafond suit chaque mois jusqu'au 31 octobre 2023,
puis est celui de la date d'effet. Depuis le 22 novembre 2023, doublée de
soixante-deux ans à l'âge légal, dans la limite de 40 % du plafond, pour qui a
la durée du taux plein hors carrière longue.

**Le code.** Une prestation temporaire, servie à côté de la pension
(`majorationDesNavigants`, `majorationNavigants` dans
`moteur/js/droit/temporaire.js`) ; la liquidation écrit sur la pension de la
caisse ses trimestres et sa décote (`navigants`, champ de `PensionRegime`).
Le paquet porte les lignes de l'article 26 par année d'effet
(`par_annee_d_effet`, `tables_de_version.par_parametre`). Comme les autres
prestations temporaires, elle n'entre pas dans la pension annuelle : la page
la dit par sa note générique. La fiche sort de l'inventaire des avantages
(`hors_inventaire`) : le fonds de majoration est cotisé.

**Ce qui bouge.** Né le 1er février 1971, navigant de 25 à 55 ans, parti sans
décote en février 2026 : rien avant, 801 € par mois après, jusqu'à ses
soixante-quatre ans, 86 508 € en tout. Né en 1960, parti à 55 ans en 2015 :
55 734 € de 2015 à 2022. La pension annuelle et les témoins ne bougent pas.

**La relecture sur Fable 5.2** a trouvé, corrigé avant l'envoi : le plafond
figé dès le 1er novembre 2023 (et non le 22) ; deux commentaires de test. Elle
a relevé, écrits aux présumés de la fiche : la décote de 2012 à 2021 que le
moteur ne calcule pas encore selon l'article 26 (un départ à 51 ans en 2012
avec 29 annuités, au taux plein du texte, est décoté de 5 % et perd la
majoration) ; la durée du taux plein du doublement jugée au départ.

**Restent.** La version de 1995 (la limite de la deuxième tranche, réévaluée
depuis 86 400 F de 1962, introuvable) et celle de 1984 (plafond annuel ou
mensuel, au propriétaire). Une question au propriétaire : la rédaction de 2012,
écrite pour « la période de jouissance », vaut-elle pour les pensions liquidées
avant (jusqu'à l'âge légal et non soixante ans), et le doublement de 2023 pour
celles déjà servies ? Le moteur tient la version de la date d'effet.
