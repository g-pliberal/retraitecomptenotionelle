# Le minimum opposé à l'année cotisée au revenu nul

**Le 4 décembre 2026, ce qui est fait.** L'artisan ou le commerçant qui
déclare 0 € une année d'activité cotise sur l'assiette minimale, à la base
comme à la complémentaire, au lieu de ne cotiser sur rien. Candidat déclaré
par la relecture R-D2, écart A3 du recensement du jour.

1. *Le droit.* Ni le décret n° 73-76 (article 2), ni D. 633-2 pour la base
   (LEGIARTI000006737879 : « le montant de la cotisation annuelle ne peut être
   inférieur à » celle de 200 heures du Smic ; LEGIARTI000041966730 : « ne
   peut être calculée sur une assiette inférieure à 11,5 % » du plafond), ni
   le décret n° 78-351 (article 3, I), D. 635-4 et D. 635-2 pour la
   complémentaire n'exceptent l'année au revenu nul. Relu dans l'index LEGI.
2. *Le code.* Colonne `revenu_nul` de
   `legislation/assiette_minimale_independants.csv` : oui pour l'artisan et le
   commerçant, non pour le libéral et Mayotte, non relus (D. 642-4 porte la
   même formule ; écart déclaré dans la fiche `assiette_minimale_independants`,
   au chantier des libéraux). `ligneAnnuelle` l'applique, sauf sur le relevé
   qui porte zéro trimestre à l'année ; le getter `cotise` (JS et Python)
   tient pour cotisée la ligne au revenu nul qui porte un minimum.
   L'exonération d'outre-mer couvre le revenu nul (L. 756-3 « ne dépasse
   pas », D. 756-7 « égal ou inférieur »).
3. *L'exemple.* L'artisane née en 1955, 15 000 € par an de 1985 à 2014, 0 €
   en 2015, partie à 62 ans : 7 376,87 € de pension par an avant, 7 472,83 €
   après (+88,49 € à la base pour deux trimestres de plus, 7,70 % du plafond ;
   +7,47 € au RCI, 5,25 % du plafond). Aucun des 988 témoins ne bouge.
4. *La relecture* (Fable 5.2, high) : texte et borne confirmés ; retenus, le
   relevé à zéro trimestre (corrigé, testé), les mots de la fiche d'outre-mer,
   le forfait de début que l'année à 0 € reçoit au RCO (dit dans la fiche,
   conforme à D. 635-4). Reste : le compte notionnel ne porte toujours pas de
   cotisation de base pour cette année (écart déjà déclaré, qui s'élargit).

Tests : `tests/test_independants.py::test_le_minimum_s_oppose_a_l_annee_cotisee_au_revenu_nul`,
`tests/test_outre_mer.py::test_l_annee_exoneree_n_ouvre_aucun_droit`.
