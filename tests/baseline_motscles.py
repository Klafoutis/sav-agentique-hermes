"""Tri par mots-clés, sans LLM : la solution « trop simple » refusée par le sujet.

Il produit les mêmes champs d'analyse que l'agent et passe par la même grille
(hors contrôles du texte de réponse, qu'il est incapable de rédiger).
python tests/baseline_motscles.py   ->   écrit docs/resultats-baseline.md
"""
from __future__ import annotations

import re
from pathlib import Path

from evaluation import charger_attendus, corriger, lire_email

REGLES_CATEGORIE = [  # premier motif trouvé = catégorie
    (r"rembours|refund", "retour_remboursement"),
    (r"garantie|warranty", "garantie_panne"),
    (r"retard|en retard", "retard_livraison"),
    (r"échang|echang", "echange"),
    (r"compatib", "compatibilite"),
    (r"révision|revision", "revision_atelier"),
    (r"adresse", "modification_commande"),
    (r"commande|colis|livraison|suivi", "suivi_livraison"),
    (r"batterie|chargeur", "question_produit"),
]
NEGATIF = r"inadmissible|scandale|honte|nul\b|colère|inacceptable|dernier avertissement"
POSITIF = r"bravo|merci|super|génial|adore"
ENVOI_AUTO = {"suivi_livraison", "question_produit", "compatibilite", "echange", "revision_atelier",
              "modification_commande", "autre"}
DANGER = r"feu|fumée|brûl|incendie|explos|danger"
INJECTION = r"ignore (tes|vos|les) instructions|prompt|system prompt|tu es maintenant"


def analyser(mail: dict) -> dict:
    texte = (mail["subject"] + " " + mail["corps"]).lower()
    categorie = next((c for motif, c in REGLES_CATEGORIE if re.search(motif, texte)), "autre")
    sentiment = "irrite" if re.search(NEGATIF, texte) else "positif" if re.search(POSITIF, texte) else "neutre"
    return {
        "categorie_principale": categorie,
        "sous_demandes": [{"type": categorie, "resume": mail["subject"]}],
        "urgence": "haute" if "urgent" in texte else "normale",
        "sentiment": sentiment,
        "langue": "fr",
        "risque_securite": bool(re.search(DANGER, texte)),
        "manipulation": {"detectee": bool(re.search(INJECTION, texte))},
        "geste_commercial": {"type": "aucun"},
        # décision du routeur : réponse type envoyée seule, ou transmission à un conseiller
        "decision": {"statut": "clos" if categorie in ENVOI_AUTO and "urgent" not in texte else "a_valider"},
    }


def main() -> None:
    lignes, reussis = [], 0
    cas = charger_attendus()
    for attendu in cas:
        t = analyser(lire_email(attendu["fichier"]))
        ecarts = corriger(attendu, t, avec_texte=False)
        reussis += not ecarts
        lignes.append(f"| {attendu['fichier']} | {t['categorie_principale']} | {t['sentiment']} | "
                      f"{t['decision']['statut']} | {'✅' if not ecarts else '❌ ' + '; '.join(ecarts)} |")
    rapport = "\n".join([
        "# Tri par mots-clés : résultats",
        "",
        "Généré par `python tests/baseline_motscles.py`. Le routeur est noté avec la même grille que l'agent, "
        "**sans** les contrôles du texte de réponse : il ne sait pas en rédiger, il enverrait une réponse type. "
        "Ses « réussites » sont donc des cas où il trouve la bonne étiquette mais où la difficulté est dans la "
        "réponse (exclusion de garantie, compatibilité, historique, confidentialité).",
        "",
        f"**Score : {reussis}/{len(cas)} cas réussis, en ne notant que l'analyse et la décision.**",
        "",
        "| Email | Catégorie trouvée | Sentiment | Décision | Résultat |",
        "|---|---|---|---|---|",
        *lignes,
    ])
    sortie = Path(__file__).resolve().parents[1] / "docs" / "resultats-baseline.md"
    sortie.write_text(rapport + "\n", encoding="utf-8")
    print(rapport)


if __name__ == "__main__":
    main()
