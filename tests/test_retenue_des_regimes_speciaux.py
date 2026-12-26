"""La retenue des agents de six régimes spéciaux, aux décrets qui la fixent.

Les fiches portaient presque toutes un taux unique pendant des décennies (10,85 % à la SNCF, à
l'Opéra et à la Comédie-Française, 12,29 % à la RATP et à l'énergie, 8,05 % aux
mines), quand des décrets la font monter année par année. Le taux d'une année est
celui du 1er janvier, comme à la fonction publique : 7,7 % au 1er août 1986 commande
1987, 7,85 % au 1er février 1991 commande 1992. Action 193.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.regimes import CatalogueRegimes

#: Les marches communes : 7 % au 1er janvier 1984, 7,7 % au 1er août 1986, 7,9 % au
#: 1er juillet 1987, 8,9 % au 1er janvier 1989, 7,85 % au 1er février 1991.
#: SNCF : décrets n° 84-34, 86-872, 87-461, 88-768, 88-1223, 91-225. Énergie : 84-63,
#: 86-874, 87-468, 88-792, 88-1221, 91-159. Opéra et Comédie-Française : 83-1195 et
#: 83-1192, 86-889 et 86-888, 87-471, 88-790, 88-1237, 91-159. Mines : 83-1199, 86-875,
#: 87-469, 88-796, 88-1233, 91-159. RATP : 91-226 (« de 8,9 % à 7,85 % »), le reste
#: déduit des autres.
MARCHES = {1983: 6.0, 1984: 7.0, 1986: 7.0, 1987: 7.7, 1988: 7.9, 1989: 8.9, 1991: 8.9,
           1992: 7.85, 2004: 7.85}

#: Décret n° 91-613, articles 6 et 7, rédactions de 1991, de 2014 et de 2015.
THEATRES = {**MARCHES, 1970: 6.0, 2013: 7.85, 2014: 8.00, 2015: 8.05, 2016: 8.10, 2017: 8.52,
            2018: 8.84, 2019: 9.16, 2020: 9.48, 2021: 9.75, 2022: 10.02, 2023: 10.29,
            2024: 10.56, 2025: 10.83, 2026: 11.10, 2030: 11.10}

TAUX = {
    # Institut d'histoire sociale des cheminots, cahier n° 42, p. 7 (5 % en 1911) et
    # p. 21 (6 % au 1er janvier 1947, 7 % au 1er janvier 1984) ; décret n° 2007-1056,
    # article 2, VI, rédactions de 2007, de 2014 et de 2015.
    "sncf": {**MARCHES, 1935: 5.0, 1946: 5.0, 1947: 6.0, 2013: 7.85, 2014: 8.05, 2015: 8.15,
             2016: 8.20, 2017: 8.52, 2018: 8.79, 2019: 9.06, 2020: 9.33, 2021: 9.60,
             2022: 9.87, 2023: 10.14, 2024: 10.41, 2025: 10.68, 2026: 10.95, 2030: 10.95},
    # Décret n° 2005-1638, articles 1er et 2 (« périodes postérieures au 31 décembre
    # 2005 ») ; décret n° 2005-1637, article 2, depuis 2026.
    "ratp": {**MARCHES, 2005: 7.85, 2006: 12.0, 2013: 12.0, 2014: 12.20, 2015: 12.30,
             2016: 12.35, 2017: 12.50, 2018: 12.55, 2019: 12.95, 2026: 12.95},
    # Décret n° 2005-278, article 11, VI (12 %) ; décret n° 2006-110, article 1er, du
    # 31 janvier 2006, qui ne commande donc que 2007.
    "ieg": {**MARCHES, 1950: 6.0, 2005: 12.0, 2006: 12.0, 2007: 12.13, 2013: 12.13,
            2014: 12.33, 2015: 12.43, 2016: 12.48, 2017: 12.63, 2018: 12.68, 2019: 12.73,
            2020: 12.78, 2026: 12.78},
    "opera_de_paris": THEATRES,
    "comedie_francaise": THEATRES,
    # Décret n° 46-2769, article 52, puis article 90 : 7,85 % depuis 1991.
    "mines": {**MARCHES, 1975: 6.0, 2001: 7.85, 2012: 7.85, 2018: 7.85, 2026: 7.85},
}


@pytest.mark.parametrize("regime, annee, taux", [
    (regime, annee, taux) for regime, marches in TAUX.items()
    for annee, taux in sorted(marches.items())])
def test_la_retenue_de_l_agent_est_celle_du_decret_au_1er_janvier(regime, annee, taux):
    periodes = CatalogueRegimes(RACINE_DONNEES)[regime].de_l_annee(annee)
    assert {round(100.0 * p.taux_cotisation_retraite, 4) for p in periodes} == {taux}
    assert {p.perimetre_taux for p in periodes} == {"agent_seul"}
