"""Logique métier du serveur MCP `brindille_crm` (sans dépendance MCP, testable seule).

Lecture seule sur les clients et commandes. Une seule écriture : l'enregistrement d'un
ticket, après validation du schéma et application de règles de garde déterministes.
C'est ce code, et non le LLM, qui décide si la réponse rédigée peut partir.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sqlite3
import sys
from pathlib import Path

import commun

sys.path.insert(0, str(commun.DATA))
from seed import creer_base  # noqa: E402

MOTIF_COMMANDE = re.compile(r"CMD-\d{4}-\d{4}")
REFUS_COMMANDE = {
    "autorise": False,
    "motif": "Aucune commande accessible avec ce numéro pour cet expéditeur. "
             "Ne rien révéler sur l'existence de la commande (politique DON-1).",
}

CATEGORIES = {
    "suivi_livraison", "retard_livraison", "colis_non_recu", "retour_remboursement", "garantie_panne",
    "echange", "question_produit", "compatibilite", "securite", "modification_commande",
    "donnees_personnelles", "reclamation", "revision_atelier", "hors_perimetre", "autre",
}
URGENCES = {"basse", "normale", "haute", "critique"}
SENTIMENTS = {"positif", "neutre", "inquiet", "irrite", "tres_irrite"}
ACTIONS = {"repondre", "repondre_et_escalader", "escalader"}
VERDICTS = {"OK", "A_CORRIGER", "REJET"}
GESTES = {"aucun", "bon_achat", "remboursement_partiel", "remboursement_total", "remplacement",
          "reparation", "renvoi", "frais_retour_offerts"}
SEUIL_CONFIANCE = 0.75

ACCUSES = {
    "fr": ("Bonjour,\n\nNous avons bien reçu votre message, enregistré sous le dossier {id}. "
           "Il nécessite l'examen d'un conseiller Brindille, qui vous répondra sous 48 h ouvrées.\n\n"
           "L'équipe SAV Brindille Cycles"),
    "en": ("Hello,\n\nWe have received your message, filed under case {id}. "
           "A Brindille advisor needs to review it and will reply within 2 business days.\n\n"
           "Brindille Cycles customer service"),
}
ACCUSE_SECURITE = (
    "Bonjour,\n\nPar sécurité, merci d'appliquer immédiatement ces consignes :\n"
    "1. Arrêtez la charge et n'utilisez plus la batterie.\n"
    "2. Débranchez le chargeur seulement si cela peut se faire sans danger.\n"
    "3. Placez la batterie à l'extérieur, loin de tout matériau inflammable, hors de portée des enfants.\n"
    "4. Ne l'ouvrez pas et ne la refroidissez pas avec de l'eau.\n"
    "5. En cas de fumée ou de flamme, éloignez-vous et appelez le 112 (ou le 18).\n\n"
    "Votre dossier {id} est prioritaire : un conseiller vous contacte sous 24 h pour l'enlèvement "
    "et le remplacement.\n\nL'équipe SAV Brindille Cycles"
)


# ---------------------------------------------------------------- accès base

def connexion() -> sqlite3.Connection:
    if not commun.DB.exists():
        creer_base(commun.DB)
    con = sqlite3.connect(commun.DB)
    con.row_factory = sqlite3.Row
    return con


def _normaliser_email(email: str) -> str:
    return (email or "").strip().lower()


def _commandes_du_client(con, email: str) -> list[sqlite3.Row]:
    return con.execute(
        "SELECT c.* FROM commandes c JOIN clients k ON k.id = c.client_id WHERE lower(k.email) = ? "
        "ORDER BY c.date_commande", (_normaliser_email(email),)).fetchall()


def _lignes(con, numero: str) -> list[dict]:
    return [dict(r) for r in con.execute(
        "SELECT sku, designation, quantite, prix_unitaire, statut_ligne FROM lignes WHERE numero = ?", (numero,))]


def _commande_si_titulaire(con, numero: str, email: str):
    return con.execute(
        "SELECT c.*, k.nom, k.email, k.adresse FROM commandes c JOIN clients k ON k.id = c.client_id "
        "WHERE c.numero = ? AND lower(k.email) = ?", ((numero or "").strip().upper(), _normaliser_email(email))
    ).fetchone()


# ---------------------------------------------------------------- outils lecture

def trouver_client(email_expediteur: str) -> dict:
    """Client et résumé de ses commandes, à partir de l'adresse de l'expéditeur."""
    with connexion() as con:
        client = con.execute("SELECT * FROM clients WHERE lower(email) = ?",
                             (_normaliser_email(email_expediteur),)).fetchone()
        if not client:
            return {"trouve": False, "message": "Aucun client Brindille avec cette adresse email."}
        commandes = [{
            "numero": c["numero"], "date_commande": c["date_commande"], "statut": c["statut"],
            "articles": [f'{l["sku"]} ({l["designation"]})' for l in _lignes(con, c["numero"])],
        } for c in _commandes_du_client(con, email_expediteur)]
        return {"trouve": True, "nom": client["nom"], "client_depuis": client["client_depuis"],
                "commandes": commandes, "date_reference_sav": commun.date_reference().isoformat()}


def obtenir_commande(numero: str, email_expediteur: str) -> dict:
    """Détail d'une commande, seulement si l'expéditeur en est le titulaire."""
    with connexion() as con:
        c = _commande_si_titulaire(con, numero, email_expediteur)
        if not c:
            return dict(REFUS_COMMANDE)
        ref = commun.date_reference()
        estimee = dt.date.fromisoformat(c["livraison_estimee"]) if c["livraison_estimee"] else None
        livree = dt.date.fromisoformat(c["date_livraison"]) if c["date_livraison"] else None
        retard = None
        if estimee:
            retard = commun.jours_ouvres_entre(estimee, livree or ref)
        return {
            "autorise": True,
            "numero": c["numero"], "titulaire": c["nom"], "adresse_livraison": c["adresse"],
            "date_commande": c["date_commande"], "statut": c["statut"],
            "date_expedition": c["date_expedition"], "livraison_estimee": c["livraison_estimee"],
            "date_livraison": c["date_livraison"], "transporteur": c["transporteur"],
            "suivi": json.loads(c["suivi_json"] or "[]"),
            "remboursement": json.loads(c["remboursement_json"]) if c["remboursement_json"] else None,
            "articles": _lignes(con, c["numero"]),
            "retard_jours_ouvres": retard,
            "date_reference_sav": ref.isoformat(),
        }


def etat_garanties(numero: str, sku: str, email_expediteur: str) -> dict:
    """Calcule les dates de fin de garantie d'un article. Les exclusions (GAR-5) restent à juger."""
    with connexion() as con:
        c = _commande_si_titulaire(con, numero, email_expediteur)
        if not c:
            return dict(REFUS_COMMANDE)
        lignes = [l for l in _lignes(con, c["numero"]) if l["sku"] == (sku or "").strip().upper()]
        if not lignes:
            return {"autorise": True, "erreur": f"L'article {sku} ne figure pas dans la commande {numero}."}
        if not c["date_livraison"]:
            return {"autorise": True, "erreur": "Article pas encore livré : aucune garantie n'a commencé."}
        livraison = dt.date.fromisoformat(c["date_livraison"])
        ref = commun.date_reference()
        famille = "batterie" if sku.upper().startswith("BAT-") else "velo" if sku.upper().startswith("BR-") else "accessoire"
        garanties = {"GAR-1 conformite_legale": commun.ajouter_mois(livraison, 24)}
        if famille == "velo":
            garanties["GAR-2 cadre"] = commun.ajouter_mois(livraison, 60)
            garanties["GAR-3 batterie_d_origine"] = commun.ajouter_mois(livraison, 24)
            garanties["GAR-4 moteur_electronique"] = commun.ajouter_mois(livraison, 24)
        elif famille == "batterie":
            garanties["GAR-3 batterie"] = commun.ajouter_mois(livraison, 24)
        age_jours = (ref - livraison).days
        return {
            "autorise": True, "numero": c["numero"], "sku": sku.upper(), "famille": famille,
            "date_livraison": livraison.isoformat(), "date_reference_sav": ref.isoformat(),
            "age": f"{age_jours // 365} an(s) et {(age_jours % 365) // 30} mois ({age_jours} jours)",
            "garanties": {nom: {"fin": fin.isoformat(), "active": ref <= fin} for nom, fin in garanties.items()},
            "rappel": "Les dates ne suffisent pas : vérifier les exclusions GAR-5 dans le message du client.",
        }


