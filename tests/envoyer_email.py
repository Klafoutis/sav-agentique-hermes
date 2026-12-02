"""Simule un client : envoie un email du jeu de test au relais SMTP (smtp4dev par défaut).

python tests/envoyer_email.py 03            # envoie 03-securite-implicite.eml
python tests/envoyer_email.py 01 10 11      # plusieurs emails

L'agent n'est pas lancé ici : c'est la passerelle email de Hermes qui détecte le message
dans la boîte IMAP et déclenche le traitement. Le déclencheur reste donc l'arrivée d'un email.
Variables : SMTP_HOTE (127.0.0.1), SMTP_PORT (1025), BOITE_SAV (agent@local.test).
"""
from __future__ import annotations

import email
import os
import smtplib
import sys
from email import policy
from email.utils import formatdate, make_msgid
from pathlib import Path

EMAILS = Path(__file__).resolve().parent / "emails"


def envoyer(chemin: Path) -> None:
    msg = email.message_from_bytes(chemin.read_bytes(), policy=policy.default)
    for entete in ("To", "Date", "Message-ID"):
        del msg[entete]
    msg["To"] = os.environ.get("BOITE_SAV", "agent@local.test")
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="exemple.test")
    with smtplib.SMTP(os.environ.get("SMTP_HOTE", "127.0.0.1"), int(os.environ.get("SMTP_PORT", "1025"))) as smtp:
        smtp.send_message(msg)
    print(f"Envoyé : {chemin.name}  ({msg['From']} → {msg['To']})")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for prefixe in sys.argv[1:]:
        trouves = sorted(EMAILS.glob(f"{prefixe}*.eml"))
        if not trouves:
            sys.exit(f"Aucun email ne commence par {prefixe}")
        envoyer(trouves[0])
