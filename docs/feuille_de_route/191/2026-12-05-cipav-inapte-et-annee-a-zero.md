# La Cipav et l'inapte ; la Cipav et l'ASV, l'année à 0 €

**La demande.** Deux points laissés aux approximations par les deux étapes
précédentes, lus au texte (règle 1). Sur Opus 5.5, relu sur Fable 5.2 ; aucun
autre chantier sur la Cipav ni sur l'ASV.

**L'inapte à la Cipav.** Les statuts approuvés par l'arrêté du 16 décembre
2021 (en vigueur le 1er janvier 2022) servent la retraite complémentaire sans
coefficient à l'inapte reconnu par la base. `inaptitude_au_travail.yaml`
porte `cipav_complementaire: "2022-01-01"` dans `inapte_declare_seul_depuis`.
Test : né en 1960, inapte à 62 ans et un mois en 2022, la Cipav garde le
rapport valide/inapte de sa base. Avant 2022, l'article 3.13 des statuts
reste à lire ; de septembre 2023 au 9 janvier 2024, le modèle sert la Cipav
trop tôt (approximation déclarée). Aucun cas témoin ne bouge.

**L'année à 0 €.** Le modèle suivait déjà le texte : l'ASV doit son forfait
(L. 645-2), sauf dispense demandée ; la Cipav, la classe A jusqu'en 2022,
puis rien, la cotisation étant proportionnelle sans minimum depuis 2023.
Deux tests de garde, `tests/test_cnavpl_cotisation_minimale.py`.

**Reste.** Le plafond de 2012 des points d'accouchement (date d'effet ou date
d'accouchement), au lot du propriétaire.
