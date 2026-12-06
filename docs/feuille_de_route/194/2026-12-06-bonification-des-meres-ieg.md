# Action 194 : la bonification des mères IEG avant 2008, au texte et à la circulaire de 1981

L'écart relevé par `2026-12-06-textes-des-regles-presumees.md` est vérifié et
corrigé (règle 1). Aucun autre chantier ne touchait les IEG (règle 2).

## Ce que disent les sources

- L'annexe 3 de 1946, article 3, § 1, seule rédaction de l'index LEGI
  jusqu'au 30 juin 2008 : « Les agents mères de famille ayant eu trois
  enfants bénéficieront d'une bonification d'âge et de service d'une année par
  enfant. »
- Le statut annoté publié par les CMCAS, à jour au 9 juin 2007, note 57 sous
  cette phrase : « Bonification d'une année pour chaque enfant né avant la
  cessation d'activité (N. 81-35 du 27 octobre 1981 : trois ans pour deux
  enfants). » L'extrait est au dossier du projet,
  `architecture/ieg-bonification-des-meres/`.
- La délibération HALDE n° 2006-306 confirme la pratique de la caisse : la
  « bonification d'ancienneté d'un an par enfant réservée aux seuls agents
  féminins ».

## Ce qui change

La version `avant_juillet_2008` de `enfants_ieg`, qui donnait à toute mère un
an par enfant, doublé pour le second de deux, à toute date et même pour
l'enfant né après le départ des IEG, devient deux versions :

- `texte_de_1946`, pensions effectives avant le 27 octobre 1981 : un an par
  enfant à la mère de trois enfants au moins, sans doublement (`lue`) ;
- `circulaire_de_1981`, du 27 octobre 1981 au 30 juin 2008 : un an par enfant
  né avant la cessation d'activité, trois ans pour deux (`supposee`).

Exemples, scénario 1 :

- Née en 1918, au régime général de 20 à 25 ans puis aux IEG, deux enfants,
  pension servie en février 1973 : 108/150 au lieu de 120/150, 2 233 € par an
  au lieu de 2 481 € à la date d'effet.
- Née en 1945, aux IEG de 22 à 38 ans, enfants nés en 1970 et 1986, partie à
  60 ans en 2005 : le cadet passe au régime général. IEG 8 510 € au lieu de
  9 511 €, régime général 9 001 € au lieu de 8 309 €, soit 309 € de moins par
  an.

## Incertitudes, notées dans la fiche

La circulaire N. 81-35 n'a pas été lue : sa date d'effet est prêtée à la date
d'effet de la pension, et l'extension aux mères d'un ou deux enfants lui est
attribuée, bien que la note ne la date pas. Une décision plus ancienne a pu
l'étendre avant 1981. Le § 2 (« l'agent mère de famille bénéficie des
bonifications ») ouvrirait aussi, à la lettre, la bonification à toute mère
partie avec une pension proportionnelle avant 1981 ; le modèle suit le § 1.
La mère de trois enfants dont deux nés avant le départ reçoit 4 + 4 : la
fratrie compte les trois, quand la note pourrait se lire 4 + 8. Relu sur
Fable 5.2 : lecture tenue, ces écarts inscrits aux approximations de la fiche.

Tests : `tests/test_priorite_enfants.py`, les deux tests `les_ieg_avant_1981`
et `les_ieg_de_1981_a_2008`.
