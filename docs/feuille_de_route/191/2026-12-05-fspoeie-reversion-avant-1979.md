# Les ouvriers de l'État : la réversion d'avant 1979, par moitié avec l'ex-épouse

**La demande.** Lot du 4 décembre tranché par les sources, Q126 (règle 1).
Sur Opus 5.5, relue sur Fable 5.2. Seul chantier sur la réversion du régime.

**Fait.** Le décret n° 65-836, lu au Journal officiel du 2 octobre 1965
(p. 8749-8750, fac-similé du projet), article 19, II : « la pension est
divisée en parts égales entre la veuve et la femme divorcée » à son profit
exclusif, non remariée avant le décès. Le modèle donnait tout à la veuve. La
version `avant_1979` de `reversion_fspoeie` devient lue, bornée au
1er septembre 1967, avec `partage: parts_egales`, que `partDuSurvivant`
(`droit/reversion.js`) lit : une part égale à chaque conjoint admis. Test
d'abord (`test_le_fspoeie_partage_par_moitie_avec_l_ex_epouse_avant_1979`).

**Relecture.** Fable 5.2 a trouvé que l'article 19, II a été récrit par le
décret n° 67-726 du 23 août 1967 et touché par le décret n° 76-96 du
28 janvier 1976, que ni l'index JORF (titre seul) ni les fac-similés du projet
ne portent. D'où la version `partage_1967` (1967 à 1979), supposée, qui garde
la moitié, lecture retenue à Q126, fiabilité faible. Aussi corrigés : l'écart
du veuf (l'article 21 de 1965 le servait, infirme), la présomption du sexe.

**Ce qui bouge.** Ouvrier parti en 1960, pension de 20 000 €, mort en juin
1966, veuve épousée en 1956, ex-épouse (1925-1950) non remariée : la veuve
reçoit 5 000 € au lieu de 10 000 €, l'ex-épouse 5 000 €.

**Reste.** Les JO du 30 août 1967 et du 31 janvier 1976, à demander pour lire
les deux décrets ; puis borner ou corriger `partage_1967`.
