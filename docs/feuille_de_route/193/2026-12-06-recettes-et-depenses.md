# Les recettes et les dépenses de chaque caisse, de 2010 à 2070

Le 6 décembre 2026, le propriétaire veut, pour chaque caisse, ses recettes et
ses dépenses dans le temps. Le classeur des projections par régime du COR de
juin 2024, déjà lu par `scripts/fetch/cor_regimes.py`, les porte en milliards
d'euros de 2023, de 2010 à 2070, pour ses vingt-deux régimes : les dix-huit
caisses de la page y sont toutes, le régime général et la fonction publique
d'État compris. C'est la même source et le même millésime que la courbe des
cotisants et des retraités.

**Ce qui est fait.** `comptes_regimes.csv` (2 684 valeurs, postes `depenses`
et `ressources`), certifié par `verifier_donnees.py` (`source_comptes_regimes`) ;
le paquet porte `caisses.<caisse>.comptes` ; chaque fiche gagne une septième
question, « Combien elle encaisse et dépense, d'année en année », dont la
courbe marque 2023, dernière année observée.

**Le recoupement.** L'année 2023 du COR rejoint, à moins d'un millième, les
comptes clos que la Commission des comptes de la Sécurité sociale publie
(« Tableau 1 • Données générales » des fiches de régime) : FPE 60 220 M€ de
charges, CNRACL 26 963 et 24 440 M€ (branche vieillesse), CNIEG 8 629 et
8 836 M€, SNCF 5 400 M€ de charges vieillesse. C'est le test.

**À savoir.** Les euros sont constants de 2023 : seule 2023 se compare aux
comptes en euros courants. Les recettes comprennent ce que l'État ou d'autres
caisses versent à l'équilibre : elles égalent les dépenses à la FPE, à la
RATP, à l'ENIM. `scripts/fetch/ccss_regimes.py` rend aussi les comptes CCSS
de 2011 à 2025 de 28 régimes, en euros courants, mais leurs libellés et leurs
périmètres (toutes branches ou vieillesse seule, avant ou après équilibrage)
changent d'un rapport à l'autre : on ne les a pas versés.

**Restent.** La démographie des petites caisses hors COR (sections de la
CNAVPL, Cavimac, CRPNPAC…), par l'enquête EACR de la DREES ; les dates propres
de chaque organisme, avec leurs textes.
