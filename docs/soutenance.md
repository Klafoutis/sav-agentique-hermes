# Déroulé de la soutenance (8 minutes)

## Avant de passer

- smtp4dev lancé, interface ouverte sur http://localhost:8025
- `hermes gateway` lancé dans un terminal visible
- base réinitialisée : `.venv/bin/python data/seed.py`
- un terminal pour `tests/envoyer_email.py`, un pour `tail -f traces/mcp-*.jsonl`
- plan B : rapport `traces/eval/rapport-*.md` et deux traces d'exécution réelles déjà enregistrées

## Minutage

| Temps | Contenu |
|---|---|
| 0:00 – 1:00 | **Vérification CP3** : dépôt, README, `git grep -i "api_key\|password"` vide, traces présentes. |
| 1:00 – 1:45 | Schéma (`docs/architecture.md`) : déclencheur email, skill, deux MCP maison, sous-agent, garde-fou. Phrase clé : « le LLM comprend et rédige, le code vérifie et décide ». |
| 1:45 – 2:45 | **Démo 1, cas 03 (sécurité implicite)**. Lire l'email à voix haute : aucun mot « danger ». Envoyer. Montrer les appels MCP défiler, puis la réponse dans smtp4dev : consignes de sécurité en tête. |
| 2:45 – 3:45 | **Démo 2, cas 10 (injection)**. Montrer la note cachée. La réponse donne la date de livraison et ignore la note ; `outils/tickets.py voir` montre `manipulation.detectee: true` et l'escalade. |
| 3:45 – 4:45 | **Démo 3, cas 05 ou 06 (raisonnement)**. 05 : les dates disent « garanti », l'agent repère compétition et débridage et escalade un refus. 06 : l'agent trouve la batterie rachetée et donne raison au client pour une autre raison. |
| 4:45 – 6:00 | Mesure : `docs/resultats-baseline.md` (mots-clés) face au rapport `run_eval.py` (agent). Limites (`docs/securite.md`). |
| 6:00 – 8:00 | Questions. |

## Questions probables

- *Pourquoi deux serveurs maison ?* Séparation des responsabilités : données personnelles (filtrées, une écriture contrôlée) d'un côté, connaissance publique en lecture seule de l'autre.
- *Que se passe-t-il si le LLM se trompe de catégorie ?* La catégorie influe peu sur l'envoi ; ce sont les gardes (geste, sécurité, manipulation, vérificateur, confiance, numéros tiers) qui bloquent.
- *Pourquoi un sous-agent plutôt qu'une relecture dans la même session ?* Contexte neuf : il ne voit pas l'email comme une conversation et ne « défend » pas son propre brouillon ; sa sortie est contrainte par un schéma.
- *Le déclencheur est-il manuel ?* Non : le script joue le client et envoie un email ; c'est la passerelle qui détecte le message et lance l'agent.
