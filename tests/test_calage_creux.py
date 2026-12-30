"""Le calage des masses de la page Coût doit garder les arrondis du calcul dense."""

import pytest

from retraite_notionnelle import cout
from retraite_notionnelle.cout import PASSES_CALAGE, TOLERANCE_CALAGE
from retraite_notionnelle.somme import somme_ordonnee


def _calage_dense(masses, cibles, depart):
    """Calcul de référence, en parcourant toutes les cases à chaque passe."""
    servis = [g for g in cibles if cibles[g] > 0.0 and any(m[g] > 0.0 for m in masses.values())]
    coefficients = {code: depart.get(code, 1.0) for code in masses}
    totaux = {code: somme_ordonnee(m[g] for g in servis) for code, m in masses.items()}
    cible = somme_ordonnee(cibles[g] for g in servis)
    for _ in range(PASSES_CALAGE):
        montants = {g: somme_ordonnee(coefficients[code] * m[g] for code, m in masses.items())
                    for g in servis}
        total = somme_ordonnee(montants.values())
        corrections = {g: (cibles[g] / cible) / (montants[g] / total) for g in servis}
        if all(abs(c - 1.0) < TOLERANCE_CALAGE for c in corrections.values()):
            break
        for code, m in masses.items():
            if totaux[code] > 0.0:
                coefficients[code] *= somme_ordonnee(
                    m[g] * corrections[g] for g in servis) / totaux[code]
    return coefficients


def _bits(valeurs):
    return [(code, valeur.hex()) for code, valeur in valeurs.items()]


@pytest.mark.parametrize("depart", [{}, {"cadre": 0.87, "mixte": 1.37, "sans_pension": 0.91}])
@pytest.mark.parametrize("cibles", [
    {"prive": 47.1, "etat": 12.2, "complementaires": 31.7, "absent": 9.0},
    {"etat": 16.1, "complementaires": 0.0, "prive": 42.6},
    {"absent": 1.0},
])
def test_calage_identique_au_bit_pres(cibles, depart):
    # L'ordre des cibles diffère de celui des colonnes. Une ligne vide conserve
    # son coefficient, y compris si aucun groupe demandé n'est servi.
    groupes = ("complementaires", "prive", "etat", "absent")
    masses = {code: dict(zip(groupes, ligne)) for code, ligne in {
        "employe": (32.4, 74.2, 0.0, 0.0),
        "cadre": (94.1, 53.1, 0.0, 0.0),
        "agent": (0.0, 0.0, 21.3, 0.0),
        "mixte": (0.73, 1.25, 4.9, 0.0),
        "sans_pension": (0.0, 0.0, 0.0, 0.0),
    }.items()}
    reference = _calage_dense(masses, cibles, depart)
    calcules = cout._caler(masses, cibles, depart)
    assert _bits(calcules) == _bits(reference)


if __name__ == "__main__":
    # python tests/test_calage_creux.py — la collecte et les contrôles ne sont pas chronométrés.
    from statistics import median
    from time import process_time_ns
    from unittest.mock import patch

    from retraite_notionnelle import Parametres, facteurs_depense

    matrices = []
    creux = cout._caler

    def collecter(masses, cibles, depart):
        matrices.append((masses, cibles, depart))
        dense = _calage_dense(masses, cibles, depart)
        assert _bits(creux(masses, cibles, depart)) == _bits(dense)
        return dense

    def poids_annuels():
        _, _, poids = facteurs_depense.grille_ponderee(Parametres())
        return [_bits(poids(annee)) for annee in range(1990, 2071)]

    with patch.object(cout, "_caler", collecter):
        reference = poids_annuels()
    assert poids_annuels() == reference
    assert len(matrices) == len(reference) == 81
    print(f"{len(matrices)} matrices, {sum(len(m) for m, _, _ in matrices)} coefficients "
          f"et {sum(map(len, reference))} poids identiques au bit près.")

    durees = {_calage_dense: [], creux: []}
    for passage in range(12):
        for calcul in (reversed(durees) if passage % 2 else durees):
            debut = process_time_ns()
            for arguments in matrices:
                calcul(*arguments)
            durees[calcul].append((process_time_ns() - debut) / 1e6)
    avant, apres = map(median, durees.values())
    print(f"Temps CPU médian sur 12 passages par version, dense {avant:.3f} ms, "
          f"creux {apres:.3f} ms, accélération ×{avant / apres:.2f}.")
