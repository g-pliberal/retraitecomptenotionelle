# Mayotte : le salarié ne doit ni la CEG ni la CET de l'Agirc-Arrco

Le 5 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Écart A25 du relevé
des écarts ouverts du 4 décembre (fichiers du projet,
`ecarts/2026-12-04-ecarts-ouverts-par-regime.md`), relevé « hors du diff »
par `2026-12-04-mayotte-cotisations-du-salarie.md`. Règle 1 du projet ;
aucun autre chantier sur Mayotte.

**Le texte.** L'ordonnance n° 2002-411, article 23-7 (LEGIARTI000025021041) :
les régimes de l'Agirc-Arrco « sont rendus applicables à Mayotte dans des
conditions fixées par un accord » des partenaires sociaux. Aucun arrêté
d'extension au Journal officiel (index JORF au 30 novembre 2026) ; la réponse
à la question écrite n° 1063 (JO AN du 27 décembre 2022, p. 6734) : les
salariés de Mayotte « ne cotisent pas à un régime complémentaire de
retraite ». La CEG et la CET sont des contributions de l'Agirc-Arrco (ANI du
17 novembre 2017, articles 37 et 38).

**Fait.** Les postes `equilibre_general` et `equilibre_technique` du profil
`salarie_prive` portent `non_due_avec: [cssm_mayotte]` : la caisse de Mayotte
dans le bloc retraite les écarte des lignes de la fiche, du périmètre de la
réduction générale et de son coefficient maximal, comme le profil
`salarie_ircantec`, qui ne les a pas. Python, JavaScript et le paquet. Le
compte et le cycle de vie ne bougent pas (`contributions_equilibre_agirc_arrco.yaml`
ne les déclenchait déjà que sur l'Agirc-Arrco).

**Ce qui bouge.** La fiche de paie du salarié de Mayotte, non sa pension.
30 000 € bruts en 2026 : net 25 215,65 € au lieu de 24 957,65 € (+258 €,
0,86 % × 30 000) ; 60 000 € : +626,27 € (CEG 0,86 % × 48 060 + 1,08 % ×
11 940, CET 0,14 % × 60 000).

**La relecture** sur Fable 5.2 a trouvé, corrigé avant l'envoi : le
coefficient maximal de la réduction générale comptait encore la CEG
patronale ; la réduction n'avait pas de test ; une citation reformulée.

**Vérifié.** `tests/test_mayotte.py` (deux tests, vus rouges), suites rapide
et du site vertes, hors `test_le_portage_javascript_retrouve_les_chiffres_du_modele`
(« les sections de santé minorent comme leurs règlements », CARCDSF), déjà
rouge sur `main`.

**Reste.** L'APEC du cadre de Mayotte ; les autres postes de la fiche
(maladie, chômage, réduction générale, complémentaire santé), ceux de la
métropole, non relus pour Mayotte ; la fusion de 2028.
