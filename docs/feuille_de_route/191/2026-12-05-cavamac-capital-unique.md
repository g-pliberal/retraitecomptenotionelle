# La CAVAMAC : le capital unique sous 1 500 points (D3)

**La demande.** L'étape D3 du moteur de la CAVAMAC, après la part statutaire
(`2026-12-05-cavamac-part-statutaire.md`), avec la recommandation Q19 du lot
du 4 décembre retenue le 5 décembre (dossier du projet
`architecture/lot-du-4-decembre-par-les-sources/LISEZ-MOI.md`, la liste des
questions aux caisses ; Q19 n'a pas d'autre définition au dépôt) : le seuil se
compte sans la majoration de 10 % pour trois enfants. Sur Opus 5.5, relu sur
Fable 5.2 ; aucun autre chantier sur la CAVAMAC (règle 2).

**Le texte.** « Lorsqu'à la cessation de son activité un adhérent est
titulaire de moins de 1 500 points […], la caisse lui verse en une seule fois
un capital égal à dix-huit fois le montant annuel de la pension […]
correspondant au nombre de points de retraite acquis », « au plus tôt » à
l'âge du taux plein (statuts de 2011, article 21, en vigueur le 1er juillet
2011 ; règlement de 2026, article 10).

**Fait.** Fiche neuve `capital_unique_cavamac` : rien avant juillet 2011
(remboursement de 2001 non lu, version supposée) ; depuis, 1 500 points,
18 annuités. Branche de `verserEnCapital` (`completer.js`) : la CAVAMAC,
servie au rendement, n'a pas de compte de points ; ils sont la pension sans
son coefficient (article 16), par la valeur de service de la date d'effet. Le
capital est 18 fois la pension sans coefficient ni majoration pour enfants.
Tests : fin de `test_cavamac_au_texte.py`.

**Ce qui bouge.** Né en 1959, agent de 40 à 42 ans au demi-salaire moyen,
parti à 67 ans en 2026 : 143,30 € par an (347,57 points) deviennent un
capital de 2 579,48 € ; parti à 62 ans, 92,97 € minorés deviennent
2 231,18 € (18 × 123,95). Aucun témoin ne bouge (aucune CAVAMAC sous le
seuil).

**La relecture** a demandé, et la session fait : deux tests (le seuil sans la
majoration, la prorogation), la prose de la fiche et du régime, la fiche de
la réversion, une tolérance au seuil.

**Reste.** Le capital daté de l'âge du taux plein, et rien servi avant ; la
réversion après le capital (`rien_apres_un_capital` de `reversion_cavamac`) ;
le capital au conjoint survivant ; D2 et Q25, sessions suivantes.
