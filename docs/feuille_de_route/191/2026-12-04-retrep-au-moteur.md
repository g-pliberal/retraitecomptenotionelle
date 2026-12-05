# Le RETREP au moteur : l'avantage temporaire des maîtres du privé, servi

**La demande.** Le 3 décembre au soir, le propriétaire accepte le chantier lourd :
faire lire au moteur la fiche `retrep_avantages_temporaires`, intégrée le
matin (`191/2026-12-03-retrep-integre.md`), qui ne changeait aucun calcul.
Sur Opus 5.5, relu sur Fable 5.2. Seul chantier sur le régime ; la
prestation temporaire est celle que le chantier des contrôleurs aériens a
posée la même nuit (`moteur/js/droit/temporaire.js`), à laquelle le RETREP
s'ajoute.

**Fait.** `moteur/js/droit/retrep.js` : le maître « à soixante ans », sous
contrat au départ (R. 914-120), avec quinze ans de services, à l'âge de sa
version, touche l'avantage tant qu'il n'a pas le taux plein. Son montant :
la liquidation du régime général et des complémentaires sans décote ni
coefficient d'anticipation (articles 5 et 8 du décret n° 80-7, R. 914-124),
proratisée sur 160 trimestres en 2005-2006. Depuis le 29 juillet 2006, la
minoration de l'enseignant public né la même année, sur sa durée à lui
(article 66 de la loi n° 2003-775), et la fin à la décote du régime général
la plus proche, la plus faible à égalité (R. 914-127). `departs.js` reporte
le régime général et ses complémentaires à cette fin (motif
`avantage_temporaire`). La fiche gagne `minoration` dans ses versions de 2006
à 2023 et passe `approchee` ; le paquet la porte.

**La relecture.** Fable 5.2 a trouvé trois erreurs, corrigées et testées :
l'égalité tranchée à l'envers, la durée du régime général prise pour celle
du public, le contrat en cours non exigé.

**Ce qui bouge.** Cas A, née en 1935, partie à 60 ans en 1995 : 6 932 € par
an à vie avec la décote ; désormais 12 174 € par an jusqu'en février 2000,
puis la pension au taux plein (12 933 € de 2000). Cas B, née en 1949, partie
en 2009 : 10 902 € ; désormais 14 892 € (minoré de 4,5 %) jusqu'en avril
2013, puis le régime général à 47,375 %. Cas D : rien. Aucun témoin ne bouge.

**Reste, à une étape suivante.** L'échelle des instituteurs et ses âges
anticipés (cas C ; un champ de saisie), les dispenses d'âge, la majoration
pour enfants de R. 914-124, la réversion de 1981 à 2006, la durée réduite
aux seuls services d'une carrière mêlée, la revalorisation de l'avantage en
cours de service (servi aux euros de son départ), et les lettres
ministérielles qui neutralisent la pension servie ensuite. Au propriétaire :
le régime additionnel part-il avec l'avantage, comme Fable le croit de
mémoire du décret n° 2005-1233, ou avec le régime général, comme le modèle
le sert ; et la pratique de la caisse (160 trimestres, réversion).
