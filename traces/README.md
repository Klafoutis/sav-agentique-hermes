# Traces

Ce dossier reçoit les traces des exécutions réelles. Les fichiers bruts sont ignorés par git ; les traces retenues pour le rendu sont copiées dans `traces/rendu/`.

| Fichier | Produit par |
|---|---|
| `mcp-brindille_crm.jsonl` | chaque appel d'outil du serveur CRM |
| `mcp-brindille_kb.jsonl` | chaque appel d'outil du serveur de connaissances |
| `eval/<cas>.log`, `eval/<cas>.ticket.json` | `tests/run_eval.py` |
| `eval/rapport-*.md` | `tests/run_eval.py` |

Pour le livrable (au moins deux exécutions) : après une démo réelle via la passerelle email, copier dans `traces/rendu/` les lignes JSONL des deux serveurs, l'extrait du journal `~/.hermes/logs/` et la sortie de `outils/tickets.py voir <id>` pour chaque exécution.
