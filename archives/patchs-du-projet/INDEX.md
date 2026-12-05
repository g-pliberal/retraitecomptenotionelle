# Patchs rapatriés du dossier du projet (5 décembre 2026)

Le dossier partagé du projet gardait 87 patchs et diffs déposés par des sessions
(ancienne pratique). La règle 8 du projet (5 décembre 2026) veut que GitHub garde
tout le code : ils sont ici, chacun à son chemin d'origine sous ce dossier, et
le dossier du projet ne les garde plus. Les notes (`LISEZ-MOI.md`) qui les
expliquent sont restées dans le dossier du projet, au même chemin.

Cette branche n'est pas faite pour être fusionnée : elle sert d'archive. Pour
reprendre un patch : `git show origin/archives/patchs-du-projet:archives/patchs-du-projet/<chemin> > x.patch`,
puis `git apply --3way x.patch` sur une branche à soi.

État vérifié le 5 décembre 2026 contre `origin/main` d573720 (`git apply --check`).

| Patch | État | MD5 |
|---|---|---|
| `architecture/135-suite-geste-7/geste-7-cliquets.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `485dabd985f4699f9e821a0846694b55` |
| `architecture/191-cafat-majoration-du-report/majoration-du-report.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `48f08549d781663a9d2a3c1167296aaf` |
| `architecture/191-etape-2-troisieme-session-en-attente.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `9fbdc4556e44b92dddd36d99740b2ab8` |
| `architecture/191-etape-4b-classement/0002-classement-par-la-date.patch` | s'applique tel quel sur main (d573720) ; aussi sur sa branche `attente/…` | `e551d3611d78c4c1a30f1058a5eefca2` |
| `architecture/191-retrep-enfant-invalide/0002-Action-191-les-sorties-fig-es-des-t-moins-suivent-le.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `cd1456018d7778c6af652bdc4924c3cb` |
| `architecture/artistes-auteurs-ircec/seuil-raap-sources.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `cad4b3fc6775c30b9b370100e2069be5` |
| `architecture/artistes-auteurs-ircec/sources-du-5-decembre.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `ab7d13b0cba963beff0a1824eb8e865a` |
| `architecture/cavom-complementaire/0001-CAVOM-la-grille-des-classes-de-1979-2015-au-texte-de.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `62e738d9ff74da5620a031ce378f4f39` |
| `architecture/cavom-complementaire/0002-CAVOM-de-1979-2015-chaque-exercice-cotise-sa-classe-.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `4ed669f93f1fb45af264fd8180e30b5b` |
| `architecture/cavom-complementaire/0003-CAVOM-les-d-crets-de-1979-1983-lus-au-fac-simil-la-c.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `5c74db25cb3e181e10a675111809ff89` |
| `architecture/cavom-complementaire/0004-CAVOM-les-r-gimes-de-1953-et-de-1955-lus-au-fac-simi.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `99e26abbde89b2c92b7cb7c5123242a2` |
| `architecture/cci-paris/integration-etape-1/diff_cci_paris.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `9e8a15ccec7f083cc01db61fba941652` |
| `architecture/cps-polynesie/integration.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `c111ff2bf6d78aa46c457de13373ff1e` |
| `architecture/crpcen/fiches/enfants_crpcen.patch` | s'applique tel quel sur main (d573720) ; aussi sur sa branche `attente/…` | `22d4f6343780ac7ccd8fdca50c4718db` |
| `architecture/crpcen/fiches/reversion_crpcen.patch` | s'applique tel quel sur main (d573720) ; aussi sur sa branche `attente/…` | `f88638a4ffab7c6525fd9552545319f0` |
| `architecture/crpnpac/talon-2026-12-04/0004-191-navigants-la-sortie-fig-e-de-la-liquidation-suit.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `b37b70926977e340d5a1278ef96e8c9e` |
| `architecture/ecarts-au-droit/agirc-arrco-sans-la-base/option-a-brouillon.diff` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `63ea8987bb48ce97eb7b90983135f2bc` |
| `architecture/ecarts-au-droit/agirc-arrco-sans-la-base/version-1/0001-Action-194-l-Agirc-Arrco-avant-l-ge-l-gal-de-juillet.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `2a3512554a95e0c8d10d5dadd1ae61bb` |
| `architecture/ecarts-au-droit/agirc-arrco-sans-la-base/version-1/option-a-brouillon.diff` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `1b9fd3cefa8cf9638dcfc2632795b09e` |
| `architecture/ecarts-au-droit/option_A_6dcec0bb.diff` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `de944aa8c92e4b2939650a3e6cedce32` |
| `architecture/ecarts-des-circulaires-cnav/travail-non-publie.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `1da0e0ed19a647ca37654a1cdea8ba0c` |
| `architecture/elus-locaux/patchs/0001-elus-locaux-fiche-et-tests.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `22703eb1a003954bbeea293f7cac7e01` |
| `architecture/majoration-independants-1984/correction-retenue.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `79d9b5f64dbbaf90a216d5f5b30e6040` |
| `architecture/marins/proposition-marins.diff` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `94f17862ce4a66068e79e375716fc882` |
| `architecture/pensions-des-militaires/fiches-0009/FUSION-sur-main-562da0f.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `0c8d6f6fdc239fff8e92157cf1694e35` |
| `architecture/pensions-des-militaires/fiches-0009/avant-fusion/A-fiches-et-tables.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `64807698b4d1b503fc27220f55f93cad` |
| `architecture/pensions-des-militaires/fiches-0009/avant-fusion/B-donnees-du-moteur.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `be4652365f750b1c2f73ef6a93e0df78` |
| `architecture/retenue/retenue.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `13b4b7e208bc2975a94c752cedc17613` |
| `architecture/retrep-moteur/travail-en-cours.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `c6c2659a88d14728946fb599e6bbc646` |
| `architecture/separation-des-axes/classification/instrumentation.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `e9366555ba4d4df5e7a7e1839b3ad495` |
| `architecture/separation-des-axes/etape-6/base-des-liberaux-septembre-2023.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `1993930c3ad5671e70df61e9ca0c51f3` |
| `architecture/surcote-agricole-164-trimestres/correction-lecture-a.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `1c534b53f8dbb8b0c62d2642cf2386dd` |
| `architecture/textes-apportes/arrete-du-14-mai-1946/0001-Action-191-l-arr-t-du-14-mai-1946-met-1944-au-coeffi.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `e3d97d4df279cba1e8e07682c9b95935` |
| `architecture/unirs-non-cadres-avant-1962/proposees/legislation/affiliations-et-avantages.diff` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `30cee8fba949c7aa43d55f5e3e29b72a` |
| `architecture/unirs-non-cadres-avant-1962/proposees/regimes/unirs.diff` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `188e6ac6538ec2ae26155bb3e70e653d` |
| `architecture/unirs-non-cadres-avant-1962/proposees/tests/tests-existants.diff` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `64ccc3a5d92730c936d023f4ef1465ae` |
| `comparaisons/2026-11-21-impot-calcul-officiel/m_ext-2024.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `c39bea84c59124164c9b626a45b90fae` |
| `comparaisons/2026-11-21-impot-calcul-officiel/m_ext-2025.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `1ea7d4a931c634270cb1d5b1724046eb` |
| `comparaisons/2026-11-21-simulateurs-des-caisses/lots/lot-01-rafp-prestation/lot.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `05164abef9c3891de21067eb2b618088` |
| `comparaisons/2026-11-21-simulateurs-des-caisses/lots/lot-02-ensap-pecari/lot.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `7750edcf542c61c978b7ad5649716082` |
| `comparaisons/2026-11-21-simulateurs-des-caisses/lots/lot-03-cnracl-cumul/lot.patch` | s'applique tel quel sur main (d573720) ; aussi sur sa branche `attente/…` | `5008aaef9a2a7a1035dc5e2d45a4132f` |
| `comparaisons/2026-11-22-simulateurs-des-caisses/depuis-le-cloud/correction-asv/asv-trimestres-civils-sur-389536e.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `15e3e3dfa9a4ffd218d8f1054ec7e1ff` |
| `comparaisons/2026-11-22-simulateurs-des-caisses/depuis-le-cloud/correction-asv/asv-trimestres-civils-sur-main-3cbd47c.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `59fb5b332ac75e0a7ed8553bce2123ed` |
| `comparaisons/2026-11-22-simulateurs-des-caisses/depuis-le-cloud/correction-asv/correction-asv-sources.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `8c29ac585f247fe1ae5052f4481f2771` |
| `comparaisons/2026-11-22-table-des-references/0001-Action-137-la-table-des-r-f-rences-de-chaque-l-ment-.patch` | s'applique tel quel sur main (d573720) ; aussi sur sa branche `attente/…` | `80bace2d9bbe828554b8208ee08f5508` |
| `comparaisons/2026-11-22-table-des-references/0002-Action-137-la-carte-de-justesse-dit-quoi-chaque-r-gl.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `521b4bb4c39fe405df06f02340b8fa0e` |
| `comparaisons/2026-11-22-table-des-references/0003-Action-137-la-confrontation-suspendue-l-tape-A-atten.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `c54e7f9c5b3bd1e7de2c4e6493fd0394` |
| `ecarts/2026-11-17-surcote-2004-2006.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `615e51ded14efdc37f9770731a629128` |
| `ecarts/2026-11-19-carpimko-carriere-longue.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `df2fd4fbc1cae9234f23ab832204ab8b` |
| `ecarts/2026-11-19-date-de-2023-du-cumul-correction-prete.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `0513307b05d93e842ae5b36fbf9b77fb` |
| `ecarts/2026-11-20-annees-1930-1944-correction-prete.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `9e63108e33236774e9af01c916ec9919` |
| `ecarts/2026-11-20-carmf-points-d-avant-1996-correction-prete.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `1d86775bceddbec8f6d6ea25ab7a8c6d` |
| `ecarts/2026-11-20-carmf-points-depuis-1996-essai.patch` | s'applique tel quel sur main (d573720) ; aussi sur sa branche `attente/…` | `80bd11248ce196c02435be2eb09d4776` |
| `ecarts/2026-11-20-cipav-points-correction-en-cours.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `7cc988467d9977205e0a104da7a3a4d1` |
| `ecarts/2026-11-20-points-agricoles-1981-1989-correction-prete.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `900620821c9521d0281bd185892d990a` |
| `ecarts/2026-11-20-sauvegarde-de-2023-correction-prete.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `f7b1fb042d4ea34998cf6e19f7ee3602` |
| `ecarts/2026-11-21-agirc-arrco-part-salariale/fabriques.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `97049553c11c2dc359abe8534f58a5ed` |
| `ecarts/2026-11-21-agirc-arrco-part-salariale/sources.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `119b7010671c6d3cca4a8ee00ca16a58` |
| `ecarts/2026-11-21-annee-equilibre/fichiers-fabriques.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `d6c1bf0efe67e9627feba1f60b7c7026` |
| `ecarts/2026-11-21-assurance-volontaire-des-expatries/complet.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `99ad1d680ab5f9879956e51354e396ad` |
| `ecarts/2026-11-21-assurance-volontaire-des-expatries/sources.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `b00a26e87c90e148a65c91c45ad34d87` |
| `ecarts/2026-11-21-cta-hors-du-partage/fichiers-fabriques.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `ce499900e9d00c4f6430193367f4a111` |
| `ecarts/2026-11-21-impot-des-non-residents/sources.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `12f66f19c08bd73a69fa7f58b9d797e3` |
| `ecarts/2026-11-21-indice-detenu-six-mois-correction-prete.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `f26c2d31c17dd9c17986bc6487a8405c` |
| `ecarts/2026-11-21-mutuelle-agirc-csg-ensemble/fabriques.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `2865977c31b1c9263a0be55f7ba8bda2` |
| `ecarts/2026-11-21-mutuelle-salaire-net/fabriques.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `c40a975624b7e700ecb63a5181cee56e` |
| `ecarts/2026-11-21-mutuelle-salaire-net/sources.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `34fe6e877962965df6c3052ce74386d3` |
| `ecarts/2026-11-21-page-droits-non-cotises/fichiers-fabriques.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `b20581139eab78c2f996840a8dab6e28` |
| `ecarts/2026-11-21-pension-etrangere-des-residents/apres-non-residents.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `0f4c506e2b5e33a3f5ea8abc185c354e` |
| `ecarts/2026-11-21-pension-etrangere-des-residents/sources.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `69a8fdf5c2278890d16ed2f7a37bd4d7` |
| `ecarts/2026-11-21-reversion-fspoeie/1-fspoeie-fichiers-fabriques.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `a19b17fe7b51cda66853ba9b5f88ffe2` |
| `ecarts/2026-11-21-reversion-fspoeie/1-fspoeie-sources.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `badddd485ae79cf1b5f93df8bfa17203` |
| `ecarts/2026-11-21-reversion-fspoeie/2-cultes-complementaire-et-limites.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `e9b1b9360d4e54a222c54ce2825c8ce9` |
| `ecarts/2026-11-21-reversion-fspoeie/2-fichiers-fabriques.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `2668ff58f14530d41b180c03fadd9b52` |
| `ecarts/2026-11-21-reversion-fspoeie/tout-en-un.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `496fddef867dc8c735c5bc5a0193997e` |
| `ecarts/2026-11-21-surcote-regimes-speciaux-au-mois/correction.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `ca6b6fc87e52767630da24bd1075f75b` |
| `ecarts/2026-11-21-trimestres-de-l-annee-d-entree/correction.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `716a063bc42957c5ed72f360efd6f4ff` |
| `ecarts/2026-11-21-tva-gardee-hors-du-partage/correction.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `6a16c9c9ce9da2830bd11a08c4de1b4e` |
| `ecarts/2026-11-21-tva-gardee-hors-du-partage/fichiers-fabriques.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `30024509a8f7529c2ef8eb3a6b479940` |
| `ecarts/2026-12-05-retrep-a20/160-pour-toutes-les-generations.patch` | s'applique tel quel sur main (d573720) ; aussi sur sa branche `attente/…` | `05bc4bb341bf551e1dba663439cf7c72` |
| `justesse/2026-11-20-age-legal-cinq-parties-prouvees/preuves-age-legal.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `c8f7a0065c8e880b363e5e9c718a0b6e` |
| `justesse/2026-11-20-etape-a-carte-calculee.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `d8bd521dc274affe4d996b344de3d2f9` |
| `justesse/2026-11-20-maternite-au-salaire-annuel-moyen/maternite-au-salaire-annuel-moyen.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `37a3d3261042ce13e581a03667183a63` |
| `justesse/2026-11-20-salaire-annuel-moyen-deux-parties-prouvees/preuves-salaire-annuel-moyen.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `518cc73c696b095d171d36337d61220f` |
| `lectures/2026-11-21-regimes-speciaux-au-texte/mesures/variante-duree-au-mois.patch` | s'applique tel quel sur main (d573720) ; aussi sur sa branche `attente/…` | `63905eb85bb3e3ba5b99026e7b346698` |
| `lectures/2026-11-21-textes-anciens-jo/patchs/3-minimum-sous-quinze-ans-1945-1976.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `22f81a8f0d4859b358d4833fda4dd6bb` |
| `lectures/2026-11-21-textes-anciens-jo/patchs/4-marins-fiche-1941-1948.patch` | ne s'applique plus sur main (main a bougé, ou déjà intégré en partie) | `c35222ab78a3715b1b028ac608129959` |
