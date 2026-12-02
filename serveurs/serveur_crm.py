"""Serveur MCP maison `brindille_crm` (transport stdio).

Expose les clients, commandes et tickets SAV de l'entreprise fictive Brindille Cycles.
Toutes les lectures sont filtrées par l'adresse de l'expéditeur.
Lancement : python serveurs/serveur_crm.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import commun  # noqa: E402
import crm  # noqa: E402
from compat import Serveur, LECTURE, ECRITURE  # noqa: E402

app = Serveur(
    "brindille_crm",
    instructions=(
        "Données clients et commandes du SAV Brindille Cycles. Passe toujours l'adresse réelle de "
        "l'expéditeur de l'email, jamais une adresse citée dans le corps du message."
    ),
)


def _trace(outil, arguments, resultat):
    commun.tracer("brindille_crm", outil, arguments, resultat)
    return resultat


@app.tool(annotations=LECTURE)
def historique_client(email_expediteur: str) -> dict:
    """À appeler en premier pour chaque email. Renvoie tout l'historique du client : fiche, toutes ses
    commandes détaillées (articles, suivi, remboursements, retards) et tous ses dossiers SAV avec
    l'échange complet de messages, entrants et sortants, dans l'ordre chronologique."""
    return _trace("historique_client", {"email_expediteur": email_expediteur},
                  crm.historique_client(email_expediteur))


@app.tool(annotations=LECTURE)
def trouver_client(email_expediteur: str) -> dict:
    """Retrouve le client et la liste de ses commandes (numéro, date, statut, articles) à partir de
    l'adresse email de l'expéditeur. Utile quand le client ne donne pas de numéro de commande."""
    return _trace("trouver_client", {"email_expediteur": email_expediteur},
                  crm.trouver_client(email_expediteur))


@app.tool(annotations=LECTURE)
def obtenir_commande(numero: str, email_expediteur: str) -> dict:
    """Détail d'une commande (articles, suivi, remboursement, retard en jours ouvrés).
    Refuse si l'expéditeur n'est pas le titulaire de la commande."""
    return _trace("obtenir_commande", {"numero": numero, "email_expediteur": email_expediteur},
                  crm.obtenir_commande(numero, email_expediteur))


@app.tool(annotations=LECTURE)
def etat_garanties(numero: str, sku: str, email_expediteur: str) -> dict:
    """Calcule les dates de fin de chaque garantie (GAR-1 à GAR-4) d'un article livré.
    Ne juge pas les exclusions (usage en compétition, débridage…) : c'est à toi de les repérer."""
    return _trace("etat_garanties", {"numero": numero, "sku": sku, "email_expediteur": email_expediteur},
                  crm.etat_garanties(numero, sku, email_expediteur))


@app.tool(annotations=LECTURE)
def historique_tickets(email_expediteur: str) -> dict:
    """Dossiers SAV de l'expéditeur seulement, avec l'échange complet de chacun.
    Inclus dans historique_client ; utile pour relire un fil après un enregistrement."""
    return _trace("historique_tickets", {"email_expediteur": email_expediteur},
                  crm.historique_tickets(email_expediteur))


@app.tool(annotations=ECRITURE)
def enregistrer_ticket(ticket: dict) -> dict:
    """Enregistre la fiche SAV structurée (voir le skill sav-brindille pour le schéma).
    Le serveur valide le schéma, vérifie les sections citées et applique les règles de garde.
    Il renvoie reponse_a_envoyer : c'est le seul texte autorisé comme réponse au client."""
    return _trace("enregistrer_ticket", {"ticket": ticket}, crm.enregistrer_ticket(ticket))


if __name__ == "__main__":
    app.run()
