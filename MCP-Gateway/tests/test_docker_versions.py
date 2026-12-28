"""docker-compose.yml and the Portainer catalog follow the add-on version."""
import json
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[1]


def test_docker_files_use_the_addon_version():
    version = re.search(r'^\s*"?version"?:\s*"([^"]+)"', (APP / "config.yaml").read_text(encoding="utf-8"), re.M).group(1)
    assert f":-{version}}}" in (APP / "docker-compose.yml").read_text(encoding="utf-8")
    catalog = json.loads((APP.parent / "portainer" / "templates.json").read_text(encoding="utf-8"))
    assert f"ghcr.io/nidobyte-fr/mcp-gateway:{version}" in [t["image"] for t in catalog["templates"]]
