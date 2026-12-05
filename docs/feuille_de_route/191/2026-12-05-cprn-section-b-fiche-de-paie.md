# La section B des notaires sur la fiche de paie : la classe et les 115 % du compte

**Le défaut.** Le 5 décembre 2026, le moteur sert la section B
(`2026-12-05-cprn-section-b-servie.md`), mais la fiche de paie
(`remuneration.py`, `remuneration.js`) prenait la première classe de la
grille : la classe de base au notaire entré depuis 1983, que le décret
n° 83-519 range d'office en classe 1 jusqu'en 2013, et la classe 1 sans ses
115 % à l'assermenté depuis 2014.

**La correction.** `ClassesCotisation.classe_d_office` et
`majoration_des_entres` (et leurs jumeaux `classeDOffice`,
`majorationDesEntres`) lisent la règle sur une année d'entrée, et non sur une
carrière ; `majoration` passe par la seconde. La fiche prend pour premier
serment l'entrée dans le statut, `annee_entree`, que le site lui passe déjà,
et l'année même sans elle (le nouvel entrant). La classe des seules premières
années (Cipav, CAVEC) n'y joue toujours pas.

**Ce qui bouge, sur la fiche seule** (le compte ne change pas) : le débutant
de 2026 verse 3 209,88 € de section B au lieu de 2 791,20 € (plaquette de la
caisse) ; le notaire assermenté en 1990, en 2012, 1 944,40 € au lieu de
972,20 €. Le notaire assermenté avant 2014 garde 2 791,20 € en 2026.

**Les tests.** `test_cprn_section_b.py` : cinq cas, en Python et au site ;
`test_fiche_des_liberaux.py` : la fiche d'un revenu constant depuis 1960
reçoit l'entrée de 1960, et prélève ce que le compte reçoit, notaire compris.

**Reste**, inchangé : les deux questions du lot (le « peut » de juillet 2026,
la classe en 1983), les bornes des classes depuis 2014.
