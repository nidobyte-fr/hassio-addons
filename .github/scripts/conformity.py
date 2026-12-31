#!/usr/bin/env python3
"""Vérifie ce qui peut l'être du cahier des charges (https://github.com/nidobyte-fr/.github/blob/main/CAHIER_DES_CHARGES.md).

Les écarts connus sont dans .github/ecarts.txt : ils ne bloquent pas. Un nouvel
écart échoue ; un écart corrigé mais encore listé échoue aussi, pour que la
liste reste juste.
"""
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
THIRD_PARTY = {"MicroOcppSimulator"}
# Fiche d'une app qui a son propre dépôt : ni code ni construction ici.
CARD_FILES = ("README.md", "DOCS.md", "CHANGELOG.md", "icon.png", "logo.png", "translations/fr.yaml", "translations/en.yaml")
FILES = ("Dockerfile", "run.sh", "docker-compose.yml", "README.md", "DOCS.md", "CHANGELOG.md",
         "icon.png", "logo.png", "translations/fr.yaml", "translations/en.yaml", "tests")


def lines(path: Path) -> set[str]:
    rows = (line.split("#")[0].strip() for line in path.read_text(encoding="utf-8").splitlines())
    return {row for row in rows if row}


def config_of(app: Path) -> dict | None:
    for name in ("config.yaml", "config.json"):
        if (app / name).exists():
            return yaml.safe_load((app / name).read_text(encoding="utf-8"))
    return None


def host_ports(app: Path) -> list[int]:
    path = app / "docker-compose.yml"
    if not path.exists():
        return []
    services = yaml.safe_load(path.read_text(encoding="utf-8"))["services"].values()
    return [int(str(port).split(":")[0]) for service in services for port in service.get("ports", [])]


def check(root: Path) -> set[str]:
    """Écarts trouvés, sous la forme « App : règle »."""
    found: set[str] = set()
    dev_only = lines(root / ".github/dev-only.txt")
    images = {t["image"].rpartition(":")[0].rpartition("/")[2]: t["image"].rpartition(":")[2]
              for t in json.loads((root / "portainer/templates.json").read_text(encoding="utf-8"))["templates"]}
    ports: dict[int, str] = {}
    dev_catalog = json.loads((root / "repository.json").read_text(encoding="utf-8"))["name"].endswith("(dev)")
    for app in sorted(path for path in root.iterdir() if path.is_dir()):
        config = config_of(app)
        if config is None or app.name in THIRD_PARTY:
            continue
        slug, version = config["slug"], str(config["version"])
        image = str(config.get("image", "")).rpartition("/")[2]
        experimental = config.get("stage") == "experimental"

        def gap(rule: str) -> None:
            found.add(f"{app.name} : {rule}")

        card = bool(image) and not (app / "Dockerfile").exists()
        for name in CARD_FILES if card else FILES:
            if not (app / name).exists():
                gap(f"fichier {name}")
        marks = [str(config["name"]).endswith("(dev)"), str(config.get("panel_title", "(dev)" if dev_catalog else "")).endswith("(dev)"),
                 (config.get("environment") or {}).get("NIDOBYTE_BRANCH") == "dev"]
        if any(mark != dev_catalog for mark in marks):
            gap("repère de la branche dev")
        if not image:
            gap("image publiée")
        if set(config.get("arch", [])) != {"amd64", "aarch64"}:
            gap("architectures amd64 et aarch64")
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            gap("version MAJEUR.MINEUR.CORRECTIF")
        if (app / "CHANGELOG.md").exists():
            first = re.search(r"^## v?(\S+)", (app / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
            if not first or first.group(1) != version:
                gap("version en tête du CHANGELOG")
        if not card and "HEALTHCHECK" not in (app / "Dockerfile").read_text(encoding="utf-8"):
            gap("HEALTHCHECK")
        if not config.get("ingress"):
            gap("ingress")
        if f"{config.get('ingress_port')}/tcp" not in (config.get("ports") or {}):
            gap("port facultatif de la page")
        if "admin_password" not in (config.get("schema") or {}):
            gap("option admin_password")
        workflow = root / ".github/workflows" / f"{app.name.lower()}-build.yml"
        if card:
            if workflow.exists():
                gap("construction faite dans le dépôt de l'app")
        elif not workflow.exists() or "pytest" not in workflow.read_text(encoding="utf-8"):
            gap("tests dans le workflow")
        if app.name in dev_only and not experimental:
            gap("stage experimental et dev-only.txt d'accord")
        if experimental and app.name not in dev_only and not re.search(rf"\({app.name}/\).*Bêta", (root / "README.md").read_text(encoding="utf-8")):
            gap("mention « Bêta » dans le README du dépôt")
        if experimental and (image in images or (root / "dockerhub" / f"{image}.md").exists()):
            gap("app expérimentale absente de Portainer et Docker Hub")
        if not experimental and image and images.get(image) != version:
            gap("version dans le catalogue Portainer")
        if not experimental and image and not (root / "dockerhub" / f"{image}.md").exists():
            gap("page Docker Hub")
        for port in host_ports(app):
            if port in ports:
                gap(f"port Docker {port} déjà pris")
            ports.setdefault(port, app.name)
    return found


def main() -> int:
    found = check(ROOT)
    # Une app réservée à dev est absente de main : ses écarts n'y comptent pas.
    known = {item for item in lines(ROOT / ".github/ecarts.txt") if (ROOT / item.split(" : ")[0]).is_dir()}
    for item in sorted(found - known):
        print(f"::error::{item} (voir le cahier des charges)")
    for item in sorted(known - found):
        print(f"::error file=.github/ecarts.txt::{item} : corrigé, retirer la ligne.")
    print(f"{len(found & known)} écart(s) connu(s), {len(found - known)} nouveau(x).")
    return 1 if found != known else 0


if __name__ == "__main__":
    sys.exit(main())
