# Quatre régimes pour deux assemblées (23 décembre 2026)

Le propriétaire : « On utilise la bonne façon de compter ? Il y avait un
problème entre les députés et sénateurs il me semble. » Il avait raison.

**Le critère.** Un régime est un ensemble de règles pour une population
(`docs/definitions.md`). L'annexe 1 du PLFSS 2024 (p. 16, note 1) parle des
« régimes des membres et des fonctionnaires des assemblées parlementaires
(Assemblée nationale et Sénat) ». Une fiche en réunissait deux et en taisait
deux : il y en a quatre, chacun avec son règlement, sa caisse et ses comptes.

| Régime | Pensionnés fin 2025 | Simulé |
|---|---|---|
| Députés (`assemblees_parlementaires`, code gardé) | 1 926 | oui |
| Sénateurs (`senateurs`) | 746 | aux règles des députés |
| Personnel de l'Assemblée nationale | 1 445 | non |
| Personnel du Sénat | 1 258 | non |

**Le compte.** 92 fiches et non 89 : 61 régimes en cours, 15 fermés, 16 fiches
annexes ; 79 organismes et non 76.

**Les autres fiches, au même critère.** Aucune ne compte deux fois un régime,
hors les neuf « parts » déjà mises à part. Sept réunissent plusieurs petits
régimes : ports autonomes, élus du Pacifique, caisses d'Alsace-Moselle, Algérie,
Maroc et Tunisie, régies ferroviaires d'outre-mer, cantonniers, élus locaux
d'avant 1992. Personne ne publie leurs comptes à part : elles restent une fiche
(note de décision 0010), et chacune dit désormais ce qu'elle réunit (`reunit`).

**Le règlement du Sénat n'est pas publié.** Le Journal officiel n'a que l'ordre
du jour de son Bureau, et celui du régime par points (arrêté de Questure
n° 2010-1329) a été refusé à Sauvegarde retraites. Les sénateurs gardent les règles des députés, et la fiche
le dit. L'écart est grand : Public Sénat (12 juillet 2023) donne 2 200 euros nets
par mois pour un mandat de six ans, 1 800 depuis la réforme de 2023 ; le
simulateur sert environ la moitié de ces 1 800 euros, faute du régime complémentaire par points
et de la vraie valeur de l'annuité.

**Aucune simulation ne bouge** : le statut `parlementaire` reste aux députés, le
statut `senateur` s'ajoute au menu avec les mêmes règles.

Tests : `tests/test_page_caisses.py`, `tests/test_regimes_des_elus.py`,
`tests/test_gestionnaires.py`.
