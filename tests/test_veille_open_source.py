"""Veille hebdomadaire des modèles open source (scripts/veille_open_source.py).

Vérifie hors réseau :
1. l'extraction des cibles GitHub, GitLab, npm et PyPI depuis referents.yaml ;
2. la détection d'une version ou d'un commit plus récent que `version` / `lu_le` ;
3. la découverte de nouveaux dépôts en filtrant ceux déjà connus du dépôt ;
4. la validité du workflow hebdomadaire `.github/workflows/veille-open-source.yml` ;
5. que rien de ce que des inconnus écrivent n'agit dans le ticket public.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "scripts"))

import veille_open_source as vos  # noqa: E402


def test_reconnaissance_des_forges_et_paquets():
    assert vos.analyser_url("https://github.com/openfisca/openfisca-france") == (
        "github", "https://github.com", "openfisca/openfisca-france"
    )
    assert vos.analyser_url("https://git.drees.fr/drees_code_public/modeles/trajectoire") == (
        "gitlab", "https://git.drees.fr", "drees_code_public/modeles/trajectoire"
    )
    assert vos.analyser_url(
        "https://gitlab.com/ipp/partage-public-ipp/baremes-ipp/baremes-ipp-yaml"
    ) == (
        "gitlab", "https://gitlab.com", "ipp/partage-public-ipp/baremes-ipp/baremes-ipp-yaml"
    )
    assert vos.analyser_url("https://static.pensionsmyndigheten.se/modele.xlsb") is None


def test_comparaison_detecte_nouvelle_version_ou_nouveau_commit():
    entree_a_jour = {
        "id": "destinie_2",
        "nom": "Destinie 2",
        "publication": "ouvert",
        "code": "https://github.com/InseeFr/Destinie-2",
        "version": "2.0, commit 4c1d34b",
        "lu_le": dt.date(2026, 10, 19),
    }
    distant_identique = vos.EtatDistant(
        version="v2.0",
        commit="4c1d34b9999999",
        date_commit="2026-09-01",
        resume="Publication 2.0",
    )
    verdict = vos.comparer_referent(entree_a_jour, distant_identique)
    assert verdict.statut == "a_jour"

    distant_plus_recent = vos.EtatDistant(
        version="v2.1",
        commit="9f8e7d61111111",
        date_commit="2026-12-15",
        resume="Correction Agirc-Arrco",
    )
    verdict_neuf = vos.comparer_referent(entree_a_jour, distant_plus_recent)
    assert verdict_neuf.statut == "nouveau"
    assert "v2.1" in verdict_neuf.raison or "9f8e7d6" in verdict_neuf.raison


def test_un_commit_que_la_ligne_cite_n_est_pas_neuf():
    """La ligne dit la version que le dépôt confronte : ni elle ni son commit ne
    sont à signaler, même publiés après la dernière lecture de la ligne
    (`lu_le`). Un commit de plus, si."""
    entree = {
        "id": "trajectoire",
        "nom": "TRAJECTOiRE",
        "code": "https://git.drees.fr/drees_code_public/modeles/trajectoire",
        "version": "3.8.0, commit 773221e ; 3.3.2 épinglée, commit ce13fe7",
        "lu_le": dt.date(2026, 10, 11),
    }
    confrontee = vos.EtatDistant(version="v3.8.0", commit="773221ee0c" + "0" * 30,
                                 date_commit="2026-12-17")
    assert vos.comparer_referent(entree, confrontee).statut == "a_jour"
    suivante = vos.EtatDistant(version="v3.8.0", commit="a" * 40, date_commit="2026-12-29")
    assert vos.comparer_referent(entree, suivante).statut == "nouveau"


def test_le_registre_nomme_la_version_de_trajectoire_que_le_depot_confronte():
    """La confrontation hebdomadaire (`trajectoire.yml`) rejoue une version
    épinglée : la ligne du registre la nomme, avec son commit, sans quoi la
    veille signale comme neuve une version déjà lue."""
    import confronter_trajectoire

    (version,) = [str(entree["version"]) for entree in vos.charger_referents_ouverts()
                  if entree["id"] == "trajectoire"]
    assert confronter_trajectoire.ETIQUETTE.removeprefix("v") in version, version
    assert confronter_trajectoire.COMMIT[:7] in version, version


def test_le_rapport_ne_laisse_rien_agir_de_ce_que_des_inconnus_ecrivent():
    """Le rapport devient un ticket public. La description d'un dépôt, le nom
    d'une étiquette sont écrits par des inconnus : hors d'un bout de code,
    GitHub y lirait une mention, qui notifie quelqu'un, un renvoi, qui
    s'affiche chez un tiers, un lien, une balise, une colonne de plus."""
    hostile = ("Merci @quelqu_un `code` | voir autre/depot#12\n[ici](https://exemple.org) "
               "<img src=x> ## titre")
    verdict = vos.comparer_referent(
        {"id": "m", "nom": "Modèle", "code": "https://github.com/a/b", "version": "1.0.0",
         "lu_le": dt.date(2026, 10, 1)},
        vos.EtatDistant(version="@equipe/paquet@2.0.0", commit="b" * 40,
                        date_commit="2026-12-01"))
    rapport = vos.rendre_markdown([verdict], [
        vos.DepotDecouvert(nom="x/retraite", url="https://github.com/x/retraite", etoiles=1,
                           pousse_le="2026-12-28", description=hostile),
        vos.DepotDecouvert(nom="y/@equipe", url="https://github.com/y/z) @equipe", etoiles=1,
                           pousse_le="2026-12-28", description="")])
    hors_code = re.sub(r"`[^`\n]*`", "", rapport)
    for actif in ("@", "#12", "exemple.org", "<img", "## titre"):
        assert actif not in hors_code, (actif, hors_code)
    assert "@quelqu_un" in rapport and "@equipe/paquet@2.0.0" in rapport
    assert "[x/retraite](https://github.com/x/retraite)" in rapport
    tableaux = [ligne for ligne in rapport.splitlines() if ligne.startswith("|")]
    assert {ligne.count("|") for ligne in tableaux[:3]} == {6}
    assert {ligne.count("|") for ligne in tableaux[3:]} == {5}


