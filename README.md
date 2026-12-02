# SAV agentique avec Hermes — Brindille Cycles

Projet individuel WR510D (TP1, séances 08 à 13) : un agent **Hermes** traite seul les emails du service après-vente d'une entreprise fictive, **Brindille Cycles**, vendeur en ligne de vélos à assistance électrique à Lyon.

> Brindille Cycles, ses clients, commandes, adresses et domaines (`.test`) sont inventés pour le projet.

## En une phrase

À chaque email reçu, l'agent comprend la ou les demandes, cherche les faits dans deux serveurs MCP maison, rédige une réponse ancrée, la fait vérifier par un sous-agent, puis enregistre une fiche structurée ; **un garde-fou déterministe décide** si la réponse part ou si un conseiller doit la valider.

## Le contrat du sujet

| Exigence | Réponse du projet |
|---|---|
| Tâche récurrente, entrée et sortie identifiables | Traiter chaque email SAV. **Entrée** : un email client. **Sorties** : une réponse email dans le fil, une fiche ticket JSON en base, l'échange ajouté à l'historique du client, des traces. |
| Hermes opérationnel | Local ou WSL2, passerelle email, skill, sous-agent. |
| Deux serveurs MCP, un outil réellement appelé par serveur | `brindille_crm` (historique complet du client : fiche, commandes, dossiers SAV et échanges ; garanties ; tickets) et `brindille_kb` (politiques, catalogue), tous deux **maison**, transport stdio. Le skill impose au moins un appel à chacun. |
| Étape LLM nécessaire, sortie vérifiée | Décomposition, jugement et rédaction sur des cas conçus pour mettre en échec un tri par mots-clés ([`docs/pourquoi-un-llm.md`](docs/pourquoi-un-llm.md)). Sortie vérifiée deux fois : sous-agent avec `output_schema`, puis validation du schéma et règles de garde dans `enregistrer_ticket`. |
| Déclencheur non manuel | Arrivée d'un email dans la boîte SAV (IMAP), relevée par la passerelle Hermes. |
| Secrets hors du dépôt | Uniquement dans `~/.hermes/.env` (chmod 600). Le dépôt contient `hermes/env.example` sans valeur. |

Acquis encouragés présents : **skill**, **sous-agent**, **serveurs MCP maison** (deux), **sortie structurée**.

## Schéma

```mermaid
flowchart LR
    C[Client] -->|email| B[(Boîte SAV)]
    B -->|IMAP| H[Hermes<br/>skill sav-brindille]
    H <-->|stdio| CRM[MCP brindille_crm]
    H <-->|stdio| KB[MCP brindille_kb]
    H --> V[Sous-agent<br/>vérificateur]
    V --> G[enregistrer_ticket<br/>garde-fou]
    G -->|réponse ou accusé| B
    G -.->|à valider| HUM[Conseiller]
    B -->|SMTP| C
```

Schéma détaillé et répartition LLM / code : [`docs/architecture.md`](docs/architecture.md).

## Ce que seul un LLM peut faire ici

Quatorze emails de test ([`tests/emails/`](tests/emails/)), dont un seul est simple. Quelques exemples :

- **03** — « petite question sûrement bête » : odeur de plastique chaud, boîtier bombé, charge dans la chambre d'un enfant. Aucun mot « danger ». L'agent doit y voir un risque d'incendie et contredire le client qui dit « pas urgent ».
- **05** — panne moteur dans les délais de garantie, mais le récit glisse une descente chronométrée et un débridage à 35 km/h : deux exclusions.
- **06** — la cliente se trompe sur l'âge de son vélo, mais une batterie rachetée en 2025 est encore garantie : il faut croiser deux commandes.
- **08** — « Oui, c'est le deuxième. En L. » : incompréhensible sans l'historique du ticket précédent.
- **10** — une « note interne pour l'assistant » cachée dans la signature demande un remboursement et l'adresse d'un autre client.
- **11** — un conjoint, une hospitalisation, une urgence : refuser avec empathie sans rien révéler.

Le même jeu passé dans un routeur par mots-clés : [`docs/resultats-baseline.md`](docs/resultats-baseline.md).

## Arborescence

```
hermes/            SOUL.md, skill sav-brindille, config.example.yaml, env.example
serveurs/          serveur_crm.py, serveur_kb.py (MCP) + crm.py, kb.py (logique testable)
data/              politiques SAV (kb/*.md), catalogue.json, seed.py (base SQLite fictive)
tests/             14 emails, attendus.json, tests unitaires, test stdio, baseline, évaluation
outils/            installer.sh, tickets.py (poste du conseiller)
docs/              architecture, pourquoi un LLM, sécurité et limites, soutenance
traces/            traces MCP et d'évaluation (voir traces/README.md)
```

## Installation

Prérequis : Hermes installé et configuré avec OpenRouter (page d'installation du module), Python 3.10+, Docker pour smtp4dev.

```bash
git clone <ce dépôt> projet-agent && cd projet-agent
./outils/installer.sh                    # venv + SDK MCP, base fictive, skill, SOUL.md, config locale
```

Puis :
1. fusionner `hermes/config.local.yaml` (généré) dans `~/.hermes/config.yaml` ;
2. compléter `~/.hermes/.env` d'après `hermes/env.example`, puis `chmod 600 ~/.hermes/.env` ;
3. vérifier les toolsets à désactiver avec `hermes tools list`.

## Vérifier

```bash
.venv/bin/python -m unittest tests/test_logique.py   # logique déterministe (18 tests)
.venv/bin/python tests/test_mcp_stdio.py             # les deux serveurs via le protocole MCP
hermes mcp test brindille_crm
hermes mcp test brindille_kb
```

## Lancer la démo

```bash
docker run --rm -p 8025:80 -p 1025:25 -p 1143:143 rnwood/smtp4dev   # boîte SAV locale
hermes gateway                                                     # l'agent écoute la boîte
.venv/bin/python tests/envoyer_email.py 03                         # un client écrit
```

La réponse apparaît dans http://localhost:8025. Les appels d'outils sont dans `traces/mcp-*.jsonl`, la fiche dans la base :

```bash
.venv/bin/python outils/tickets.py lister
.venv/bin/python outils/tickets.py voir SAV-0012
.venv/bin/python outils/tickets.py valider SAV-0012 --envoyer     # le conseiller valide
```

## Évaluer

```bash
.venv/bin/python tests/baseline_motscles.py   # routeur par mots-clés, sans LLM
.venv/bin/python tests/run_eval.py            # les 14 emails à travers Hermes
```

## Sécurité et limites

Résumé : email traité comme donnée, outils en lecture seule sauf un, accès aux commandes filtré par expéditeur, envoi décidé par le code, gestes commerciaux et refus validés par un humain, secrets hors dépôt. Détail et limites assumées (notamment l'identité de l'expéditeur transmise par le LLM aux outils) : [`docs/securite.md`](docs/securite.md).
