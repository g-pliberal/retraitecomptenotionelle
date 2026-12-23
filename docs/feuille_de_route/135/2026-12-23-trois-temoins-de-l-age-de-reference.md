# Trois témoins de l'âge de référence placés là où leurs règles diffèrent

Le 23 décembre 2026, après un examen de l'utilité des tests demandé par le
propriétaire. L'audit du 21 novembre l'avait relevé sans le corriger.

Les témoins `age_reference_cliquet_legal`, `age_reference_legal_sans_cliquet`
et `age_reference_cliquet_puis_esperance_vie` rendaient le même résultat au bit
près : né en 1975, l'assuré avait 67 ans pour âge de référence sous les trois
règles, et les confondre passait inaperçu.

Ils décrivent maintenant un assuré né en 1941, parti à 64 ans en 2005, sous une
bascule de 2000 : 65 ans au cliquet, 60 ans sans cliquet (l'âge abaissé en
1982), 65 ans et 3 mois quand l'espérance de vie prolonge le cliquet. Sans
cliquet, deux des pensions en comptes notionnels bougent aussi : 1 575 € par
mois au lieu de 1 309 € au scénario 3.

`test_web.py::test_les_temoins_de_l_age_de_reference_distinguent_leurs_regles`,
vu rouge avant le changement, tient les trois âges. Seuls ces trois témoins
bougent, sur 1 012 ; le modèle ne change pas.
