# Les régimes des élus : l'allocation viagère du CESE, réduite de moitié depuis 2015

**Reprise, au 4 décembre 2026.** L'ancien membre du CESE qui n'a pas cinq
années de mandat reçoit désormais une allocation viagère, dont les annuités
de 2016 et suivantes comptent pour moitié. Reste une correction des élus,
une session : vérifier la réversion et la majoration du CESE (articles 18 et
19 : 10 % pour trois enfants, refusés à l'allocation ; réversion de 50 %,
plafonnée au demi-SMIC depuis le 16 novembre 2015), préparée dans les
fichiers du projet (`architecture/regimes-des-elus/`). Détail : cette note.

**Fait.** Règlement de la caisse au 1er janvier 2025, articles 7, c, 8 et
20. `cese_membres.yaml` : paramètre `allocation_viagere` de la dernière
période de liquidation (20 trimestres, 2016, 0,5), lu par
`annuitesAuTauxDeLeurAnnee` (`moteur/js/droit/liquider.js`), déclaré au
schéma, au chargeur et au paquet ; le `manque` dit la subvention
d'équilibre du Conseil (article 3) ; fiche de règle récrite. Tests :
`tests/test_regimes_des_elus.py`, quatre cas, vu rouge (2 560 € au lieu de
1 281 €). Relu sur Fable 5.2 : bon pour publication ; le cas du mandat à
cheval sur 2015 ajouté à sa demande.

**Limites.** Coupure à l'année civile : le mois et demi de fin 2015 compte
entier, et un mandat de cinq ans tout juste, commencé en cours d'année,
pourrait tomber en allocation. L'allocation garde la majoration pour
enfants, que l'article 18 lui refuse (étape suivante).

**Chiffre.** Membre de 2016 à 2018, né en janvier 1965, parti à 63 ans :
2 560 € par an avant, 1 280 € après. Aucun des 973 témoins ne bouge au
scénario 1.
