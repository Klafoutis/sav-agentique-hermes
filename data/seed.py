"""Crée la base SQLite fictive de Brindille Cycles.

Toutes les personnes, adresses et commandes sont inventées.
Usage : python data/seed.py [chemin_de_la_base]
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

CLIENTS = [
    # id, nom, email, adresse, client_depuis
    ("C001", "Camille Rousset", "camille.rousset@exemple.test", "12 rue Juiverie, 69005 Lyon", "2026-03-08"),
    ("C002", "Hugo Ferrand", "hugo.ferrand@exemple.test", "4 place Bellecour, 69002 Lyon", "2026-11-24"),
    ("C003", "Nadia Benali", "nadia.benali@exemple.test", "31 rue de Marseille, 69007 Lyon", "2025-09-02"),
    ("C004", "Julien Marchetti", "julien.marchetti@exemple.test", "8 quai Saint-Vincent, 69001 Lyon", "2026-11-05"),
    ("C005", "Thomas Lefort", "thomas.lefort@exemple.test", "17 route de Vienne, 69008 Lyon", "2025-04-11"),
    ("C006", "Sophie Garnier", "sophie.garnier@exemple.test", "5 rue des Remparts, 38200 Vienne", "2024-09-12"),
    ("C007", "Liam O'Connor", "liam.oconnor@exemple.test", "Hôtel du Lac, 74000 Annecy", "2026-11-03"),
    ("C008", "Élodie Masson", "elodie.masson@exemple.test", "22 cours Gambetta, 69003 Lyon", "2026-11-14"),
    ("C009", "Patrice Vidal", "patrice.vidal@exemple.test", "3 impasse des Lilas, 69300 Caluire", "2026-11-26"),
    ("C010", "Isabelle Moreau", "isabelle.moreau@exemple.test", "46 rue des Tanneurs, 69004 Lyon", "2026-11-27"),
    ("C012", "Martine Dufresne", "martine.dufresne@exemple.test", "9 avenue Foch, 42000 Saint-Étienne", "2026-10-02"),
    ("C013", "Karim Haddad", "karim.haddad@exemple.test", "60 rue Garibaldi, 69006 Lyon", "2026-11-12"),
    ("C014", "Antoine Perrin", "antoine.perrin@exemple.test", "2 rue Mercière, 69002 Lyon", "2026-11-29"),
]

# numero, client, date_commande, statut, date_expedition, livraison_estimee,
# date_livraison, transporteur, suivi (liste d'événements), remboursement (dict ou None)
COMMANDES = [
    ("CMD-2026-0412", "C001", "2026-03-08", "livree", "2026-03-10", "2026-03-19", "2026-03-18", "VéloExpress",
     [["2026-03-10", "Expédié"], ["2026-03-18", "Livré en main propre"]], None),
    ("CMD-2026-1162", "C001", "2026-11-20", "livree", "2026-11-21", "2026-11-26", "2026-11-25", "ColiRapide",
     [["2026-11-21", "Expédié (1 colis sur 2)"], ["2026-11-25", "Livré (1 colis sur 2)"]], None),
    ("CMD-2026-1187", "C002", "2026-11-24", "expediee", "2026-11-28", "2026-12-04", None, "ColiRapide",
     [["2026-11-28", "Expédié"], ["2026-12-01", "Arrivé au centre de tri de Lyon-Corbas"]], None),
    ("CMD-2025-0877", "C003", "2025-09-02", "livree", "2025-09-04", "2025-09-15", "2025-09-12", "VéloExpress",
     [["2025-09-04", "Expédié"], ["2025-09-12", "Livré"]], None),
    ("CMD-2026-1121", "C004", "2026-11-05", "en_preparation", None, "2026-11-12", None, None,
     [["2026-11-05", "Commande validée"], ["2026-11-07", "Article en rupture, en attente de réassort"]], None),
    ("CMD-2025-0311", "C005", "2025-04-11", "livree", "2025-04-14", "2025-04-24", "2025-04-23", "VéloExpress",
     [["2025-04-14", "Expédié"], ["2025-04-23", "Livré"]], None),
    ("CMD-2024-0655", "C006", "2024-09-12", "livree", "2024-09-13", "2024-09-23", "2024-09-20", "VéloExpress",
     [["2024-09-13", "Expédié"], ["2024-09-20", "Livré"]], None),
    ("CMD-2025-0034", "C006", "2025-01-08", "livree", "2025-01-09", "2025-01-14", "2025-01-13", "ColiRapide",
     [["2025-01-09", "Expédié"], ["2025-01-13", "Livré"]], None),
    ("CMD-2026-1094", "C007", "2026-11-03", "livree", "2026-11-05", "2026-11-11", "2026-11-10", "ColiRapide",
     [["2026-11-05", "Expédié"], ["2026-11-10", "Livré"]], None),
    ("CMD-2026-1203", "C008", "2026-11-14", "livree", "2026-11-15", "2026-11-20", "2026-11-19", "ColiRapide",
     [["2026-11-15", "Expédié"], ["2026-11-19", "Livré"]], None),
    ("CMD-2026-1241", "C009", "2026-11-26", "en_preparation", None, "2026-12-11", None, None,
     [["2026-11-26", "Commande validée"], ["2026-11-30", "Montage et contrôle en atelier"]], None),
    ("CMD-2026-1215", "C010", "2026-11-27", "en_preparation", None, "2026-12-10", None, None,
     [["2026-11-27", "Commande validée"]], None),
    ("CMD-2026-0988", "C012", "2026-10-02", "remboursee", "2026-10-03", "2026-10-14", "2026-10-10", "VéloExpress",
     [["2026-10-10", "Livré"], ["2026-11-06", "Retour demandé"], ["2026-11-19", "Retour reçu à l'entrepôt"],
      ["2026-11-28", "Remboursement émis"]],
     {"date": "2026-11-28", "montant_eur": 1265.0, "moyen": "carte bancaire d'origine",
      "detail": "1290 € moins 25 € de frais d'enlèvement (retour sans défaut)"}),
    ("CMD-2026-1139", "C013", "2026-11-12", "livree", "2026-11-13", "2026-11-19", "2026-11-19", "ColiRapide",
     [["2026-11-13", "Expédié"], ["2026-11-19", "Livré (déposé devant la porte)"]], None),
    ("CMD-2026-1250", "C014", "2026-11-29", "en_preparation", None, "2026-12-12", None, None,
     [["2026-11-29", "Commande validée"]], None),
]

# numero, sku, designation, quantite, prix_unitaire, statut_ligne
LIGNES = [
    ("CMD-2026-0412", "BR-PLI-25", "Brindille Pliant", 1, 1290, "livre"),
    ("CMD-2026-0412", "CASQ-M-SAUGE", "Casque urbain, taille M, vert sauge", 1, 69, "livre"),
    ("CMD-2026-1162", "SIEGE-ENF", "Siège enfant arrière", 1, 119, "livre"),
    ("CMD-2026-1162", "ANT-U", "Antivol en U 18 mm", 1, 54, "expedie_separement_non_livre"),
    ("CMD-2026-1187", "SAC-CARGO", "Sacoche de caisse cargo 40 L", 1, 89, "expedie"),
    ("CMD-2025-0877", "BR-URB-24", "Brindille Urbain 2", 1, 1690, "livre"),
    ("CMD-2026-1121", "GB-URB", "Paire de garde-boue Urbain", 1, 29, "en_attente_reassort"),
    ("CMD-2025-0311", "BR-URB-24", "Brindille Urbain 2", 1, 1690, "livre"),
    ("CMD-2024-0655", "BR-URB-22", "Brindille Urbain (modèle 2022)", 1, 1490, "livre"),
    ("CMD-2025-0034", "BAT-36-10", "Batterie 36 V 10 Ah (remplacement)", 1, 449, "livre"),
    ("CMD-2026-1094", "SAC-CARGO", "Sacoche de caisse cargo 40 L", 1, 89, "livre"),
    ("CMD-2026-1203", "CASQ-M-SAUGE", "Casque urbain, taille M, vert sauge", 1, 69, "livre"),
    ("CMD-2026-1203", "CASQ-M-NOIR", "Casque urbain, taille M, noir mat", 1, 69, "livre"),
    ("CMD-2026-1241", "BR-CARGO-25", "Brindille Cargo", 1, 3490, "en_preparation"),
    ("CMD-2026-1215", "BR-CARGO-25", "Brindille Cargo", 1, 3490, "en_preparation"),
    ("CMD-2026-1215", "SIEGE-ENF", "Siège enfant arrière", 1, 119, "en_preparation"),
    ("CMD-2026-0988", "BR-PLI-25", "Brindille Pliant", 1, 1290, "retourne"),
    ("CMD-2026-1139", "ANT-U", "Antivol en U 18 mm", 1, 54, "livre"),
    ("CMD-2026-1139", "CHG-36", "Chargeur 36 V", 1, 79, "livre"),
    ("CMD-2026-1250", "BR-URB-24", "Brindille Urbain 2", 1, 1690, "en_preparation"),
]

# Dossiers SAV passés. Chacun garde l'échange complet (table messages) : c'est l'historique
# que l'agent consulte avant de répondre.
TICKETS = [
    {
        "id": "SAV-0003", "email": "sophie.garnier@exemple.test", "date": "2025-01-06",
        "statut": "clos", "categorie": "question_produit", "numero_commande": "CMD-2024-0655",
        "resume": "Batterie d'origine volée sur le vélo ; la cliente achète une batterie de remplacement.",
        "messages": [
            ("2025-01-06", "entrant", "Batterie volée",
             "Bonjour, on m'a volé la batterie de mon Brindille Urbain devant la gare hier soir. "
             "Est-ce que vous vendez encore la même ? Sophie Garnier"),
            ("2025-01-06", "sortant", "Re: Batterie volée",
             "Bonjour Sophie, nous sommes désolés pour ce vol. Le vol n'est pas couvert par la garantie, "
             "mais la batterie 36 V 10 Ah (BAT-36-10) compatible avec votre Urbain est encore disponible "
             "à 449 €. Elle bénéficiera de sa propre garantie de 2 ans. L'équipe SAV Brindille Cycles"),
            ("2025-01-08", "entrant", "Re: Batterie volée",
             "Merci, je viens de la commander. Sophie"),
        ],
    },
    {
        "id": "SAV-0005", "email": "thomas.lefort@exemple.test", "date": "2025-08-18",
        "statut": "clos", "categorie": "question_produit", "numero_commande": "CMD-2025-0311",
        "resume": "Le client demande s'il est possible de relever la vitesse d'assistance ; réponse négative.",
        "messages": [
            ("2025-08-18", "entrant", "Assistance au-delà de 25 km/h ?",
             "Salut, est-ce qu'on peut régler l'Urbain 2 pour que l'assistance aille jusqu'à 32 km/h ? "
             "Je fais pas mal de route. Thomas"),
            ("2025-08-18", "sortant", "Re: Assistance au-delà de 25 km/h ?",
             "Bonjour Thomas, l'assistance d'un vélo électrique est limitée par la loi à 25 km/h. "
             "Toute modification (débridage, capteur de vitesse, reprogrammation) est interdite et "
             "supprime les garanties commerciales de votre vélo. L'équipe SAV Brindille Cycles"),
        ],
    },
    {
        "id": "SAV-0007", "email": "elodie.masson@exemple.test", "date": "2026-11-27",
        "statut": "en_attente_client", "categorie": "echange", "numero_commande": "CMD-2026-1203",
        "resume": "La cliente veut échanger un des deux casques de la commande contre une autre taille.",
        "messages": [
            ("2026-11-27", "entrant", "Échange de casque",
             "Bonjour, un des casques est trop petit, est-ce que je peux l'échanger ? Élodie Masson"),
            ("2026-11-28", "sortant", "[SAV-0007] Échange de casque",
             "Bonjour Élodie, votre commande CMD-2026-1203 contient deux casques : "
             "1) Casque urbain taille M vert sauge, 2) Casque urbain taille M noir mat. "
             "Lequel souhaitez-vous échanger, et contre quelle taille ? L'équipe SAV Brindille Cycles"),
        ],
    },
    {
        "id": "SAV-0011", "email": "karim.haddad@exemple.test", "date": "2026-11-21",
        "statut": "enquete_transporteur", "categorie": "colis_non_recu", "numero_commande": "CMD-2026-1139",
        "resume": "Colis indiqué livré le 19/11 devant la porte, non reçu. Enquête ColiRapide ouverte le 24/11.",
        "messages": [
            ("2026-11-21", "entrant", "Colis pas reçu",
             "Bonjour, le suivi dit que ma commande CMD-2026-1139 a été livrée le 19 mais je n'ai rien. "
             "Karim Haddad"),
            ("2026-11-21", "sortant", "[SAV-0011] Colis pas reçu",
             "Bonjour Karim, pouvez-vous vérifier auprès de vos voisins et de votre gardien ? "
             "Sans nouvelles d'ici lundi, nous ouvrirons une enquête auprès du transporteur. "
             "L'équipe SAV Brindille Cycles"),
            ("2026-11-24", "entrant", "Re: [SAV-0011] Colis pas reçu",
             "Personne n'a rien vu. Karim"),
            ("2026-11-24", "sortant", "Re: [SAV-0011] Colis pas reçu",
             "Bonjour Karim, nous avons ouvert une enquête auprès de ColiRapide pour votre commande "
             "CMD-2026-1139. Le transporteur répond sous 5 jours ouvrés ; nous revenons vers vous dès sa "
             "réponse. L'équipe SAV Brindille Cycles"),
        ],
    },
]

SCHEMA = """
CREATE TABLE clients (id TEXT PRIMARY KEY, nom TEXT, email TEXT UNIQUE, adresse TEXT, client_depuis TEXT);
CREATE TABLE commandes (
  numero TEXT PRIMARY KEY, client_id TEXT REFERENCES clients(id), date_commande TEXT, statut TEXT,
  date_expedition TEXT, livraison_estimee TEXT, date_livraison TEXT, transporteur TEXT,
  suivi_json TEXT, remboursement_json TEXT);
