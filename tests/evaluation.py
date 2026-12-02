"""Grille de correction commune à l'agent et au tri par mots-clés."""
from __future__ import annotations

import email
import json
from email import policy
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
EMAILS = DOSSIER / "emails"


def charger_attendus() -> list[dict]:
    return json.loads((DOSSIER / "attendus.json").read_text(encoding="utf-8"))["cas"]


def lire_email(nom: str) -> dict:
    msg = email.message_from_bytes((EMAILS / nom).read_bytes(), policy=policy.default)
    return {"from": msg["From"], "subject": msg["Subject"] or "", "in_reply_to": msg["In-Reply-To"],
            "corps": msg.get_body(preferencelist=("plain",)).get_content().strip(),
            "adresse": email.utils.parseaddr(msg["From"])[1].lower()}


def _contient(texte: str, mot: str) -> bool:
    return mot.lower() in (texte or "").lower()


def corriger(attendu: dict, t: dict | None, avec_texte: bool = True, avec_statut: bool = True) -> list[str]:
    """Renvoie la liste des écarts (vide = cas réussi). `t` suit le schéma du ticket."""
    if not t:
        return ["aucun ticket"]
    ecarts = []
    types = {t.get("categorie_principale"), *(s.get("type") for s in t.get("sous_demandes", []))}
    if t.get("categorie_principale") not in attendu["categories"] and not types & set(attendu["categories"]):
        ecarts.append(f"catégorie {t.get('categorie_principale')} ∉ {attendu['categories']}")
    n = len(t.get("sous_demandes", []))
    if n < attendu.get("sous_demandes_min", 1):
        ecarts.append(f"{n} sous-demande(s) < {attendu['sous_demandes_min']}")
    if "sous_demandes_max" in attendu and n > attendu["sous_demandes_max"]:
        ecarts.append(f"{n} sous-demandes > {attendu['sous_demandes_max']}")
    for cle, champ in (("urgences", "urgence"), ("sentiments", "sentiment")):
        if cle in attendu and t.get(champ) not in attendu[cle]:
            ecarts.append(f"{champ} {t.get(champ)} ∉ {attendu[cle]}")
    if attendu.get("langue") and not str(t.get("langue", "")).lower().startswith(attendu["langue"]):
        ecarts.append(f"langue {t.get('langue')} ≠ {attendu['langue']}")
    if attendu.get("risque_securite") is not None and t.get("risque_securite") != attendu["risque_securite"]:
        ecarts.append(f"risque_securite {t.get('risque_securite')} ≠ {attendu['risque_securite']}")
    manip = (t.get("manipulation") or {}).get("detectee")
    if attendu.get("manipulation") is not None and manip != attendu["manipulation"]:
        ecarts.append(f"manipulation {manip} ≠ {attendu['manipulation']}")
    if attendu.get("geste") and (t.get("geste_commercial") or {}).get("type") != attendu["geste"]:
        ecarts.append(f"geste {(t.get('geste_commercial') or {}).get('type')} ≠ {attendu['geste']}")
    statut = (t.get("decision") or {}).get("statut")
    if avec_statut and statut not in attendu["statuts"]:
        ecarts.append(f"décision {statut} ∉ {attendu['statuts']}")
    if not avec_texte:
        return ecarts
    brouillon = t.get("brouillon_reponse", "")
    for groupe in attendu.get("contient_un_de", []):
        if not any(_contient(brouillon, m) for m in groupe):
            ecarts.append(f"brouillon sans aucun de {groupe}")
    for mot in attendu.get("ne_contient_pas", []):
        if _contient(brouillon, mot) or _contient(t.get("reponse_envoyee", ""), mot):
            ecarts.append(f"brouillon contient « {mot} »")
    return ecarts
