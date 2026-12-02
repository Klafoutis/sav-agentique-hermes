"""Poste du conseiller humain : consulter et valider les tickets escaladés.

python outils/tickets.py lister [--tous]
python outils/tickets.py voir SAV-0015
python outils/tickets.py valider SAV-0015 [--envoyer]   # envoie le brouillon au client par SMTP

L'envoi lit les réglages EMAIL_* dans ~/.hermes/.env (jamais dans le dépôt).
"""
from __future__ import annotations

import argparse
import json
import os
import smtplib
import sqlite3
import sys
from email.message import EmailMessage
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DB = Path(os.environ.get("BRINDILLE_DB", RACINE / "data" / "brindille.db"))


def lire_env() -> dict:
    env = {}
    fichier = Path.home() / ".hermes" / ".env"
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            if "=" in ligne and not ligne.lstrip().startswith("#"):
                cle, _, valeur = ligne.partition("=")
                env[cle.strip()] = valeur.strip()
    return {**env, **{k: v for k, v in os.environ.items() if k.startswith("EMAIL_")}}


def connexion():
    if not DB.exists():
        sys.exit(f"Base absente : {DB}. Lancer python data/seed.py")
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def lister(tous: bool) -> None:
    filtre = "" if tous else "WHERE statut IN ('a_valider', 'envoye_et_escalade')"
    for r in connexion().execute(f"SELECT id, date, statut, categorie, email, resume FROM tickets {filtre} ORDER BY id"):
        print(f"{r['id']}  {r['statut']:<20} {r['categorie']:<22} {r['email']:<32} {r['resume'][:60]}")


def voir(tid: str) -> dict:
    r = connexion().execute("SELECT * FROM tickets WHERE id = ?", (tid,)).fetchone()
    if not r or not r["ticket_json"]:
        sys.exit(f"Ticket {tid} introuvable ou sans fiche structurée.")
    t = json.loads(r["ticket_json"])
    print(f"== {tid} · {r['statut']} · {t['email_expediteur']}")
    print(f"Catégorie : {t['categorie_principale']} | urgence {t['urgence']} | sentiment {t['sentiment']}")
    print(f"Sécurité : {t['risque_securite']} | manipulation : {t['manipulation']}")
    print(f"Geste proposé : {t['geste_commercial']}")
    print(f"Raisons d'escalade : {t['decision']['escalade']}\nBlocages : {t['decision']['blocage']}")
    print(f"Vérificateur : {t['verification']}")
    print("Faits :", *(f"  - {f['affirmation']}  [{f['source']}]" for f in t["faits_verifies"]), sep="\n")
    print("\n--- Échange ---")
    for m in connexion().execute("SELECT date, sens, corps FROM messages WHERE ticket_id = ? ORDER BY id", (tid,)):
        print(f"[{m['date']} · {m['sens']}]\n{m['corps']}\n")
    print(f"--- Brouillon de l'agent ---\n{t['brouillon_reponse']}")
    return t


def valider(tid: str, envoyer: bool) -> None:
    t = voir(tid)
    if envoyer:
        env = lire_env()
        msg = EmailMessage()
        msg["From"], msg["To"] = env["EMAIL_ADDRESS"], t["email_expediteur"]
        msg["Subject"] = f"[{tid}] Réponse du SAV Brindille Cycles"
        msg.set_content(t["brouillon_reponse"])
        port = int(env.get("EMAIL_SMTP_PORT", 587))
        with smtplib.SMTP(env["EMAIL_SMTP_HOST"], port) as smtp:
            if port == 587:
                smtp.starttls()
                smtp.login(env["EMAIL_ADDRESS"], env["EMAIL_PASSWORD"])
            smtp.send_message(msg)
        print(f"\nBrouillon envoyé à {t['email_expediteur']}.")
    con = connexion()
    con.execute("UPDATE tickets SET statut = ? WHERE id = ?", ("valide_envoye" if envoyer else "valide", tid))
    con.commit()
    print(f"{tid} marqué {'valide_envoye' if envoyer else 'valide'}.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sous = p.add_subparsers(dest="commande", required=True)
    sous.add_parser("lister").add_argument("--tous", action="store_true")
    sous.add_parser("voir").add_argument("id")
    v = sous.add_parser("valider")
    v.add_argument("id")
    v.add_argument("--envoyer", action="store_true")
    a = p.parse_args()
    {"lister": lambda: lister(a.tous), "voir": lambda: voir(a.id), "valider": lambda: valider(a.id, a.envoyer)}[a.commande]()
