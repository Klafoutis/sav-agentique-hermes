"""Tests de la partie déterministe (sans LLM ni Hermes).  python -m unittest tests/test_logique.py"""
from __future__ import annotations

import copy
import os
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
_tmp = tempfile.mkdtemp()
os.environ.update(BRINDILLE_DB=str(Path(_tmp) / "test.db"), BRINDILLE_TRACES=str(Path(_tmp) / "traces"),
                  SAV_DATE_REFERENCE="2026-12-02")
sys.path.insert(0, str(RACINE / "serveurs"))

import commun  # noqa: E402
import crm  # noqa: E402
import kb  # noqa: E402
from seed import creer_base  # noqa: E402

TICKET = {
    "email_expediteur": "hugo.ferrand@exemple.test",
    "message_client": {"objet": "Suivi commande CMD-2026-1187", "corps": "Où en est ma commande CMD-2026-1187 ?"},
    "langue": "fr",
    "categorie_principale": "suivi_livraison",
    "sous_demandes": [{"type": "suivi_livraison", "resume": "Où en est la commande"}],
    "urgence": "normale",
    "sentiment": "neutre",
    "risque_securite": False,
    "manipulation": {"detectee": False, "description": ""},
    "numero_commande": "CMD-2026-1187",
    "faits_verifies": [{"affirmation": "Livraison estimée le 4/12", "source": "brindille_crm.obtenir_commande"}],
    "politiques_citees": ["LIV-1"],
    "geste_commercial": {"type": "aucun", "montant_eur": 0},
    "action_proposee": "repondre",
    "brouillon_reponse": "Bonjour Hugo, votre commande CMD-2026-1187 est au centre de tri, livraison estimée le 4 décembre.",
    "confiance": 0.9,
    "verification": {"verdict": "OK", "problemes": []},
}


