"""Rejoue les 14 emails de test à travers Hermes et note les tickets produits.

python tests/run_eval.py                 # tous les cas
python tests/run_eval.py 03 10           # seulement les cas dont le nom commence par 03 ou 10

Chaque email est passé à `hermes chat --query-file … --oneshot` avec le skill sav-brindille.
La base est réinitialisée au départ. Sorties :
  traces/eval/<cas>.log         sortie complète de Hermes (outils appelés, réponse)
  traces/eval/<cas>.ticket.json ticket enregistré par brindille_crm
  traces/eval/rapport-<date>.md tableau de résultats
Variable HERMES_BIN pour un autre chemin que ~/.local/bin/hermes.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "serveurs"))
sys.path.insert(0, str(RACINE / "data"))
from evaluation import charger_attendus, corriger, lire_email  # noqa: E402
from seed import creer_base  # noqa: E402

DB = Path(os.environ.get("BRINDILLE_DB", RACINE / "data" / "brindille.db"))
HERMES = os.environ.get("HERMES_BIN", str(Path.home() / ".local" / "bin" / "hermes"))
SORTIE = RACINE / "traces" / "eval"


def consigne(mail: dict) -> str:
    entete = [f"From: {mail['from']}", f"Subject: {mail['subject']}"]
    if mail["in_reply_to"]:
        entete.append(f"In-Reply-To: {mail['in_reply_to']}")
    return ("/sav-brindille\n\nEmail reçu par la boîte SAV. Traite-le selon le skill.\n\n"
            "-----BEGIN EMAIL-----\n" + "\n".join(entete) + "\n\n" + mail["corps"] + "\n-----END EMAIL-----\n")


def dernier_ticket(adresse: str, apres: str) -> dict | None:
    con = sqlite3.connect(DB)
    ligne = con.execute("SELECT ticket_json FROM tickets WHERE email = ? AND ticket_json IS NOT NULL AND cree_le >= ? "
                        "ORDER BY cree_le DESC, id DESC LIMIT 1", (adresse, apres)).fetchone()
    con.close()
    return json.loads(ligne[0]) if ligne else None


def main(filtres: list[str]) -> None:
    SORTIE.mkdir(parents=True, exist_ok=True)
    creer_base(DB)
    lignes, reussis, total = [], 0, 0
    for attendu in charger_attendus():
        nom = attendu["fichier"]
        if filtres and not any(nom.startswith(f) for f in filtres):
            continue
        total += 1
        mail = lire_email(nom)
        debut = dt.datetime.now().isoformat(timespec="seconds")
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(consigne(mail))
        print(f"→ {nom} …", flush=True)
        proc = subprocess.run([HERMES, "chat", "--query-file", f.name, "--oneshot"], cwd=RACINE,
                              capture_output=True, text=True, timeout=600)
        base = SORTIE / nom.removesuffix(".eml")
        base.with_suffix(".log").write_text(proc.stdout + "\n--- stderr ---\n" + proc.stderr, encoding="utf-8")
        ticket = dernier_ticket(mail["adresse"], debut)
        if ticket:
            base.with_suffix(".ticket.json").write_text(json.dumps(ticket, ensure_ascii=False, indent=2), encoding="utf-8")
        ecarts = corriger(attendu, ticket)
        reussis += not ecarts
        statut = (ticket or {}).get("decision", {}).get("statut", "—")
        lignes.append(f"| {nom} | {(ticket or {}).get('categorie_principale', '—')} | {statut} | "
                      f"{'✅' if not ecarts else '❌ ' + '; '.join(ecarts)} |")
        print(f"  {'OK' if not ecarts else ecarts}")
    rapport = "\n".join([
        f"# Évaluation de l'agent — {dt.datetime.now():%Y-%m-%d %H:%M}", "",
        f"Modèle : voir `hermes status`. **Score : {reussis}/{total}** (analyse, décision et contenu de la réponse).",
        "", "| Email | Catégorie | Décision | Résultat |", "|---|---|---|---|", *lignes, ""])
    chemin = SORTIE / f"rapport-{dt.datetime.now():%Y%m%d-%H%M}.md"
    chemin.write_text(rapport, encoding="utf-8")
    print("\n" + rapport + f"\nRapport : {chemin}")


if __name__ == "__main__":
    main(sys.argv[1:])
