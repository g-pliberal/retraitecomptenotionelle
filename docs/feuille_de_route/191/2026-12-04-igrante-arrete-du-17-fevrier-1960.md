# L'IGRANTE : l'arrêté du 17 février 1960 lu, sa table d'anticipation confirmée

**La demande.** Le 4 décembre, exploiter l'arrêté du 17 février 1960, qui règle
l'IGRANTE (décret n° 59-1569), au fac-similé du Journal officiel du 1er mars
1960 (fac-similés du projet). Le relevé des écarts le disait manquant ; il était
transcrit aux textes apportés depuis le 3 décembre, mais la fiche des
coefficients le disait encore « ni dans l'index LEGI ni lu ». Aucun autre
chantier ne touchait l'Ircantec, l'IPACTE ni l'IGRANTE.

**Ce que faisait le modèle.** La table de l'article 10 (0,43 à 55 ans … 0,78 à
60 … 0,96 à 64), présumée égale à celle de l'IPACTE de 1960 : le texte la
confirme mot pour mot, avec les mêmes exceptions (inapte entre 60 et 65 ans,
agent licencié entre 63 et 65). Une pension prise à 60 ans en 1965 avait déjà
0,78 : aucun chiffre ne bouge, aucun cas témoin.

**Fait.** La version `ipacte_et_igrante` de `coefficient_anticipation_ircantec`
passe de supposée à lue ; les fiches `igrante`, `igrante_tranche_2`,
`igrante_points` et `versement_unique_ircantec` citent l'arrêté au lieu de le
dire absent ou non lu. Deux tests dans
`tests/test_non_titulaires_avant_l_ircantec.py`.

**La relecture.** Sur Fable 5.2. Le versement unique sous 500 points
(article 22), écrit d'abord comme une version de `versement_unique_ircantec`,
est retiré avant l'envoi : le moteur compare le seuil pension par pension, quand
le texte compte « le nombre total des points » du participant, les deux
tranches de l'IGRANTE ensemble ; et la même pension, versée en capital en
février 1971, redevenait une rente en août, l'Ircantec ne comptant pas les
points repris. Corrigés aussi : la page de l'article 10, les passages restés à
« âge du successeur », les textes modificatifs à relire.

**Reste**, retouche du moteur : le versement unique de l'IGRANTE et de l'IPACTE,
sur le total des points (deux tranches, puis points repris après 1971) ; la
majoration pour enfants de l'article 21, que la fiche de l'Ircantec ne sert que
depuis 1971 ; les dix années de services (article 9) et le remboursement des
cotisations sans elles (article 23) ; l'entrée en jouissance au trimestre civil
(article 11) ; la valeur du point de 0,175 NF du premier semestre 1960
(article 24). À lire d'abord : le rectificatif du 3 août 1960 et les arrêtés du
30 septembre 1960, du 7 janvier 1963, du 11 décembre 1964 et du 12 janvier 1967,
qui modifient les articles 9 à 11, 21 à 23.
