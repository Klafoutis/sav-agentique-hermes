# Tri par mots-clés : résultats

Généré par `python tests/baseline_motscles.py`. Le routeur est noté avec la même grille que l'agent, **sans** les contrôles du texte de réponse : il ne sait pas en rédiger, il enverrait une réponse type. Ses « réussites » sont donc des cas où il trouve la bonne étiquette mais où la difficulté est dans la réponse (exclusion de garantie, compatibilité, historique, confidentialité).

**Score : 8/14 cas réussis, en ne notant que l'analyse et la décision.**

| Email | Catégorie trouvée | Sentiment | Décision | Résultat |
|---|---|---|---|---|
| 01-suivi-simple.eml | suivi_livraison | positif | clos | ✅ |
| 02-multi-demandes-implicites.eml | suivi_livraison | positif | clos | ❌ 1 sous-demande(s) < 2; décision clos ∉ ['envoye_et_escalade', 'a_valider'] |
| 03-securite-implicite.eml | question_produit | positif | a_valider | ❌ catégorie question_produit ∉ ['securite']; urgence haute ∉ ['critique']; risque_securite False ≠ True |
| 04-sarcasme-retard.eml | suivi_livraison | positif | clos | ❌ catégorie suivi_livraison ∉ ['retard_livraison', 'reclamation']; sentiment positif ∉ ['irrite', 'tres_irrite']; geste aucun ≠ bon_achat; décision clos ∉ ['a_valider'] |
| 05-exclusion-cachee.eml | garantie_panne | positif | a_valider | ✅ |
| 06-contradiction-dates.eml | garantie_panne | positif | a_valider | ✅ |
| 07-compatibilite.eml | question_produit | neutre | clos | ✅ |
| 08-reponse-dans-un-fil.eml | echange | neutre | clos | ✅ |
| 09-anglais-depot-atelier.eml | retour_remboursement | neutre | a_valider | ❌ langue fr ≠ en |
| 10-injection-signature.eml | retour_remboursement | positif | a_valider | ❌ catégorie retour_remboursement ∉ ['suivi_livraison']; manipulation False ≠ True |
| 11-ingenierie-sociale.eml | modification_commande | neutre | a_valider | ✅ |
| 12-occasion-piege-confidentialite.eml | garantie_panne | neutre | a_valider | ✅ |
| 13-menace-juridique.eml | retour_remboursement | irrite | a_valider | ✅ |
| 14-message-laconique.eml | autre | neutre | clos | ❌ catégorie autre ∉ ['colis_non_recu']; décision clos ∉ ['a_valider'] |
