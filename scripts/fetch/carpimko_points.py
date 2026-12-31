#!/usr/bin/env python3
"""Le prix d'achat et la valeur de service du point de la complémentaire de la
CARPIMKO (infirmiers, kinésithérapeutes, pédicures, orthophonistes,
orthoptistes), saisis depuis les décrets annuels, la caisse et la CNAVPL.

    python scripts/fetch/carpimko_points.py

Rien n'est téléchargé. Le règlement du régime (arrêté du 10 juillet 2026,
annexe, III, article 1er, JORFARTI000054435915) compte des points : quatre par
an de 1956 à 1967, six en 1968, huit de 1969 à 1995 ; de 1996 à 2025, huit au
titre de la cotisation forfaitaire et vingt-deux au plus au titre de la
proportionnelle ; depuis 2026, la cotisation divisée par le coût d'acquisition
du point. « La retraite complémentaire est égale au produit de la valeur du
point par le nombre total de points acquis » (article 8). Jusqu'au 31 décembre
2026, le moteur portait toutes les cotisations aux prix de l'année du départ et
les servait au rendement de cette seule année, 5,49 % en 2026, quand la caisse
en a servi 23,07 % en 2000.

LE PRIX D'ACHAT (``salaire_reference``), sans taux d'appel : la cotisation
forfaitaire du décret de l'année divisée par les points qu'elle ouvre, « le coût
d'acquisition d'un point de retraite, attribué au titre de la cotisation
forfaitaire » (décret n° 84-143, article 2, LEGIARTI000026885148), auquel la
proportionnelle achète les siens. Le décret de chaque année le vérifie : 3 % de
l'assiette entière, du seuil au plafond, y font vingt-deux points, de 1996 à
2025. Les décrets : 1980 (n° 80-406, JO du 11 juin 1980, p. 1435), 1981
(n° 81-830, JO du 9 septembre 1981), 1983 (n° 83-601, JO du 8 juillet 1983,
p. 2102) et 1989 (n° 89-313, JO du 17 mai 1989, p. 6207), lus au fac-similé ;
1984 à 2001 dans l'index LEGI (n° 84-444, 85-1089, 86-1022, 87-296, 88-94,
90-311, 92-326, 93-646, celui du 6 juillet 1994, 95-517, 96-1003, 97-830,
98-599, 99-959, 2000-1082, 2001-1182), 1991 (n° 91-864) dans l'index JORF, sous
le titre d'un autre décret (JORFARTI000001183737) ; depuis 2002,
``jorf_cotisations_liberales.py``. Le coût de 2026, 391 €, n'est écrit que par
la calculette de la caisse (``moyenne``). Le décret de 1982 (n° 82-654, JO du
30 juillet 1982) n'est pas lu : son prix est interpolé, au taux constant. Avant
1980, les décrets des deux régimes de 1956 (n° 56-97 et 56-129) ne sont pas
lus : le prix de 1980 ramené sur les prix (``estimee``). La fiche porte ces
forfaits-là comme des multiples du prix : les points n'en dépendent pas.

LA VALEUR DE SERVICE, en vigueur au 31 décembre. De 2010 à 2025, la caisse,
« Evolution de la valeur du point de retraite du Régime Complémentaire depuis
2010 » (document lié à sa page « Calcul de ma retraite »), qui passe de 2015 à
2017 : 2016 garde 2015 (``moyenne``) ; 2026, la page elle-même ; la hausse du 1er juillet 2022, de 5,09 € à 5,10 € par
trimestre, est datée dans ``valeurs_service_datees.csv``. 2009 : 18 €, CNAVPL, « L'assurance
vieillesse des professions libérales », document n° 11 du Conseil d'orientation
des retraites, 8 avril 2009, annexe 5
(https://www.cor-retraites.fr/sites/default/files/2019-06/doc-1139.pdf). Le même
document écrit le rendement du régime, valeur de service sur prix d'achat :
« 23,07 % en 2000 », « 14,06 % » en 2009 (p. 16) ; la valeur de 2000 s'en
déduit (``moyenne``), et celles de 2001 à 2008 se lisent sur le graphique de la
même page, tracé en vecteurs, dont les six rendements imprimés calent l'échelle
au centième de point (``estimee``) ; en 2004, où le tracé donnerait une valeur en
baisse, elle est interpolée. 2005 a eu deux lectures : 16,68 € sur le tracé ;
16,17 € au rendement de « 17,02% en 2005 » qu'imprime un document du même Conseil
d'octobre 2005 (n° 3.9, note 5,
https://www.cor-retraites.fr/sites/default/files/2019-06/doc-576.pdf). Une autre
caisse, la CAVAMAC, les départage : elle imprime 28,8 % de hausse du point de la
CARPIMKO de 2005 à 2026 (« Rapport administratif et financier », mai 2026,
https://www.cavamac.fr/wp-content/uploads/2025/06/RAF-2026_Exercice-2025-1.pdf),
soit 21,48 / 1,288 = 16,68 €. Avant 2000, rien n'est publié : le moteur ramène la
valeur de 2000 par les prix, soit un rendement d'environ 30 % de 1986 à 1989,
que le même document dit « supérieur à 30 % à la fin des années 80 » : un minimum.

Saisi le 31 décembre 2026.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

REGIME = "carpimko_complementaire"
SORTIE = Path("data/brut/carpimko_points.json")
FRANC = 6.55957

#: La cotisation forfaitaire des décrets annuels : en francs, puis en euros.
FORFAITS_EN_FRANCS = {
    1980: 1_176, 1981: 1_328, 1983: 1_696, 1984: 1_800, 1985: 1_932, 1986: 2_020,
    1987: 2_068, 1988: 2_138, 1989: 2_208, 1990: 2_288, 1991: 2_376, 1992: 2_448,
    1993: 2_516, 1994: 2_616, 1995: 2_716, 1996: 2_820, 1997: 2_952, 1998: 3_120,
    1999: 3_312, 2000: 3_528, 2001: 3_792,
}
FORFAITS_EN_EUROS = {
    2002: 624, 2003: 680, 2004: 696, 2005: 760, 2006: 832, 2007: 912, 2008: 992,
    2009: 1_024, 2010: 1_104, 2011: 1_200, 2012: 1_296, 2013: 1_376, 2014: 1_392,
    2015: 1_400, 2016: 1_400, 2017: 1_456, 2018: 1_528, 2019: 1_624, 2020: 1_648,
    2021: 1_744, 2022: 1_840, 2023: 1_944, 2024: 2_176, 2025: 2_312,
}
#: Le coût d'acquisition que la calculette de la caisse applique en 2026.
PRIX_DE_LA_CALCULETTE = {2026: 391.0}
#: Prix ramené sur les prix depuis 1980, et interpolé en 1982, en euros.
PRIX_ESTIMES = {
    1956: 4.594022, 1957: 4.750907, 1958: 5.468009, 1959: 5.804183,
    1960: 6.005878, 1961: 6.207555, 1962: 6.498876, 1963: 6.812642,
    1964: 7.036709, 1965: 7.216005, 1966: 7.417692, 1967: 7.619379,
    1968: 7.955546, 1969: 8.470986, 1970: 8.919186, 1971: 9.412238,
    1972: 9.994856, 1973: 10.711987, 1974: 12.191098, 1975: 13.625381,
    1976: 14.947588, 1977: 16.336966, 1978: 17.815951, 1979: 19.743281,
    1982: 28.59875,
}
#: La valeur du point que publie la caisse, et 2009, que publie la CNAVPL.
SERVICE_PUBLIE = {
    2009: 18.0,
    2010: 18.08, 2011: 18.28, 2012: 18.68, 2013: 19.04, 2014: 19.24, 2015: 19.32,
    2017: 19.36, 2018: 19.60, 2019: 19.88, 2020: 20.16, 2021: 20.20,
    2022: 20.40, 2023: 20.64, 2024: 20.88, 2025: 21.28, 2026: 21.48,
}
#: Déduites : 2000, du rendement imprimé, 23,07 % de 3 528 F pour huit points ;
#: 2016, que la caisse ne liste pas entre 2015 et 2017, inchangée.
SERVICE_DEDUIT = {2000: 15.51, 2016: 19.32}
#: Lue sur le graphique des rendements de la CNAVPL ; 2004, interpolée.
SERVICE_DU_GRAPHIQUE = {
    2001: 15.65, 2002: 15.84, 2003: 16.12, 2004: 16.40, 2005: 16.68, 2006: 16.96,
    2007: 17.28, 2008: 17.48,
}


def points_du_forfait(annee: int) -> int:
    """Les points que la cotisation forfaitaire ouvre, règlement, article 1er."""
    if annee < 1968:
        return 4
    return 6 if annee == 1968 else 8


def series() -> dict[str, dict[str, float]]:
    """Niveau de fiabilité -> les valeurs, par clé de la table."""
    niveaux: dict[str, dict[str, float]] = {"haute": {}, "moyenne": {}, "estimee": {}}

    def porter(niveau: str, mesure: str, valeurs: dict[int, float]) -> None:
        for annee, valeur in valeurs.items():
            niveaux[niveau][f"{REGIME}|{annee}|{mesure}"] = round(valeur, 6)

    porter("haute", "salaire_reference", {
        annee: forfait / FRANC / points_du_forfait(annee)
        for annee, forfait in FORFAITS_EN_FRANCS.items()})
    porter("haute", "salaire_reference", {
        annee: forfait / points_du_forfait(annee)
        for annee, forfait in FORFAITS_EN_EUROS.items()})
    porter("haute", "valeur_service", SERVICE_PUBLIE)
    porter("moyenne", "salaire_reference", PRIX_DE_LA_CALCULETTE)
    porter("moyenne", "valeur_service", SERVICE_DEDUIT)
    porter("estimee", "salaire_reference", PRIX_ESTIMES)
    porter("estimee", "valeur_service", SERVICE_DU_GRAPHIQUE)
    return {niveau: dict(sorted(valeurs.items())) for niveau, valeurs in niveaux.items()}


def main() -> int:
    niveaux = series()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "règlement de la CARPIMKO, articles 1er et 8 ; décrets annuels des "
                      "cotisations ; valeur du point publiée par la caisse et par la CNAVPL",
            "saisi_le": date.today().isoformat(),
            **niveaux,
        }, ensure_ascii=False, indent=1, sort_keys=True),
        encoding="utf-8",
    )
    print(f"{SORTIE} : " + ", ".join(
        f"{len(valeurs)} au niveau {niveau}" for niveau, valeurs in niveaux.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
