# Les régimes des élus : la majoration pour enfants refusée à l'allocation du CESE

**Fait.** `liquider.js` : `enAllocationViagere`, tiré de
`annuitesAuTauxDeLeurAnnee`, marque la pension (`Pensions.allocationsViageres`,
champ `allocation_viagere` de l'étape) ; `completer.js` la passe, comme la
pension proportionnelle de 1948. Tests : deux cas dans
`tests/test_regimes_des_elus.py`, vu rouge (128 € de majoration servis).
Relu sur Fable 5.2 : code bon ; l'écart d'avant 2014 réécrit à sa demande.

**Limites.** Avant 2014, la fiche de régime ne porte pas l'allocation : le
mandat court y reste une pension normale, majorée (197 € sur 1 971 € pour un
membre de 2001 à 2003 parti en 2008). La réversion, ligne « non portée ».

**Chiffre.** Membre de 2016 à 2018, né en janvier 1965, trois enfants, parti
à 63 ans : 1 408 € par an avant, 1 280 € après.
