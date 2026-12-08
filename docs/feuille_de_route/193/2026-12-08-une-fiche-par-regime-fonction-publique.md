# Une fiche pour chaque régime : les neuf de la fonction publique

*Action 193, 8 décembre 2026.*

**La demande.** Gilles, le 7 décembre : « J'aimerais que tous les régimes
soient traités de la même façon. Il faudrait connaître le ratio
cotisants/retraités. » Suite de
`2026-12-07-une-fiche-par-regime-liberaux-restants.md`.

**Ce qui est fait.**
- La caisse locale de retraites des fonctionnaires de Nouvelle-Calédonie
  (CLR, `fonctionnaires_pacifique`) entre dans `PROPRES` : deux lignes de
  `effectifs_caisses_propres.csv`, source `gnc_communique_clr_2022`
  (`data/sources.yaml`), le communiqué du gouvernement de la
  Nouvelle-Calédonie du 9 mars 2022. Code de source `GNC` au portage.
- Huit fiches sans effectif publié à part (`SANS_CHIFFRES`) : CRFOM, caisses
  d'Algérie, du Maroc et de Tunisie, CRFM de Mayotte, caisses locales
  d'Alsace-Moselle, cultes d'Alsace-Moselle, RETREP, ATC-ICNA, cantonniers
  de l'État. Chacune nomme la source cherchée, et ce qu'on a trouvé à côté.
- Rangs 71 à 79, famille « Fonction publique », après le FSPOEIE.
- Budget de lecture de `/caisses` relevé de 505 à 590 (586 lus), expliqué
  dans `tests/test_web.py`, la décision attendant toujours Gilles.

**Exemple chiffré.** CLR, fin 2020 : 10 947 agents affiliés pour 5 307
pensionnés (dont 4 678 pensions principales), 2,1 pour un ; fin 2019,
10 699 pour 5 183. Ils étaient huit pour un en 1986 (avis n° 06/2024 du
CESE de Nouvelle-Calédonie).

**Trouvé à côté, sans en faire une série.**
- Cultes d'Alsace-Moselle : 1 144 ministres des cultes en fonction au
  31 décembre 2022 (réponse à la question écrite AN n° 7183, JO du
  31 octobre 2023) ; leurs pensionnés ne sont pas comptés à part.
- RETREP : 877 080 € de frais de gestion versés à l'APC en 2024 (RAP 2024
  de la mission « Enseignement scolaire »), sans le nombre de bénéficiaires.
- CRFM : le service des retraites de l'État compte ses pensions avec celles
  des fonctionnaires de l'État (jaune pensions).
- Caisses locales d'Alsace-Moselle : la caisse du personnel départemental
  du Haut-Rhin, deux pensionnés fin 2022 (Caisse des dépôts), seule publiée.

**Cherché sans résultat.** Les rapports d'activité de la CLR après 2020 ;
le PAP 2026 « Régimes sociaux et de retraite » (ORTF, chemins de fer
secondaires : sans effectifs) ; le RAP 2024 de l'enseignement scolaire pour
le RETREP ; la Caisse des dépôts pour l'ATC-ICNA et les cantonniers.
