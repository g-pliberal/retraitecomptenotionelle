"""Rapprocher les dépenses de retraite de la DREES et du COR de juin 2026.

    python scripts/diagnostic_perimetre.py

Seul le diagnostic de 2024 lit les cellules de la fiche 10 du panorama
DREES 2026. Le test du minimum vieillesse rapproche les comptes de la
protection sociale (CPS) des prises en charge du FSV publiées par la
Commission des comptes de la Sécurité sociale.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from retraite_notionnelle.config import RACINE_DONNEES, RACINE_PROJET
from retraite_notionnelle.donnees.depenses import SYSTEMES, DepensesRetraite
from retraite_notionnelle.donnees.equilibre import ComptesRetraite
from retraite_notionnelle.somme import somme_ordonnee

TEMOIN = RACINE_PROJET / "tests" / "temoins" / "drees_panorama_2026_solde.json"
ANNEE = 2024


def rapprochement(cps: DepensesRetraite, cor: ComptesRetraite) -> dict[str, float]:
    """Les deux découpages des CPS, puis le compte du COR, en M€ courants."""
    graphique = json.loads(TEMOIN.read_text(encoding="utf-8"))["valeurs"]["10_graphique_1"]

    def cellule(ligne):
        return graphique[ligne][str(ANNEE)]["valeur"]

    # AL5 à AL7 en millions d'euros et AL9 en milliards.
    prro = cellule("pensions")
    direct, derive = cellule("direct"), cellule("derive")
    if abs(prro - direct - derive) > 0.01:
        raise ValueError("Les droits directs et dérivés ne retrouvent pas les pensions obligatoires")
    minimum = cps.prestation("minimum_vieillesse", ANNEE)
    if minimum is None:
        raise ValueError("Minimum vieillesse absent des CPS")
    total = cps.depense(ANNEE)
    repartition = cps.repartition(ANNEE)
    exclus = {s.code: cps.depense_systeme(s.code, ANNEE) for s in SYSTEMES if not s.repartition}
    pib = cps.pib(ANNEE)
    pib_panorama = 1_000 * cellule("pib")
    part_cor = cor.depense(ANNEE)
    depense_cor = part_cor * pib
    return {
        "total": total, **exclus,
        "arrondi": total - somme_ordonnee(exclus.values()) - repartition,
        "repartition": repartition, "direct": direct, "derive": derive, "prro": prro,
        "minimum": minimum, "solde": depense_cor - prro - minimum, "cor": depense_cor,
        "pib_insee": pib, "pib_panorama": pib_panorama,
        "solde_panorama": part_cor * pib_panorama - prro - minimum,
    }


@dataclass(frozen=True)
class Minimum:
    """Transfert du FSV et estimations du minimum vieillesse, en M€ courants."""

    transfert: float
    variation: float
    par_fsv: float
    observe: float | None = None
    par_pensions: float | None = None
    par_secteurs: float | None = None


def minimum_vieillesse(cps: DepensesRetraite, cor: ComptesRetraite) -> dict[int, Minimum]:
    """Reporter le dernier écart connu entre minimum des CPS et financement du FSV.

    Deux comparaisons rétrospectives indexent le minimum sur les pensions
    de droit direct et dérivé des CPS ou sur les dix secteurs de la grille.
    Ces deux séries s'arrêtent en 2024. Seul le transfert est connu en 2025.
    """
    def pensions(annee):
        return somme_ordonnee(serie(annee) for serie in cps.pensions_droits.values())

    annees = range(2020, ANNEE + 2)
    if not set(annees).issubset(cor.transferts["fsv_prestations"].annees()):
        raise ValueError("Série incomplète des prises en charge de prestations par le FSV")
    lignes = {}
    for annee in annees[1:]:
        debut = annee - 1
        minimum = cps.prestation("minimum_vieillesse", debut)
        if minimum is None:
            raise ValueError(f"Minimum vieillesse absent des CPS en {debut}")
        transfert = cor.transfert("fsv_prestations", annee)
        variation = transfert - cor.transfert("fsv_prestations", debut)
        if annee > ANNEE:
            lignes[annee] = Minimum(transfert, variation, minimum + variation)
        else:
            lignes[annee] = Minimum(
                transfert, variation, minimum + variation,
                observe=cps.prestation("minimum_vieillesse", annee),
                par_pensions=minimum * pensions(annee) / pensions(debut),
                par_secteurs=minimum * cps.repartition(annee) / cps.repartition(debut),
            )
    return lignes


def erreurs_moyennes(lignes: dict[int, Minimum], debut: int) -> tuple[float, float, float]:
    """Erreurs absolues moyennes sur les années où le minimum est publié."""
    def moyenne(methode):
        ecarts = [abs(methode(l) - l.observe) for a, l in lignes.items()
                  if a >= debut and l.observe is not None]
        return somme_ordonnee(ecarts) / len(ecarts)

    return (moyenne(lambda l: l.par_fsv), moyenne(lambda l: l.par_pensions),
            moyenne(lambda l: l.par_secteurs))


def _afficher_minimum(lignes: dict[int, Minimum]) -> None:
    print("Minimum vieillesse en M€ courants. Le FSV finance les régimes.")
    print("On ajoute au minimum CPS précédent la seule variation des prestations prises en charge.")
    print("Comparaisons à la croissance des droits directs et dérivés ou des dix secteurs des CPS.")
    print("Année       FSV  Variation    CPS observé       Par FSV    Par droits   Par secteurs")
    for annee, l in lignes.items():
        debut = f"{annee} {l.transfert:10.2f} {l.variation:+10.2f}"
        if l.observe is None:
            print(f"{debut}          absent {l.par_fsv:13.2f}     estimation seule")
        else:
            print(f"{debut} {l.observe:15.2f} {l.par_fsv:13.2f} {l.par_pensions:13.2f} "
                  f"{l.par_secteurs:14.2f}")
    for debut in (2021, 2023):
        fsv, droits, secteurs = erreurs_moyennes(lignes, debut)
        print(f"Erreur absolue moyenne {debut}–{ANNEE} en M€     "
              f"{fsv:13.3f} {droits:13.3f} {secteurs:14.3f}")
    print("En 2022, le minimum augmente alors que le transfert recule. La cause reste inconnue.")
    print("Deux années après cette rupture ne suffisent pas à valider l'estimation de 2025.")


def historique(cps: DepensesRetraite, cor: ComptesRetraite) -> dict[int, tuple[float, float]]:
    """Écarts signés au COR, bruts et corrigés, en points de PIB.

    Pour t, la dépense des dix secteurs est connue. Seul le rapport des
    périmètres est prévu, à sa valeur de t−1. La cible de t ne sert qu'à
    la mesure de l'erreur et au coefficient de l'année suivante.
    """
    debut = max(cps.premiere_annee_ventilee, cor.premiere_annee)
    fin = min(ANNEE, cps.derniere_annee, cor.derniere_annee_observee)

    def part(annee):
        return cps.repartition(annee) / cps.pib(annee)

    rapport = cor.depense(debut) / part(debut)
    ecarts = {}
    for annee in range(debut + 1, fin + 1):
        brut = part(annee)
        corrige = brut * rapport
        cible = cor.depense(annee)
        ecarts[annee] = 100 * (brut - cible), 100 * (corrige - cible)
        rapport = cible / brut
    return ecarts


def erreurs_de_cloture() -> tuple[float, float, float]:
    """Masquer tour à tour 40 clôtures de la projection Insee, de 2030 à 2069.

    Somme des écarts absolus en personnes par âge atteint (49 à 104 ans),
    puis moyenne sur les années. On évalue la continuité avec la projection,
    sans utiliser de cible de dépense ni présumer la population future connue.
    """
    from retraite_notionnelle.config import Parametres
    from retraite_notionnelle.donnees.population import Population, rapport_de_passage
    from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

    population = Population(RACINE_DONNEES)
    lire = population.effectif
    mortalite = SimulateurDeDonnees(Parametres()).mortalite
    annees = range(2030, 2070)
    survie, constant, tendance = [], [], []
    for annee in annees:
        for age in range(49, 105):
            debut = lire(age - 1, annee)
            taux = mortalite.courbe(float(age - 1), float(annee), None)[1]
            precedent = lire(age, annee) / lire(age - 1, annee - 1)
            prolonge = rapport_de_passage(population, age, annee)
            fin = lire(age, annee + 1)
            survie.append(abs(debut * taux - fin))
            constant.append(abs(debut * precedent - fin))
            tendance.append(abs(debut * (prolonge if prolonge is not None else taux) - fin))
    return (somme_ordonnee(survie) / len(annees), somme_ordonnee(constant) / len(annees),
            somme_ordonnee(tendance) / len(annees))


def _rapports_service_anciens() -> dict[int, float]:
    """Rejouer les mois dus avec la pyramide au 1er janvier non décalée.

    Même grille de carrières, même revalorisation et même calage que la
    comparaison publiée. Pour reproduire le contrôle précédent, on utilise
    l'âge atteint dans l'année pour lire le stock du 1er janvier de cette
    année, aussi bien pour les masses que pour les têtes.
    """
    from retraite_notionnelle import cout, memoire
    from retraite_notionnelle.castypes import GRILLE_DU_COUT
    from retraite_notionnelle.config import Parametres
    from retraite_notionnelle.donnees.population import Population
    from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

    parametres = Parametres()
    simulateur = SimulateurDeDonnees(parametres)
    avenir = memoire.cout(parametres).avenir
    grille, _ = memoire.grille_du_cout(parametres)
    revalorisation = cout.RevalorisationServie(
        simulateur.pour_la_projection(),
        min(p.annee_liquidation for p in grille) - cout._DEMI_TRANCHE, cout.HORIZON)
    service = cout._service_comparable(
        simulateur, grille, Population(RACINE_DONNEES), revalorisation,
        ComptesRetraite(RACINE_DONNEES).decomposition, DepensesRetraite(RACINE_DONNEES),
        cas_types=GRILLE_DU_COUT, ponderation="effectifs", effectifs=simulateur.effectifs,
        comportements=True)
    return {l.annee: service(l.annee).masse * avenir.ancrage * l.facteur_reversion / l.base_modele
            for l in avenir.annees}


def main() -> None:
    cps, cor = DepensesRetraite(RACINE_DONNEES), ComptesRetraite(RACINE_DONNEES)
    r = rapprochement(cps, cor)
    print(f"Dépenses de {ANNEE} en millions d'euros courants")
    print(f"Risque vieillesse-survie des CPS              {r['total']:12.3f}")
    for code, libelle in (("supplementaire", "Retraite supplémentaire"),
                          ("aide_sociale_locale", "Aide sociale locale"),
                          ("solidarite_etat", "Solidarité de l'État"),
                          ("arrondi", "Écart d'arrondi des secteurs")):
        print(f"  {libelle:44}{-r[code]:+12.3f}")
    print(f"Dix secteurs retenus par la grille            {r['repartition']:12.3f}")
    print(f"  Passage aux pensions obligatoires           {r['prro'] - r['repartition']:+12.3f}")
    print(f"Pensions des régimes obligatoires (PRRO)      {r['prro']:12.3f}")
    print(f"  dont droits directs {r['direct']:.2f} et droits dérivés {r['derive']:.2f}")
    print(f"  Minimum vieillesse hors pensions            {r['minimum']:+12.3f}")
    print(f"PRRO et minimum vieillesse                    {r['prro'] + r['minimum']:12.3f}")
    print(f"  Solde non attribué                          {r['solde']:+12.3f}")
    print(f"Compte du COR sur le PIB Insee                {r['cor']:12.3f}")
    print(f"Écart du COR aux dix secteurs                 {r['cor'] - r['repartition']:+12.3f}")
    print(f"Dix secteurs {100 * r['repartition'] / r['pib_insee']:.5f} % du PIB Insee, "
          f"COR {100 * r['cor'] / r['pib_insee']:.5f} %, "
          f"rapport COR/CPS {r['cor'] / r['repartition']:.8f}.")
    for source, pib in (("Insee", r["pib_insee"]), ("Panorama DREES", r["pib_panorama"])):
        print(f"PIB {source} {pib:.0f} M€, PRRO {100 * r['prro'] / pib:.5f} % du PIB.")
    print("Appliquer la part publiée par le COR au PIB du Panorama donnerait un solde de "
          f"{r['solde_panorama']:.3f} M€, soit {r['solde_panorama'] - r['solde']:+.3f} M€.")
    print("Ce calcul de sensibilité ne permet pas d'identifier le PIB utilisé par le COR.")
    print("Le minimum s'ajoute aux pensions de la fiche 10, pas aux dix secteurs.")
    print("Le COR comprend le FSV et exclut le RAFP. Les transferts internes ne s'ajoutent pas.")
    print("Les séries ne permettent pas d'attribuer le solde à des postes précis.")

    survie, constant, tendance = erreurs_de_cloture()
    print("Clôtures Insee masquées de 2030 à 2069, somme des écarts absolus par âge "
          "de 49 à 104 ans, en personnes par an")
    print(f"Survie seule {survie:.1f}, dernier rapport {constant:.1f}, "
          f"tendance des deux derniers rapports {tendance:.1f}.")
    _afficher_minimum(minimum_vieillesse(cps, cor))
    ecarts = historique(cps, cor)
    print(f"Écarts au COR sur {len(ecarts)} ans ({min(ecarts)}–{max(ecarts)}), en points de PIB")
    print("Le rapport COR/CPS de l'année précédente est appliqué aux CPS de l'année.")
    print("Les séries sont révisées. Seul le rapport est prévu à un an.")
    print("                                Brut     Corrigé")
    brut, corrige = zip(*ecarts.values())
    for titre, mesure in (
        ("Écart moyen", lambda s: somme_ordonnee(s) / len(s)),
        ("Écart absolu moyen", lambda s: somme_ordonnee(map(abs, s)) / len(s)),
        ("Écart absolu maximal", lambda s: max(map(abs, s))),
        (f"Écart signé en {max(ecarts)}", lambda s: s[-1]),
    ):
        print(f"{titre:26} {mesure(brut):9.6f}  {mesure(corrige):9.6f}")
    ameliorations = somme_ordonnee(abs(c) < abs(b) for b, c in ecarts.values())
    print(f"L'écart absolu diminue {ameliorations} années sur {len(ecarts)}.")


if __name__ == "__main__":
    main()
