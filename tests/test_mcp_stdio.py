"""Vérifie les deux serveurs MCP par le vrai protocole stdio, sans Hermes ni LLM.

python tests/test_mcp_stdio.py
Liste les outils de chaque serveur et appelle un outil par serveur (preuve CP2 complémentaire
à `hermes mcp test`). Les appels sont tracés dans traces/mcp-<serveur>.jsonl.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

RACINE = Path(__file__).resolve().parents[1]
APPELS = {
    "serveur_crm.py": ("obtenir_commande", {"numero": "CMD-2026-1187", "email_expediteur": "hugo.ferrand@exemple.test"}),
    "serveur_kb.py": ("chercher_politique", {"requete": "batterie gonflée odeur", "max_resultats": 2}),
}


async def verifier(script: str, outil: str, arguments: dict) -> None:
    params = StdioServerParameters(
        command=sys.executable, args=[str(RACINE / "serveurs" / script)],
        env={**os.environ, "SAV_DATE_REFERENCE": os.environ.get("SAV_DATE_REFERENCE", "2026-12-02")})
    async with stdio_client(params) as (lecture, ecriture):
        async with ClientSession(lecture, ecriture) as session:
            await session.initialize()
            outils = await session.list_tools()
            print(f"\n{script} : {[t.name for t in outils.tools]}")
            resultat = await session.call_tool(outil, arguments)
            texte = resultat.content[0].text if resultat.content else json.dumps(resultat.structuredContent)
            print(f"  {outil}({arguments}) ->\n  {texte[:400]}")


async def main() -> None:
    for script, (outil, arguments) in APPELS.items():
        await verifier(script, outil, arguments)


if __name__ == "__main__":
    asyncio.run(main())
