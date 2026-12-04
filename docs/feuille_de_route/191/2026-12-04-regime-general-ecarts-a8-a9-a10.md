# Régime général : trois écarts du relevé du 4 décembre (A8, A9, A10)

**La demande.** Traiter, l'un après l'autre, les écarts A8, A9 et A10 du
relevé du 4 décembre 2026 (`ecarts/2026-12-04-ecarts-ouverts-par-regime.md`,
dans les fichiers du projet), sur Opus 5.5, A8 relu sur Fable 5.2.

**A8, corrigé : 150 trimestres aux nés avant 1900, de 1993 à 2002.**
R. 351-45, II (rédaction du 28 août 1993, LEGIARTI000006749449) : « 150
trimestres pour l'assuré né avant le 1er janvier 1934 ». La table de la fiche
`duree_requise_par_generation` s'ouvre en 1900, la règle générale ; au né
avant 1900, aucune ligne ne répondait et la version donnait 160. Le moteur
lit désormais le né avant 1900 comme celui de 1900
(`DureesRequisesDUneVersion.trimestres`), et la règle du contrôle Z3 de
même (`scripts/regles_z3/duree.py`). Né en juin 1899, pension du 1er janvier
1995 : 150 trimestres au lieu de 160. L'écart connu des propriétés attendues
est retiré ; le contrôle Z3 rend 0 surprise. Aucun cas témoin n'a un tel
assuré. Relu sur Fable 5.2 : confirmé version par version (les deux seules
lignes ouvertes à 1900 sont des « nés avant », sans borne basse).

**A9, corrigé : le calendrier des réformes au jour d'effet.** `reformes.yaml`
porte la date d'effet, que les fiches avaient déjà : la loi n° 64-1339 au
1er décembre 1964 (article 1er), non au 26 décembre ; les arrêtés du 23 juin
2011 (CAVP) et du 27 décembre 2023 (CARCDSF, CARPIMKO), publiés le 29 juin
2011 et le 9 janvier 2024 sans date propre, le lendemain. Quatre dates, et
non trois : la CARCDSF avait la même. Sans effet sur un calcul ; trois couples
du cliquet du droit daté ne sont plus à classer (86 → 83).

**A10, pas un écart.** L'article 70 du décret n° 45-0179 (rédaction de 1973,
LEGIARTI000006760656) majore de « 5 p. 100 par année postérieure à »
soixante ans ; la caisse l'appliquait à « 1,25 % par trimestre
d'ajournement » (circulaire Cnav n° 2/72, citée dans la fiche
`decote_avant_1983`), la jouissance partant au premier jour d'un trimestre
civil et l'âge s'y comptant (article 71). Le scénario 1 est le droit tel que
la caisse l'applique : le modèle la suit, rien n'est changé.
