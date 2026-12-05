# Les navigants : la bonification pour enfants suit le plafond « en vigueur »

Le 5 décembre 2026, sur Opus 5.5. Écart A23 du relevé du 4 décembre
(`ecarts/2026-12-04-ecarts-ouverts-par-regime.md`, fichiers du projet), le
« Reste » de `2026-12-04-crpn-la-bonification-pour-enfants.md`.

**Le texte** (fiche `crpn_bonification_enfants`). R. 426-16-1 du code de
l'aviation civile, rédactions de 2005 à 2018 : « 0,12 % du plafond mensuel
[...] en vigueur » ; R. 6527-45 du code des transports, depuis le
1er novembre 2023 (décret n° 2023-1008) : le plafond « en vigueur à la date
d'effet de la liquidation ». Aucune disposition transitoire lue.

**Ce qui est fait.** Une pension liquidée de 2005 au 31 octobre 2023 porte
`bonification_au_plafond` (sa part du plafond annuel, décote faite, et le
1er novembre 2023, paramètre `code_des_transports_depuis`, ajouté à la
version de 2005). `bonificationAuPlafondALEcheance` (`revalorisation.js`)
sert à chaque échéance la part du plafond de l'année jusqu'en 2023, puis
celle du 31 octobre 2023 menée comme la pension ; `faireVivre`,
`menerAuMois`, la majoration des petites pensions et la réversion la lisent.
Cinq essais de plus dans `tests/js/crpn-bonification-enfants.test.js`.

**Ce qui bouge.** Né le 1er février 1962, navigant à 22 ans, parti à 54 ans
en 2016 avec trois enfants, à deux fois le salaire moyen : la bonification,
1 158,48 € par an au départ, vaut 1 319,76 € en 2023 au lieu de 1 250,06 €,
et 1 389,71 € en 2024 au lieu de 1 316,31 € (+73,40 € par an). Aucun
témoin : aucun navigant témoin n'a trois enfants.

**La relecture sur Fable 5.2** a trouvé, corrigé avant l'envoi : `menerAuMois`
et la majoration des petites pensions ne voyaient pas la bonification ; deux
essais tiraient leur attendu du moteur, un autre ne distinguait pas la pension
du plafond ; la version de 2005 n'était pas essayée.

**Reste.** Ce que deviennent depuis le 1er novembre 2023 les bonifications
d'avant : le modèle les fige au plafond de 2023, revalorisées ensuite comme
la pension (`a_relire`) ; le relèvement des exploitants de 2023
(`releverLesExploitants`) ne lit ni elle ni la liquidation à nouveau, cas
navigant et chef d'exploitation marginal.
