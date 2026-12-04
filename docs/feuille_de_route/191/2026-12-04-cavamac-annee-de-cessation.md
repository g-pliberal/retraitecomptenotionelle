# La CAVAMAC cotise entière l'année où l'agent cesse, depuis juillet 2011

**La demande.** Deuxième étape du moteur de la CAVAMAC après son intégration
(`2026-12-04-cavamac-integree.md`, `2026-12-04-cavamac-cumul-de-2016.md`) :
une règle sûre au texte, indépendante des choix D1 à D4, corrigée sous la
règle 1 du projet. Sur Opus 5.5, relue sur Fable 5.2 ; aucun autre chantier
sur la CAVAMAC.

**Le texte.** Statuts de 2011, article 6 (JORFARTI000024270173), en vigueur le
1er juillet 2011 (JORFARTI000024270156) : « En cas de cessation de l'activité
d'agent général d'assurance, la cotisation de l'exercice civile de cessation
est due intégralement jusqu'au 31 décembre de l'année de cessation ». Repris
mot pour mot par les statuts généraux, titre III, article 3, des textes de la
caisse à effet du 1er juillet 2026, où l'invalidité-décès est au contraire
« réduite au prorata ». Les points suivent la cotisation versée (article 10) ;
la cotisation facultative de l'article 9 s'ajoute « à la cotisation normale de
l'exercice ».

**Fait.** Champ `cotisation_entiere_l_annee_de_cessation` (schéma, lecteur,
paquet) ; périodes de la fiche depuis 2011, la période 2004-2011 coupée au
1er janvier 2011. `partDeLExercice` (`moteur/js/droit/acquerir.js`), lue par
les points et par le compte : une ligne incomplète précédée d'une ligne du
même statut l'année d'avant, et suivie d'aucune l'année d'après, cessée en
juillet 2011 ou après, cotise l'année entière. Tests dans
`test_cavamac_au_texte.py` ; montants des cas de `test_sections_liberales.py`
refaits, coefficients inchangés.

**Ce qui bouge.** Cinq témoins d'agents généraux, en hausse (+0,3 % à +1,3 %
au scénario 1). Né en janvier 1955, salaire moyen, de 21 à 64 ans, parti en
février 2019 : 18 876,63 € deviennent 19 116,10 € par an.

**Reste.** Avant juillet 2011, prorata gardé (statuts non lus), quand la règle
d'âge y suppose les statuts de 2011 : au lot du propriétaire. Article 9 et
radiation du conjoint collaborateur non portés. Puis D1 à D3 (taux d'appel,
longue carrière, capital unique), au lot.
