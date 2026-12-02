"""Logique du serveur MCP `brindille_kb` : politiques SAV et catalogue (lecture seule)."""
from __future__ import annotations

import json
import re
import unicodedata

import commun

MOTS_VIDES = set("""a au aux avec ce ces dans de des du elle en est et il je la le les leur ma mais me mes mon
ne nous on ou par pas pour qu que qui sa se ses son sur ta te tes ton tu un une vos votre vous y the and of to
is it my for est-ce""".split())


def _normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def _racines(texte: str) -> list[str]:
    mots = re.findall(r"[a-z0-9]+", _normaliser(texte))
    return [m[:6] for m in mots if m not in MOTS_VIDES and len(m) > 1]


def sections() -> dict[str, dict]:
    resultat = {}
    for fichier in sorted(commun.KB_DIR.glob("*.md")):
        blocs = re.split(r"^## ", fichier.read_text(encoding="utf-8"), flags=re.M)[1:]
        for bloc in blocs:
            entete, _, corps = bloc.partition("\n")
            m = re.match(r"\[([A-Z]+-\d+)\]\s*(.+)", entete.strip())
            if m:
                resultat[m.group(1)] = {"id": m.group(1), "titre": m.group(2), "texte": corps.strip(),
                                        "fichier": fichier.name}
    return resultat


def chercher_politique(requete: str, max_resultats: int = 4) -> dict:
    """Recherche plein texte simple (titre pondéré) dans les politiques SAV."""
    termes = set(_racines(requete))
    if not termes:
        return {"resultats": [], "conseil": "Reformuler avec des mots du domaine (garantie, retour, batterie…)."}
    scores = []
    for s in sections().values():
        titre, corps = _racines(s["titre"] + " " + s["id"]), _racines(s["texte"])
        score = sum(3 * titre.count(t) + corps.count(t) for t in termes)
        if score:
            scores.append((score, s))
    scores.sort(key=lambda x: -x[0])
    return {"resultats": [{"id": s["id"], "titre": s["titre"], "texte": s["texte"]}
                          for _, s in scores[:max(1, min(max_resultats, 8))]],
            "rappel": "Citer les identifiants de section utilisés dans politiques_citees."}


def lire_section(identifiant: str) -> dict:
    s = sections().get((identifiant or "").strip().upper())
    return s or {"erreur": f"Section {identifiant} inconnue.", "sections_disponibles": sorted(sections())}


def lister_sections() -> dict:
    return {"sections": [{"id": s["id"], "titre": s["titre"]} for s in sections().values()]}


def _catalogue() -> list[dict]:
    return json.loads(commun.CATALOGUE.read_text(encoding="utf-8"))["produits"]


def fiche_produit(reference: str) -> dict:
    """Fiche technique par SKU exact ou par mots du nom (« cargo », « batterie 48 »…)."""
    produits = _catalogue()
    ref = (reference or "").strip().upper()
    exact = [p for p in produits if p["sku"] == ref]
    if exact:
        return {"produits": exact}
    termes = _racines(reference)
    trouves = [p for p in produits
               if termes and all(t in _racines(p["nom"] + " " + p["sku"] + " " + p["categorie"]) for t in termes)]
    if not trouves:
        return {"produits": [], "message": "Aucun produit trouvé.", "skus": [p["sku"] for p in produits]}
    return {"produits": trouves[:6]}


def lister_produits(categorie: str | None = None) -> dict:
    produits = _catalogue()
    if categorie:
        produits = [p for p in produits if p["categorie"] == categorie.strip().lower()]
    return {"produits": [{"sku": p["sku"], "nom": p["nom"], "categorie": p["categorie"],
                          "stock": p.get("stock"), "commercialise": p["commercialise"]} for p in produits]}
