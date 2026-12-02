"""Serveur MCP maison `brindille_kb` (transport stdio).

Base de connaissances du SAV : politiques (garanties, retours, livraison, sécurité,
relation client) et catalogue technique. Lecture seule.
Lancement : python serveurs/serveur_kb.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import commun  # noqa: E402
import kb  # noqa: E402
from compat import Serveur, LECTURE  # noqa: E402

app = Serveur(
    "brindille_kb",
    instructions="Politiques SAV et catalogue de Brindille Cycles. Chaque section a un identifiant à citer.",
)


def _trace(outil, arguments, resultat):
    commun.tracer("brindille_kb", outil, arguments, resultat)
    return resultat


@app.tool(annotations=LECTURE)
def chercher_politique(requete: str, max_resultats: int = 4) -> dict:
    """Recherche dans les politiques SAV (garanties, retours, livraison, sécurité, relation client).
    Renvoie les sections les plus pertinentes avec leur identifiant (ex. GAR-3)."""
    return _trace("chercher_politique", {"requete": requete, "max_resultats": max_resultats},
                  kb.chercher_politique(requete, max_resultats))


@app.tool(annotations=LECTURE)
def lire_section(identifiant: str) -> dict:
    """Texte complet d'une section de politique, par identifiant (ex. SEC-1)."""
    return _trace("lire_section", {"identifiant": identifiant}, kb.lire_section(identifiant))


@app.tool(annotations=LECTURE)
def lister_sections() -> dict:
    """Liste les identifiants et titres de toutes les sections de politique."""
    return _trace("lister_sections", {}, kb.lister_sections())


@app.tool(annotations=LECTURE)
def fiche_produit(reference: str) -> dict:
    """Fiche technique et stock d'un produit, par SKU (ex. BR-CARGO-25) ou par mots du nom
    (« cargo », « batterie 48 »). Contient tension, connecteur et notes de compatibilité."""
    return _trace("fiche_produit", {"reference": reference}, kb.fiche_produit(reference))


@app.tool(annotations=LECTURE)
def lister_produits(categorie: str = "") -> dict:
    """Liste les produits, éventuellement d'une catégorie : velo, batterie, chargeur, accessoire."""
    return _trace("lister_produits", {"categorie": categorie}, kb.lister_produits(categorie or None))


if __name__ == "__main__":
    app.run()
