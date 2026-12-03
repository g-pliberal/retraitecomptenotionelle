"""Les carrières tirées au hasard ne se redistribuent pas quand un statut naît.

Deux témoins rejouent le portage sur des carrières tirées à graine fixe
(``tests/test_web.py``, ``tests/test_cumul_activites.py``). Le statut s'y
tirait par ``random.choice`` dans la liste des statuts : qu'un statut s'ajoute,
et tous les tirages suivants changeaient. Chaque intégration de régime
déplaçait donc ces deux témoins entiers, et deux intégrations menées de front
s'y heurtaient à coup sûr (étude du 3 décembre 2026, « Faire avancer trois
fiches de front »). Le statut se tire désormais par hachage de rendez-vous :
chaque place garde son statut, sauf là où le nouveau l'emporte, soit une place
sur autant qu'il y a de statuts. Et chaque carrière a son propre tirage, figé à
part au témoin des valeurs.
"""
from __future__ import annotations

from outils_tirage import choisir


STATUTS = [f"statut_{n:02d}" for n in range(80)]


def test_le_tirage_d_un_statut_ne_change_qu_ou_le_nouveau_l_emporte():
    avant = [choisir(20260828, place, parmi=STATUTS) for place in range(1000)]
    apres = [choisir(20260828, place, parmi=[*STATUTS, "statut_neuf"]) for place in range(1000)]
    changes = [(a, b) for a, b in zip(avant, apres) if a != b]
    assert all(b == "statut_neuf" for _, b in changes)
    assert 0 < len(changes) <= 30  # environ 1000 / 81


def test_le_tirage_ne_depend_pas_de_l_ordre_des_statuts():
    assert ([choisir(1, place, parmi=STATUTS) for place in range(50)]
            == [choisir(1, place, parmi=STATUTS[::-1]) for place in range(50)])


def test_le_tirage_couvre_les_statuts():
    tires = {choisir(7, place, parmi=STATUTS) for place in range(2000)}
    assert tires == set(STATUTS)


def test_un_statut_de_plus_ne_change_que_peu_de_carrieres_tirees():
    from test_cumul_activites import _parcours_tires_au_hasard
    from test_web import _requetes_au_hasard

    statuts = sorted(_statuts_du_paquet())
    for tirer, graine, nombre in ((_requetes_au_hasard, None, 60),
                                  (_parcours_tires_au_hasard, 20260922, 40)):
        arguments = () if graine is None else (graine, nombre)
        avant = tirer(*arguments, statuts=statuts)
        apres = tirer(*arguments, statuts=[*statuts, "statut_neuf"])
        assert len(avant) == len(apres) == nombre
        changees = sum(a != b for a, b in zip(avant, apres))
        assert changees <= nombre // 5, (tirer.__name__, changees)


def _statuts_du_paquet() -> list[str]:
    import json
    from pathlib import Path

    paquet = Path(__file__).resolve().parents[1] / "moteur" / "donnees.json"
    return list(json.loads(paquet.read_text(encoding="utf-8"))["affiliations"])
