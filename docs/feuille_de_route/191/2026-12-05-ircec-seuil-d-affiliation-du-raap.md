# L'IRCEC : le seuil d'affiliation de 900 SMIC horaires du RAAP

**La demande.** Le cas 1 du dossier de l'IRCEC (passage de relais du
5 décembre) : règle 1, sans décision du propriétaire. Sur Opus 5.5, relu sur
Fable 5.2. Le versement unique des petites pensions (cas 2 et 3) suit, dans
une autre session.

**Le texte.** Décret n° 62-420, article 2, I, rédaction du décret
n° 2015-1877 (LEGIARTI000031832007, 1er janvier 2016) : « Seules sont tenues
de cotiser les personnes […] qui, au cours de la dernière année civile, ont
tiré de leur activité un revenu […] d'un montant au moins égal à 900 fois la
valeur horaire brute du salaire minimum de croissance en vigueur le 1er
janvier de l'année civile considérée. » Guides de l'IRCEC : 9 135 € sur les
revenus de 2020, 10 692 € sur ceux de 2025.

**Fait.** Un champ `seuil_d_affiliation_smic` (schéma, chargeur, paquet,
axes), à 900 sur les périodes depuis 2016 de `ircec_raap` et
`ircec_raap_taux_amenage` ; `sousLeSeuilDAffiliation`
(`moteur/js/droit/acquerir.js`), au droit et au compte notionnel : sous le
seuil, ni cotisation ni points ; au-dessus, tout le revenu cotise. Le revenu
comparé est celui de toute l'année artistique : les lignes de tous les
statuts dont le régime a le barème du RAAP (la relecture l'a relevé). Fiche
neuve `raap_seuil_d_affiliation`, approchée sur la dernière année tronquée.
Tests : fin de `tests/test_ircec_auteurs.py`.

**Ce qui bouge.** Né en 1994, au cinquième du salaire moyen de 22 à 64 ans :
RAAP de 5 407 € par an à rien. Une année à 10 600 € en 2025 ne cotise plus
(848 € avant). Témoins d'auteurs : quelques dizaines d'euros de moins
(artiste-auteur, RAAP 13 057 → 13 009 €), leurs premières années sous le
seuil.

**Reste.** La cotisation volontaire sous le seuil (règlement, article 22)
n'est pas présumée ; l'exonération d'avant 2016 n'est pas lue. Ensuite : les
minima de points (`versement_unique_ircec`), cas 2 et 3 du relais.
