# Le service national compte dans la pension publique (action 193, 26 décembre 2026)

Trouvé par `2026-12-26-la-liste-de-grok.md`. Le code des pensions compte les services
militaires, faits avant ou après l'entrée en fonctions (L. 5, 2°, et L. 11) ; la CNRACL et les
ouvriers de l'État les prennent du même article. Le modèle ne les comptait que si l'agent
était déjà en fonctions, et jamais pour ouvrir le droit. Hommes nés en 1962, partis à 64 ans,
toutes pensions, en euros par an :

| Carrière | Avant | Après |
|---|---|---|
| Salarié en 1982, appelé en 1984, fonctionnaire de l'État de 1986 à 2025 | 41 951 € | 42 660 € |
| Hospitalier de 1984 à 1996, appelé en 1985, puis salarié : rétabli au régime général | 28 713 € | 29 221 € |
| Appelé en 1983, hospitalier de 1984 à 1997, puis salarié : quinze ans, donc une pension | 31 417 € | 31 152 € |
| Appelé en 1983, engagé de 1984 à 1997, puis salarié : une pension militaire dès 1998 | 31 070 € | 33 070 € |

- **Un seul régime compte l'année** : le premier d'après le service, mais avant lui le régime
  spécial qui sert une pension, le code des pensions et la CNRACL d'abord (lettre
  ministérielle du 3 mai 2002, citée par la réponse à la question écrite n° 4376). Le régime
  général la perd donc quand l'État la prend, et la garde quand l'État est déjà au maximum.
- **L'engagé** l'ajoute à ses services militaires : quinze ou dix-sept ans, et le cinquième.
- **Les congés** de maladie, de maternité et d'accident du fonctionnaire comptent désormais
  dans la durée qui ouvre sa pension (L. 9), et passent au régime général avec ses autres
  années s'il part sans droit (D. 173-16).
- **La scission de la pension de l'État** entre l'armée et un emploi civil n'est pas touchée :
  rien ici n'en dépend.

Deux relectures par un second modèle ont trouvé neuf puis sept cas, corrigés ou dits dans
`docs/limites/ecarts-au-droit-positif.md`, « Le service national ». Aucun témoin ne bouge :
aucun ne portait de service national. Tests : `tests/test_service_national_fonction_publique.py`.

**Reste** : relire à la Cnav la lettre du 16 mars 2004 et la fiche 3.16 de la circulaire
2017-1, dont le site ne répondait pas ; donner l'année aux autres régimes spéciaux, un par un,
dans leur règlement.