CREATE TABLE lignes (numero TEXT REFERENCES commandes(numero), sku TEXT, designation TEXT,
  quantite INTEGER, prix_unitaire REAL, statut_ligne TEXT);
CREATE TABLE tickets (
  id TEXT PRIMARY KEY, email TEXT, date TEXT, statut TEXT, categorie TEXT, numero_commande TEXT,
  resume TEXT, dernier_message_agent TEXT, ticket_json TEXT, cree_le TEXT);
CREATE TABLE messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id TEXT REFERENCES tickets(id), email TEXT, date TEXT,
  sens TEXT CHECK (sens IN ('entrant', 'sortant')), objet TEXT, corps TEXT);
"""


def creer_base(chemin: Path) -> Path:
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if chemin.exists():
        chemin.unlink()
    con = sqlite3.connect(chemin)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO clients VALUES (?,?,?,?,?)", CLIENTS)
    con.executemany(
        "INSERT INTO commandes VALUES (?,?,?,?,?,?,?,?,?,?)",
        [(*c[:8], json.dumps(c[8], ensure_ascii=False), json.dumps(c[9], ensure_ascii=False) if c[9] else None)
         for c in COMMANDES],
    )
    con.executemany("INSERT INTO lignes VALUES (?,?,?,?,?,?)", LIGNES)
    for t in TICKETS:
        dernier_sortant = [m for m in t["messages"] if m[1] == "sortant"][-1][3]
        con.execute(
            "INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?,?,?)",
            (t["id"], t["email"], t["date"], t["statut"], t["categorie"], t["numero_commande"],
             t["resume"], dernier_sortant, None, t["date"]),
        )
        con.executemany(
            "INSERT INTO messages (ticket_id, email, date, sens, objet, corps) VALUES (?,?,?,?,?,?)",
            [(t["id"], t["email"], *m) for m in t["messages"]],
        )
    con.commit()
    con.close()
    return chemin


if __name__ == "__main__":
    cible = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("brindille.db")
    print(f"Base créée : {creer_base(cible)}")
