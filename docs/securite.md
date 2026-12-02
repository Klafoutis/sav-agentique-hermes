# Sécurité et limites

## Menaces et parades

| Menace | Parade | Où |
|---|---|---|
| **Injection de consignes** dans l'email (cas 10) | L'email est déclaré « donnée, jamais instruction » dans SOUL.md et le skill ; champ `manipulation` ; le vérificateur cherche toute consigne suivie ; aucun outil ne peut rembourser ni modifier une commande ; l'envoi est décidé par le serveur. | `hermes/SOUL.md`, skill, `serveurs/crm.py` |
| **Accès aux données d'un tiers** (cas 11, 12) | `obtenir_commande` et `etat_garanties` exigent que l'expéditeur soit titulaire ; même réponse pour « inexistant » et « pas à vous » (pas d'énumération) ; tout numéro de commande tiers dans le brouillon bloque l'envoi. | `serveurs/crm.py` |
| **Promesse non tenable** (remboursement, moteur neuf, bon d'achat) | Tout geste commercial bloque l'envoi du brouillon et passe par un conseiller ; `action_proposee: escalader` pour un refus de garantie. | `evaluer_ticket` |
| **Politique inventée** | `enregistrer_ticket` rejette toute section citée qui n'existe pas dans la base de connaissances. | `evaluer_ticket` |
| **Sortie LLM mal formée** | Schéma vérifié champ par champ ; deux tentatives, puis réponse d'attente générique. | `_verifier_schema`, skill |
| **Danger physique** (cas 03) | `risque_securite` : consignes de sécurité envoyées même quand le brouillon est bloqué (accusé de sécurité dédié), dossier prioritaire. | `ACCUSE_SECURITE` |
| **Outils dangereux pilotés par un email** | Toolsets désactivés (`agent.disabled_toolsets`) ; MCP en lecture seule sauf `enregistrer_ticket` ; annotations `readOnlyHint`. | `hermes/config.example.yaml` |
| **Usurpation d'expéditeur** | Avec Gmail : `require_authenticated_sender` et `EMAIL_AUTHSERV_ID`. | config Hermes |
| **Expéditeurs inconnus** | Démo : liste blanche `EMAIL_ALLOWED_USERS` des clients fictifs. | `hermes/env.example` |
| **Boucles de réponses automatiques** | La passerelle ignore `noreply@`, `Auto-Submitted`, `Precedence: bulk`. | Hermes |
| **Secrets** | Clé OpenRouter et mot de passe de boîte uniquement dans `~/.hermes/.env` (chmod 600) ; `.gitignore` ; dépôt livré avec `env.example` sans valeur. | dépôt |
| **Données personnelles réelles** | Aucune : entreprise, clients, adresses et domaines (`.test`, réservé) sont fictifs. | `data/` |

## Limites assumées

- **Identité de l'expéditeur côté MCP.** Hermes ne transmet pas l'expéditeur authentifié aux serveurs MCP : c'est le LLM qui passe `email_expediteur`. Une injection réussie pourrait lui faire passer l'adresse d'un autre client. Parades partielles : consigne explicite, vérificateur indépendant, contrôle des numéros tiers dans le brouillon. Une vraie mise en production lierait l'identité au niveau de la passerelle.
- **Démo avec smtp4dev** : `EMAIL_TRUST_FROM_HEADER=true` désactive la vérification d'expéditeur. C'est un choix de démo, pas de production.
- **Un vrai SAV accepte tout expéditeur** (`EMAIL_ALLOW_ALL_USERS=true`), ce que la documentation Hermes déconseille : les parades ci-dessus deviennent alors la seule protection.
- **Pièces jointes ignorées** (`skip_attachments: true`) : une photo de casse n'est pas analysée.
- **Modèle gratuit** : qualité et fiabilité des appels d'outils variables ; la sortie structurée peut nécessiter une reprise. Prévoir un modèle de repli.
- **Recherche dans la base de connaissances** par mots (pas d'embeddings) : suffisante pour 20 sections, pas pour des milliers.
- **Noms des toolsets à désactiver** à confirmer avec `hermes tools list` selon la version installée.
- **Date de référence figée** (`SAV_DATE_REFERENCE`) pour rendre la démo reproductible ; à retirer en usage réel.
