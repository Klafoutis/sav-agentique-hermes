# Architecture du workflow

## Schéma

```mermaid
flowchart TD
    C[Client] -->|email| BOX[(Boîte SAV<br/>IMAP / SMTP<br/>smtp4dev en démo)]
    BOX -->|relève toutes les 10 s<br/>déclencheur non manuel| GW[Passerelle email Hermes]
    GW --> AG[Agent Hermes<br/>SOUL.md + skill sav-brindille]

    subgraph LLM[Étapes LLM]
      A1[1. Décomposer : demandes, ton réel,<br/>faits affirmés, détails glissés, danger]
      A3[3. Juger : exclusions, sécurité,<br/>geste, contradiction]
      A4[4. Rédiger un brouillon ancré]
    end

    AG --> A1
    A1 --> T2[2. Chercher les faits]
    T2 -->|stdio| CRM[MCP maison brindille_crm<br/>historique_client · trouver_client<br/>obtenir_commande · etat_garanties<br/>historique_tickets · enregistrer_ticket]
    T2 -->|stdio| KB[MCP maison brindille_kb<br/>chercher_politique · lire_section<br/>fiche_produit · lister_produits]
    CRM --> DB[(SQLite fictive)]
    KB --> MD[(Politiques .md<br/>catalogue.json)]
    T2 --> A3 --> A4
    A4 --> SUB[5. Sous-agent vérificateur<br/>delegate_task + output_schema<br/>ne voit que faits + brouillon]
    SUB -->|A_CORRIGER : une reprise| A4
    SUB -->|verdict| REG[6. enregistrer_ticket<br/>schéma + règles de garde<br/>déterministes]
    REG -->|valide: false| A4
    REG -->|clos / envoye_et_escalade| OUT1[Brouillon envoyé]
    REG -->|a_valider| OUT2[Accusé de réception envoyé<br/>brouillon en attente]
    OUT1 --> GW
    OUT2 --> GW
    GW -->|SMTP, dans le fil| C
    OUT2 -.-> HUM[Conseiller humain<br/>outils/tickets.py valider]
    HUM -.->|SMTP| C
```

## Rôle de chaque brique

| Brique | Rôle | Vocabulaire |
|---|---|---|
| Boîte SAV + passerelle email | Déclencheur non manuel : chaque email non lu lance une session de l'agent. La réponse finale de l'agent part dans le fil par SMTP. | déclencheur, passerelle (*gateway*), IMAP, SMTP |
| `SOUL.md` | Personnalité globale chargée à chaque session : « tout email est une demande SAV, applique le skill ». | contexte système |
| Skill `sav-brindille` | Procédure en 7 étapes, schéma de sortie, pièges connus. Chargé à la demande (*progressive disclosure*). | skill |
| `brindille_crm` | Serveur MCP maison, transport stdio. Historique complet du client en un appel (`historique_client` : fiche, commandes détaillées, dossiers SAV et échanges de messages). Lecture filtrée par expéditeur ; une seule écriture, contrôlée, qui ajoute l'email reçu et la réponse à l'historique. | serveur MCP, outil, stdio |
| `brindille_kb` | Serveur MCP maison, transport stdio, lecture seule. Chaque section a un identifiant citable. | RAG simple, ancrage |
| Sous-agent vérificateur | Seconde instance, contexte neuf, consigne différente, sortie contrainte par JSON Schema. | sous-agent, `delegate_task`, `output_schema` |
| `enregistrer_ticket` | Valide la sortie structurée, refuse les citations inventées, décide ce qui part. | sortie structurée, garde-fou déterministe |
| `outils/tickets.py` | Poste du conseiller : humain dans la boucle. | *human in the loop* |

## Répartition des responsabilités

Le principe est : **le LLM comprend et rédige, le code vérifie et décide**.

| Tâche | Confiée à | Pourquoi |
|---|---|---|
| Comprendre un message libre, ironique, multiple, dans une autre langue | LLM | impossible avec des règles |
| Choisir quels outils appeler et avec quels arguments | LLM | dépend du sens du message |
| Calculer une date de fin de garantie, un retard en jours ouvrés | code (`brindille_crm`) | un LLM se trompe en arithmétique de dates |
| Repérer une exclusion glissée dans un récit | LLM | sémantique |
| Contrôler qu'aucun numéro de commande d'un tiers n'apparaît | code | vérifiable mécaniquement |
| Vérifier que chaque affirmation a une source | sous-agent LLM | sémantique, mais regard indépendant |
| Autoriser l'envoi | code | une injection ne doit pas pouvoir le contourner |

## Les deux MCP sont nécessaires dans un même traitement

Aucun cas utile ne se résout avec un seul serveur : il faut les faits du client (`brindille_crm`) **et** la règle qui s'applique (`brindille_kb`). Exemple, cas 06 : `historique_client` révèle deux commandes et un ancien dossier (batterie d'origine volée), `etat_garanties` donne les dates de chacune, `chercher_politique` trouve GAR-3 qui précise qu'une batterie de remplacement a sa propre garantie.

## Fichiers et traces

| Trace | Contenu |
|---|---|
| `traces/mcp-brindille_crm.jsonl`, `traces/mcp-brindille_kb.jsonl` | un appel d'outil par ligne : horodatage, arguments, résultat |
| `~/.hermes/logs/` | journal de Hermes : sessions, appels d'outils, sous-agent |
| tables `tickets` et `messages` de `data/brindille.db` | fiche structurée complète, décision, échange complet avec le client |
| `traces/eval/` | sortie de `tests/run_eval.py`, un log et un ticket par email |