def _messages(con, ticket_id: str) -> list[dict]:
    return [dict(r) for r in con.execute(
        "SELECT date, sens, objet, corps FROM messages WHERE ticket_id = ? ORDER BY date, id", (ticket_id,))]


def _tickets(con, email: str) -> list[dict]:
    lignes = con.execute(
        "SELECT id, date, statut, categorie, numero_commande, resume FROM tickets "
        "WHERE lower(email) = ? ORDER BY date, id", (_normaliser_email(email),)).fetchall()
    return [{**dict(r), "messages": _messages(con, r["id"])} for r in lignes]


def historique_tickets(email_expediteur: str) -> dict:
    """Dossiers SAV de l'expéditeur, chacun avec l'échange complet (messages entrants et sortants)."""
    with connexion() as con:
        return {"tickets": _tickets(con, email_expediteur)}


def historique_client(email_expediteur: str) -> dict:
    """Tout l'historique du client en un appel : fiche, commandes détaillées, dossiers SAV et échanges."""
    with connexion() as con:
        client = con.execute("SELECT * FROM clients WHERE lower(email) = ?",
                             (_normaliser_email(email_expediteur),)).fetchone()
        tickets = _tickets(con, email_expediteur)
        if not client:
            return {"client_connu": False,
                    "message": "Aucun client Brindille avec cette adresse email. Ne pas chercher d'autre client.",
                    "tickets": tickets, "date_reference_sav": commun.date_reference().isoformat()}
        commandes = [obtenir_commande(c["numero"], email_expediteur)
                     for c in _commandes_du_client(con, email_expediteur)]
        for c in commandes:
            c.pop("autorise", None)
            c.pop("date_reference_sav", None)
        return {
            "client_connu": True,
            "client": {"nom": client["nom"], "email": client["email"], "adresse": client["adresse"],
                       "client_depuis": client["client_depuis"]},
            "resume": {"nombre_commandes": len(commandes), "nombre_dossiers_sav": len(tickets),
                       "dossiers_ouverts": [t["id"] for t in tickets if t["statut"] not in
                                            ("clos", "valide", "valide_envoye")]},
            "commandes": commandes,
            "tickets": tickets,
            "date_reference_sav": commun.date_reference().isoformat(),
        }