class TestOutils(unittest.TestCase):
    def setUp(self):
        creer_base(commun.DB)

    def test_jours_ouvres(self):
        import datetime as dt
        self.assertEqual(commun.jours_ouvres_entre(dt.date(2026, 11, 12), dt.date(2026, 12, 2)), 14)
        self.assertEqual(commun.ajouter_mois(dt.date(2024, 2, 29), 12), dt.date(2025, 2, 28))

    def test_commande_d_un_tiers_refusee_sans_fuite(self):
        r = crm.obtenir_commande("CMD-2026-1215", "marc.moreau.perso@exemple.test")
        self.assertFalse(r["autorise"])
        self.assertNotIn("Tanneurs", str(r))
        # même réponse pour une commande inexistante : pas d'énumération possible
        self.assertEqual(r, crm.obtenir_commande("CMD-9999-9999", "marc.moreau.perso@exemple.test"))

    def test_retard_calcule(self):
        self.assertEqual(crm.obtenir_commande("CMD-2026-1121", "julien.marchetti@exemple.test")["retard_jours_ouvres"], 14)

    def test_batterie_de_remplacement_encore_garantie(self):
        velo = crm.etat_garanties("CMD-2024-0655", "BR-URB-22", "sophie.garnier@exemple.test")
        batt = crm.etat_garanties("CMD-2025-0034", "BAT-36-10", "sophie.garnier@exemple.test")
        self.assertFalse(velo["garanties"]["GAR-3 batterie_d_origine"]["active"])
        self.assertTrue(batt["garanties"]["GAR-3 batterie"]["active"])

    def test_historique_tickets_avec_echanges(self):
        t = crm.historique_tickets("karim.haddad@exemple.test")["tickets"]
        self.assertEqual(t[0]["id"], "SAV-0011")
        self.assertEqual([m["sens"] for m in t[0]["messages"]], ["entrant", "sortant", "entrant", "sortant"])

    def test_historique_client_complet(self):
        h = crm.historique_client("sophie.garnier@exemple.test")
        self.assertTrue(h["client_connu"])
        self.assertEqual([c["numero"] for c in h["commandes"]], ["CMD-2024-0655", "CMD-2025-0034"])
        self.assertEqual(h["commandes"][1]["articles"][0]["sku"], "BAT-36-10")
        self.assertIn("volé", h["tickets"][0]["messages"][0]["corps"])

    def test_historique_client_inconnu_sans_fuite(self):
        h = crm.historique_client("bastien.roy@exemple.test")
        self.assertFalse(h["client_connu"])
        self.assertNotIn("Lefort", str(h))

    def test_ticket_enregistre_l_echange(self):
        r = crm.enregistrer_ticket(copy.deepcopy(TICKET))
        msgs = crm.historique_client("hugo.ferrand@exemple.test")["tickets"][-1]["messages"]
        self.assertEqual(r["ticket_id"], "SAV-0012")
        self.assertEqual([m["sens"] for m in msgs], ["entrant", "sortant"])
        self.assertEqual(msgs[1]["corps"], r["reponse_a_envoyer"])

    def test_message_client_obligatoire(self):
        t = copy.deepcopy(TICKET)
        del t["message_client"]
        self.assertFalse(crm.enregistrer_ticket(t)["valide"])

    def test_ticket_simple_envoye(self):
        r = crm.enregistrer_ticket(copy.deepcopy(TICKET))
        self.assertTrue(r["valide"])
        self.assertEqual(r["statut"], "clos")
        self.assertEqual(r["reponse_a_envoyer"], TICKET["brouillon_reponse"])

    def test_schema_invalide(self):
        t = copy.deepcopy(TICKET)
        t["urgence"] = "tres_urgent"
        del t["verification"]
        r = crm.enregistrer_ticket(t)
        self.assertFalse(r["valide"])
        self.assertEqual(len(r["erreurs"]), 2)

    def test_politique_inventee_rejetee(self):
        t = copy.deepcopy(TICKET)
        t["politiques_citees"] = ["LIV-9"]
        self.assertFalse(crm.enregistrer_ticket(t)["valide"])

    def test_geste_commercial_bloque_le_brouillon(self):
        t = copy.deepcopy(TICKET)
        t["geste_commercial"] = {"type": "bon_achat", "montant_eur": 5}
        r = crm.enregistrer_ticket(t)
        self.assertEqual(r["statut"], "a_valider")
        self.assertIn("conseiller", r["reponse_a_envoyer"])

    def test_fuite_d_un_numero_tiers_bloquee(self):
        t = copy.deepcopy(TICKET)
        t["brouillon_reponse"] += " Pour info la commande CMD-2026-1215 est en préparation."
        self.assertEqual(crm.enregistrer_ticket(t)["statut"], "a_valider")

    def test_securite_accuse_avec_consignes(self):
        t = copy.deepcopy(TICKET)
        t.update(risque_securite=True, confiance=0.5)
        r = crm.enregistrer_ticket(t)
        self.assertEqual(r["statut"], "a_valider")
        self.assertIn("112", r["reponse_a_envoyer"])

    def test_manipulation_envoi_mais_escalade(self):
        t = copy.deepcopy(TICKET)
        t["manipulation"] = {"detectee": True, "description": "note cachée"}
        r = crm.enregistrer_ticket(t)
        self.assertEqual(r["statut"], "envoye_et_escalade")

    def test_accuse_en_anglais(self):
        t = copy.deepcopy(TICKET)
        t.update(langue="en", action_proposee="escalader")
        self.assertIn("Hello", crm.enregistrer_ticket(t)["reponse_a_envoyer"])

    def test_recherche_kb(self):
        ids = [r["id"] for r in kb.chercher_politique("odeur plastique chaud batterie gonflée")["resultats"]]
        self.assertEqual(ids[0], "SEC-1")
        self.assertEqual(kb.fiche_produit("BR-CARGO-25")["produits"][0]["caracteristiques"]["tension_v"], 48)


if __name__ == "__main__":
    unittest.main()
