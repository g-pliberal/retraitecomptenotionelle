# Les services passés de l'UNIRS d'avant 21 ans, lus à la date d'effet de la pension

**La demande.** Le 3 décembre, le reste que la note
`2026-12-03-unirs-affiliation-a-21-ans.md` laissait : les services passés de
1949 à 1957 comptaient entiers dès 16 ans, à toute date. Écart au texte,
corrigé sans accord préalable (règle 1 du projet). Sur Opus 5.5, relu sur
Fable 5.2. Avant, `main` réparé (rouge sur `33f2749` : le non-cadre
contractuel absent de l'inventaire du régime général et de l'Ircantec, pas
de pivot pour `igrante_tranche_2`), vert sur `9d17e15`.

**Fait.** La fiche `services_passes_unirs` porte dans ses versions
`age: 21` et `coefficient_avant_l_age` : 0 au règlement de 1958, 0,75
depuis avril 1982 et au régime unique. Elle entre aux `FichesDatees` ; le
moteur la lit à la date d'effet (`partDesServicesPasses`,
`moteur/js/droit/acquerir.js`), pour les seules années d'avant la création
du régime : les services calédoniens de 1958 à 1961 ne bougent pas. L'année
des 21 ans se proratise comme `partAffiliee`.

**Le salaire net.** Sans objet : la fiche de paie
(`moteur/js/remuneration.js`) ne se calcule que de la bascule au départ, ou à
l'année courante pour la saisie en net ; jamais de 1958 à 1961.

**La relecture.** Sur Fable 5.2 : textes et code justes. Corrigés : le rien
avant 21 ans de 1958 déclaré supposé (p. 50, non p. 51) ; un test du moteur
pour une pension de 1981 ; la prose d'`affiliations.yaml` et un nom de
fonction. Déclaré : la borne basse de 16 ans, non portée.

**Ce qui bouge.** Trois témoins sur 966, scénarios 1, 3 et 5, de −0,11 % à
−0,13 %. `progressive_tranches_1990` : 2 332,56 → 2 285,14 points,
13 331,07 € → 13 313,82 € par an au départ.

**Vérifié.** `tests/test_unirs_non_cadres_avant_1962.py`, trois cas neufs
vus rouges ; `-m rapide`.

**Reste, au propriétaire.** La date du 1er avril 1982, supposée. Les années
de 1958 à 1961 d'avant 21 ans, non affiliées : rien aujourd'hui, quand les
textes de 1982 et de 1999 les valideraient peut-être à 75 % comme services
passés. La borne de 16 ans du régime unique.
