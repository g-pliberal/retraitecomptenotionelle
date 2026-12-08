# Une fiche pour chaque régime : les huit de base et complémentaires du privé

*Action 193, 8 décembre 2026.*

**La demande.** Gilles, le 7 décembre : « J'aimerais que tous les régimes
soient traités de la même façon. Il faudrait connaître le ratio
cotisants/retraités. » Suite de
`2026-12-08-une-fiche-par-regime-fonction-publique.md`.

**Ce qui est fait.**
- La retraite des salariés de Wallis-et-Futuna (CPSWF) entre dans `PROPRES` :
  six lignes de `effectifs_caisses_propres.csv`, 2020 à 2025, source
  `ieom_wallis_et_futuna_2021_2025` (`data/sources.yaml`), les rapports
  annuels économiques de l'IEOM. Code de source `IEOM` au portage.
- Sept fiches sans effectif publié à part (`SANS_CHIFFRES`) : CPS de
  Saint-Pierre-et-Miquelon, assurance volontaire de la CFE, complémentaire des
  cultes, CARCOM, régimes professionnels intégrés, élus locaux et
  représentants au Parlement européen à l'Ircantec.
- Rangs 21 à 26 (« Salariés du privé ») et 460, 470 (« Outre-mer »).
- Défaut corrigé : une fiche sans effectif disait « Aucune réserve » même
  quand son bloc `caisse` en écrit (`reserves`) ; les cinq régimes qui versent
  au pot de l'Agirc-Arrco ou de l'Ircantec disent désormais leurs réserves.
- Budget de lecture de `/caisses` relevé de 590 à 650 (648 lus), expliqué
  dans `tests/test_web.py`, la décision attendant toujours Gilles.

**Exemple chiffré.** Wallis-et-Futuna, 2025 : 2 395 salariés déclarés à la
CPSWF au 30 juin pour 951 retraités, 2,5 pour un ; 2 303 pour 822 en 2020,
2,8. L'IEOM annonce la sortie à terme des instituteurs, passés fonctionnaires
de l'État en 2026 (rapport 2025, p. 141).

**Trouvé à côté, sans en faire une série.**
- Élus à l'Ircantec : 201 300 élus allocataires fin 2024 (204 100 fin 2023) ;
  les élus cotisants, seulement en part, 6,4 % des 3 204 400 cotisants de
  2023, soit environ 205 000 (rapport d'activité 2024). Le jeu
  « Actifs et cotisants IRCANTEC » de data.gouv.fr les ventile, mais son
  fichier renvoie à une page morte de la Caisse des dépôts.
- CFE : 57 000 adhérents à l'assurance vieillesse en 2014, 299,5 M€ encaissés
  pour la Cnav (IGAS et IGF, juillet 2015).
- Saint-Pierre-et-Miquelon : branche vieillesse de la CPS, 17,4 M€ en 2024,
  solde de -8,5 M€, la CNAM équilibrant la caisse (IEDOM, rapport 2024, p. 142).

**Cherché sans résultat.** Les rapports d'activité de la CPS de
Saint-Pierre-et-Miquelon ; le rapport d'activité 2024 de la CFE ; les
effectifs des cultes à la CAVIMAC, de la CARCOM à l'Agirc-Arrco ou à
l'ANGDM, des régimes intégrés, des anciens représentants au Parlement
européen.

**Rouge réparé.** La course de GitHub sur 360b503 était rouge :
`test_le_procede_ce_n_est_pas_x_c_est_y_a_disparu[/caisses]` trouvait
« , et non » dans la fiche de l'ATC-ICNA et dans le manque de la CPRN,
section C. Les deux phrases sont récrites, sans changer ce qu'elles disent.