def test_comparaison_paquet_npm_publicodes():
    entree_publicodes = {
        "id": "modele_social",
        "nom": "modele-social",
        "publication": "ouvert",
        "code": "https://github.com/betagouv/mon-entreprise",
        "documentation": ["https://www.npmjs.com/package/modele-social"],
        "version": "11.1.0",
        "lu_le": dt.date(2026, 10, 4),
    }
    assert vos.paquet_npm_de(entree_publicodes) == "modele-social"
    verdict = vos.comparer_referent(
        entree_publicodes,
        vos.EtatDistant(version="12.0.0", commit="abcdef123456", date_commit="2026-12-20"),
    )
    assert verdict.statut == "nouveau"
    assert "12.0.0" in verdict.raison


def test_filtrage_des_nouveaux_depots_ecarte_les_connus():
    connus = {
        "github.com/openfisca/openfisca-france",
        "github.com/betagouv/mon-entreprise",
        "git.drees.fr/drees_code_public/modeles/trajectoire",
    }
    candidats = [
        vos.DepotDecouvert(
            nom="openfisca/openfisca-france",
            url="https://github.com/openfisca/openfisca-france",
            etoiles=320,
            pousse_le="2026-12-30",
            description="Déjà au registre",
        ),
        vos.DepotDecouvert(
            nom="nouveau-lab/publicodes-retraite-france",
            url="https://github.com/nouveau-lab/publicodes-retraite-france",
            etoiles=18,
            pousse_le="2026-12-28",
            description="Modèle retraite en Publicodes",
        ),
    ]
    retenus = vos.filtrer_nouveaux_depots(candidats, connus)
    assert [d.nom for d in retenus] == ["nouveau-lab/publicodes-retraite-france"]


def test_les_referents_ouverts_du_depot_se_chargent_et_le_workflow_est_hebdomadaire():
    referents = vos.charger_referents_ouverts()
    ids = {r["id"] for r in referents}
    assert {"baremes_ipp", "openfisca_france", "trajectoire", "modele_social", "catala"} <= ids

    flux_chemin = RACINE / ".github" / "workflows" / "veille-open-source.yml"
    assert flux_chemin.is_file(), "le workflow hebdomadaire veille-open-source.yml manque"
    flux = yaml.safe_load(flux_chemin.read_text(encoding="utf-8"))
    declencheurs = flux.get("on") or flux.get(True)
    assert "schedule" in declencheurs and "workflow_dispatch" in declencheurs
    assert any("veille_open_source.py" in str(etape)
               for job in flux["jobs"].values() for etape in job["steps"])
