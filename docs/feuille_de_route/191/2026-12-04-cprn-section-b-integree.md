# Action 191 — la section B des notaires entre dans le dépôt (4 décembre 2026)

La préparation du 24 novembre (`2026-11-24-cprn-section-b.md`) entre, sans
toucher au moteur : la fiche `cprn_section_b_classes` (état `manquante`), les
montants de la classe 1 et le point B (`regimes/cprn_section_b_parametres.csv`),
les coefficients d'âge (`legislation/cprn_coefficients_d_age_par_version.csv`),
et `tests/test_cprn_section_b.py`, 24 tests vus en erreur sans les données,
verts avec elles.

- **La fiche.** La condition de la version de 1977 (la question ouverte du
  passage en classe 1 en 1983) était hors de `contenu` : remise à sa place,
  comme dans les autres versions ; le contrat des fiches l'accepte.
- **Les quatre exemples officiels** entrent dans `exemples_officiels.yaml` en
  écart connu. L'oracle apprend trois grandeurs (`cotisation_section_b`,
  `classes_section_b`, `point_section_b`) qu'il ne mesure que si le moteur
  crédite des points sous un code de section B ; il n'en crédite aucun, d'où
  l'écart. Le jour où le moteur la porte, l'oracle le dit et réclame la mesure.
  La CPRN rejoint les éditeurs admis.
- **Le décret du montant de 2026** reste absent de l'index JORF à jour au
  4 décembre 2026 : le n° 2025-1076 ne fixe pour 2026 que les médecins, les
  dentistes et les auxiliaires médicaux (article 14) ; le n° 2026-418 et
  l'arrêté du 10 juillet 2026 n'écrivent pas de montant. La ligne de 2026 garde
  les 2 791,20 € que la caisse appelle.

Aucun résultat ne bouge : la fiche n'est pas lue par le moteur. Reste l'étape
qui suit, au moteur : la section B servie (seconde tranche ou code à part), le
point C dans `valeurs_point.csv`, l'assiette N-4 à N-2 de la section C, puis
les réformes de 2013 et 2026 dans `reformes.yaml`. Elle change le scénario 1 :
Opus pour l'écrire, Fable pour la relire.
