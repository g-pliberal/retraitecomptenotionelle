# L'invalide exonéré de la complémentaire des artisans et des commerçants

**Le 4 décembre 2026, ce qui est fait.** Depuis 2013, l'activité qu'un
artisan ou un commerçant invalide cumule avec sa pension d'invalidité du
régime des indépendants n'achète aucun point du RCI. Candidat déclaré par la
relecture R-D2, écart A2 du recensement du jour.

1. *Le droit.* D. 635-2, rédactions de 2013 à 2020 (LEGIARTI000025263548
   et suivants) : « l'assuré titulaire d'une pension d'invalidité dans les
   régimes institués par l'article L. 635-5 est exonéré du paiement de toute
   cotisation d'assurance vieillesse complémentaire » ; depuis le 25 mai 2020,
   « dans le régime institués par l'article L. 632-1 » (LEGIARTI000041966510).
   Relu dans l'index LEGI.
2. *Le code.* Interrupteur `invalide_exonere` (schéma, `axes.py`, chargeur,
   paquet), posé aux quatre lignes de cotisation de `rci.yaml` et déclaré par
   la fiche `assiette_rco_independants` ; `acquerir` (moteur/js/droit) saute,
   pour ce régime, toute ligne cotisée d'une année qu'il sert en invalidité.
   Le règlement du RCI, article 2 (LEGIARTI000054891719), ne crédite à
   l'invalide que ses points d'invalidité. Le salarié invalide servi par le
   régime général garde ses points du RCI (testé).
3. *L'exemple.* L'artisan né en 1962, invalide de 2016 à 2023, qui tient un
   commerce à la moitié du salaire moyen, parti à 62 ans : 2 413,11 € de
   pension du RCI par an avant, 1 644,84 € après, ceux de l'invalide qui ne
   travaille pas. Test : `tests/test_independants.py`,
   `test_l_invalide_qui_travaille_ne_cotise_pas_au_rci_depuis_2013`.
4. *La relecture* (Fable 5.2, high) : le filtre sur la seule ligne cumulée
   laissait passer un relevé et une carrière prolongée, élargi à toute ligne
   cotisée ; le cas du salarié invalide ajouté. *Laissé*, déclaré à la fiche :
   l'année où la pension commence ou finit, exonérée entière ; le forfait du
   micro-entrepreneur invalide ; le compte notionnel, qui cotise encore.
