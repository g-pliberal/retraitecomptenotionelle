# L'allocation temporaire des contrôleurs aériens (ICNA) servie par le moteur, à côté de la pension civile

**Reprise, au 4 décembre 2026.** Le moteur sert l'allocation temporaire
complémentaire des contrôleurs aériens, à côté de leur pension civile, dans
une liste neuve du résultat : les prestations temporaires. Le simulateur la
dit désormais, dans une note sous les montants, comme l'avantage temporaire
des maîtres du privé (note `2026-12-04-prestations-temporaires-affichees.md`).
Restent deux étapes, une session chacune. D'abord le complément individuel
temporaire (fiche `atc_icna_complement_individuel`), à brancher sur la même
liste ; sa durée moyenne de retraite reste une présomption à déclarer.
Ensuite la place de ces prestations dans les montants perçus sur la vie, que
la page ne compte pas encore. Détail : cette note.

**La demande.** Le 3 décembre au soir, le chantier lourd que le propriétaire a
accepté pour la nuit : servir l'allocation et le complément des ICNA. Sur
Opus 5.5, relu sur Fable 5.2. Le RETREP des maîtres du privé, mené de front,
se branche sur le même mécanisme, que ce chantier écrit seul.

**Fait.** `moteur/js/droit/temporaire.js` : une prestation servie de la
radiation pendant une durée bornée, hors de `pension_annuelle`, en euros
courants de chaque mois, ses paliers et ses annuités ; `PRESTATIONS` en
tient la liste, et le RETREP s'y ajoute. Le scénario 1 et l'échéancier la
posent, le simulateur la dit quand elle existe, le pont la lit
(`PrestationTemporaire`). L'allocation lit sa version à la radiation, son
taux et l'indemnité au mois servi, dans la fiche neuve
`indemnite_speciale_qualification_icna` (vingt-quatre montants, de 1998 à
2026, tenus ensuite). Conditions : ICNA à la radiation, 50 puis 52 ans sur
demande, l'âge d'ouverture de 2011 à 2016 (pratique de la DGAC), quinze puis
dix-sept ans dans le corps.

**La relecture.** Sur Fable 5.2 : série, versions et taux justes. Corrigé :
l'ICNA parti du corps des années avant son départ était servi. Déclarés :
titularisation au 1er janvier de la première année ; condition d'âge sans
pension ouverte hors de la pratique ; arrondi au demi-centime montant, qui
place les cas 2 et 4 du dossier à + 0,24 et + 0,30 €.

**Chiffre.** Né en avril 1966, ICNA de 30 à 52 ans, radié en 2018 :
237 626,73 € sur treize ans (1 778,31 € par mois les deux premières), au
lieu de rien ; la pension civile ne bouge pas. L'exemple de la DGAC (radié
le 1er juillet 2015) : ses quatre périodes de taux, et 202 153,44 €.
Cinq témoins ICNA gagnent la liste ; aucune pension ne bouge.