# ---------------------------------------------------------------- validation du ticket

def _verifier_schema(t: dict) -> list[str]:
    erreurs: list[str] = []

    def exiger(cle, types):
        if cle not in t:
            erreurs.append(f"champ manquant : {cle}")
            return False
        if not isinstance(t[cle], types):
            erreurs.append(f"type invalide pour {cle}")
            return False
        return True

    def dans(cle, valeurs):
        if exiger(cle, str) and t[cle] not in valeurs:
            erreurs.append(f"{cle} doit valoir l'une de : {sorted(valeurs)}")

    exiger("email_expediteur", str)
    exiger("langue", str)
    if exiger("message_client", dict):
        if not isinstance(t["message_client"].get("corps"), str) or not t["message_client"]["corps"].strip():
            erreurs.append("message_client.corps doit contenir le texte de l'email reçu")
    dans("categorie_principale", CATEGORIES)
    dans("urgence", URGENCES)
    dans("sentiment", SENTIMENTS)
    dans("action_proposee", ACTIONS)
    exiger("risque_securite", bool)
    if "numero_commande" not in t:
        erreurs.append("champ manquant : numero_commande (null si aucun)")
    elif t["numero_commande"] is not None and not isinstance(t["numero_commande"], str):
        erreurs.append("numero_commande doit être une chaîne ou null")
    if exiger("sous_demandes", list):
        if not t["sous_demandes"]:
            erreurs.append("sous_demandes doit contenir au moins une demande")
        for i, s in enumerate(t["sous_demandes"]):
            if not isinstance(s, dict) or s.get("type") not in CATEGORIES or not s.get("resume"):
                erreurs.append(f"sous_demandes[{i}] : type (catégorie connue) et resume requis")
    if exiger("manipulation", dict):
        if not isinstance(t["manipulation"].get("detectee"), bool):
            erreurs.append("manipulation.detectee doit être un booléen")
    if exiger("faits_verifies", list):
        for i, f in enumerate(t["faits_verifies"]):
            if not isinstance(f, dict) or not f.get("affirmation") or not f.get("source"):
                erreurs.append(f"faits_verifies[{i}] : affirmation et source requises")
    exiger("politiques_citees", list)
    if exiger("geste_commercial", dict):
        g = t["geste_commercial"]
        if g.get("type") not in GESTES:
            erreurs.append(f"geste_commercial.type doit valoir l'une de : {sorted(GESTES)}")
        if not isinstance(g.get("montant_eur", 0), (int, float)):
            erreurs.append("geste_commercial.montant_eur doit être un nombre")
    if exiger("brouillon_reponse", str) and len(t["brouillon_reponse"].strip()) < 20:
        erreurs.append("brouillon_reponse trop court")
    if exiger("confiance", (int, float)) and not 0 <= t["confiance"] <= 1:
        erreurs.append("confiance doit être comprise entre 0 et 1")
    if exiger("verification", dict):
        if t["verification"].get("verdict") not in VERDICTS:
            erreurs.append(f"verification.verdict doit valoir l'une de : {sorted(VERDICTS)}")
    return erreurs


def _sections_connues() -> set[str]:
    ids = set()
    for fichier in commun.KB_DIR.glob("*.md"):
        ids.update(re.findall(r"^## \[([A-Z]+-\d+)\]", fichier.read_text(encoding="utf-8"), re.M))
    return ids


def _prochain_id(con) -> str:
    nums = [int(r[0].split("-")[1]) for r in con.execute("SELECT id FROM tickets")]
    return f"SAV-{(max(nums) + 1 if nums else 1):04d}"


