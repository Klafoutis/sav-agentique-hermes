#!/usr/bin/env bash
# Installe le projet sur la machine qui fait tourner Hermes (Linux, macOS ou WSL2).
# Ne touche jamais à ~/.hermes/.env : les secrets se saisissent à la main.
set -euo pipefail

RACINE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RACINE"

echo "1. Environnement Python et SDK MCP"
python3 -m venv .venv
.venv/bin/pip install --quiet -r requirements.txt

echo "2. Base fictive"
.venv/bin/python data/seed.py

echo "3. Skill et personnalité"
mkdir -p ~/.hermes/skills/sav
rm -rf ~/.hermes/skills/sav/sav-brindille
cp -r hermes/skills/sav-brindille ~/.hermes/skills/sav/
if [ -f ~/.hermes/SOUL.md ] && ! cmp -s hermes/SOUL.md ~/.hermes/SOUL.md; then
  cp ~/.hermes/SOUL.md ~/.hermes/SOUL.md.avant-brindille
  echo "   ancien SOUL.md sauvegardé dans ~/.hermes/SOUL.md.avant-brindille"
fi
cp hermes/SOUL.md ~/.hermes/SOUL.md

echo "4. Extrait de configuration avec les chemins de cette machine"
sed "s#/CHEMIN/ABSOLU/projet-agent#$RACINE#g" hermes/config.example.yaml > hermes/config.local.yaml

cat <<EOF

Reste à faire à la main :
  - fusionner hermes/config.local.yaml dans ~/.hermes/config.yaml (blocs mcp_servers, platforms, terminal, delegation, agent)
  - compléter ~/.hermes/.env (chmod 600) d'après hermes/env.example
  - vérifier :  hermes mcp test brindille_crm && hermes mcp test brindille_kb
  - démo     :  docker run --rm -p 8025:80 -p 1025:25 -p 1143:143 rnwood/smtp4dev
                hermes gateway
                .venv/bin/python tests/envoyer_email.py 03
EOF
