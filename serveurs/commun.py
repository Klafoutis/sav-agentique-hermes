"""Outils partagés par les deux serveurs MCP : chemins, date de référence, traces."""
from __future__ import annotations

import calendar
import datetime as dt
import json
import os
from pathlib import Path

RACINE = Path(os.environ.get("BRINDILLE_RACINE", Path(__file__).resolve().parents[1]))
DATA = RACINE / "data"
KB_DIR = DATA / "kb"
CATALOGUE = DATA / "catalogue.json"
DB = Path(os.environ.get("BRINDILLE_DB", DATA / "brindille.db"))
TRACES = Path(os.environ.get("BRINDILLE_TRACES", RACINE / "traces"))


def date_reference() -> dt.date:
    """Date « du jour » du SAV. Fixée par SAV_DATE_REFERENCE pour rendre la démo reproductible."""
    valeur = os.environ.get("SAV_DATE_REFERENCE")
    return dt.date.fromisoformat(valeur) if valeur else dt.date.today()


def jours_ouvres_entre(debut: dt.date, fin: dt.date) -> int:
    """Nombre de jours ouvrés (lundi-vendredi) strictement après `debut` et jusqu'à `fin` inclus."""
    if fin <= debut:
        return 0
    jours, courant = 0, debut
    while courant < fin:
        courant += dt.timedelta(days=1)
        if courant.weekday() < 5:
            jours += 1
    return jours


def ajouter_mois(d: dt.date, mois: int) -> dt.date:
    annee, m = divmod(d.month - 1 + mois, 12)
    annee += d.year
    m += 1
    return dt.date(annee, m, min(d.day, calendar.monthrange(annee, m)[1]))


def tracer(serveur: str, outil: str, arguments: dict, resultat) -> None:
    """Ajoute une ligne JSON par appel d'outil dans traces/mcp-<serveur>.jsonl.

    Les serveurs MCP stdio ne doivent rien écrire sur stdout : la trace va dans un fichier.
    """
    try:
        TRACES.mkdir(parents=True, exist_ok=True)
        texte = json.dumps(resultat, ensure_ascii=False, default=str)
        ligne = {
            "horodatage": dt.datetime.now().isoformat(timespec="seconds"),
            "serveur": serveur,
            "outil": outil,
            "arguments": arguments,
            "resultat": texte if len(texte) <= 1500 else texte[:1500] + "…",
        }
        with open(TRACES / f"mcp-{serveur}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    except OSError:
        pass  # une trace manquante ne doit jamais casser le SAV