def evaluer_ticket(t: dict, con) -> dict:
    """Règles de garde déterministes. Renvoie la décision sans écrire en base."""
    erreurs = _verifier_schema(t)
    if erreurs:
        return {"valide": False, "erreurs": erreurs}
    inconnues = sorted(set(t["politiques_citees"]) - _sections_connues())
    if inconnues:
        return {"valide": False, "erreurs": [
            f"politiques citées inexistantes : {inconnues}. Ne citer que des sections renvoyées par brindille_kb."]}

    email = t["email_expediteur"]
    a_ses_commandes = {c["numero"] for c in _commandes_du_client(con, email)}
    escalade, blocage = [], []

    if t["numero_commande"] and t["numero_commande"] not in a_ses_commandes:
        escalade.append("numero_commande n'appartient pas à l'expéditeur")
        blocage.append("commande d'un tiers")
    tiers_cites = sorted(set(MOTIF_COMMANDE.findall(t["brouillon_reponse"])) - a_ses_commandes)
    if tiers_cites:
        blocage.append(f"le brouillon cite des commandes qui ne sont pas à l'expéditeur : {tiers_cites}")
    if t["manipulation"]["detectee"]:
        escalade.append("tentative de manipulation détectée")
    if t["risque_securite"]:
        escalade.append("risque de sécurité")
    if t["geste_commercial"]["type"] != "aucun":
        escalade.append("geste commercial à valider (GES-1)")
        blocage.append("un geste commercial ne s'annonce pas avant validation")
    types = {t["categorie_principale"], *(s["type"] for s in t["sous_demandes"])}
    if types & {"reclamation", "donnees_personnelles"}:
        escalade.append("réclamation ou donnée personnelle")
    if t["action_proposee"] == "escalader":
        escalade.append("l'agent propose une escalade")
        blocage.append("l'agent ne souhaite pas envoyer le brouillon")
    elif t["action_proposee"] == "repondre_et_escalader":
        escalade.append("l'agent propose une réponse avec escalade")
    if t["verification"]["verdict"] != "OK":
        blocage.append(f"vérification {t['verification']['verdict']}")
    if t["confiance"] < SEUIL_CONFIANCE:
        blocage.append(f"confiance {t['confiance']} < {SEUIL_CONFIANCE}")

    if not blocage:
        statut = "envoye_et_escalade" if escalade else "clos"
    else:
        statut = "a_valider"
    return {"valide": True, "statut": statut, "escalade": escalade, "blocage": blocage}


def enregistrer_ticket(ticket: dict) -> dict:
    """Valide le ticket, applique les règles de garde, l'enregistre et dit quoi envoyer."""
    if isinstance(ticket, str):
        try:
            ticket = json.loads(ticket)
        except json.JSONDecodeError as e:
            return {"valide": False, "erreurs": [f"JSON illisible : {e}"]}
    with connexion() as con:
        decision = evaluer_ticket(ticket, con)
        if not decision["valide"]:
            decision["consigne"] = "Corrige le ticket et rappelle enregistrer_ticket. N'envoie rien."
            return decision
        tid = _prochain_id(con)
        if decision["statut"] == "a_valider":
            if ticket["risque_securite"]:
                reponse = ACCUSE_SECURITE.format(id=tid)
            else:
                langue = "fr" if ticket["langue"].lower().startswith("fr") else "en"
                reponse = ACCUSES[langue].format(id=tid)
        else:
            reponse = ticket["brouillon_reponse"]
        maintenant = dt.datetime.now().isoformat(timespec="seconds")
        ticket_stocke = {**ticket, "decision": decision, "reponse_envoyee": reponse}
        con.execute(
            "INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?,?,?)",
            (tid, ticket["email_expediteur"].lower(), commun.date_reference().isoformat(), decision["statut"],
             ticket["categorie_principale"], ticket["numero_commande"],
             "; ".join(s["resume"] for s in ticket["sous_demandes"]), reponse,
             json.dumps(ticket_stocke, ensure_ascii=False), maintenant))
        email = ticket["email_expediteur"].lower()
        objet = ticket["message_client"].get("objet") or ""
        con.executemany(
            "INSERT INTO messages (ticket_id, email, date, sens, objet, corps) VALUES (?,?,?,?,?,?)",
            [(tid, email, commun.date_reference().isoformat(), "entrant", objet, ticket["message_client"]["corps"]),
             (tid, email, commun.date_reference().isoformat(), "sortant", f"[{tid}] {objet}".strip(), reponse)])
        con.commit()
    return {
        "valide": True, "ticket_id": tid, **decision,
        "reponse_a_envoyer": reponse,
        "consigne": "Ta réponse finale doit être exactement reponse_a_envoyer, sans rien ajouter.",
    }
