#!/usr/bin/env python3
"""Cherche les failles élevées ou critiques déjà corrigées dans les images publiées.

Les images sont celles des fiches de main et de dev. Trivy lit le système de base
et les bibliothèques, et signale aussi un système que son éditeur ne suit plus.

  scan_images.py scan <rapport.json>     analyse, sans rien publier
  scan_images.py ticket <rapport.json>   ouvre, met à jour ou ferme le ticket
"""
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

TITLE = "Failles à corriger dans les images publiées"
BRANCHES = ("main", "dev")
MAX_ROWS = 40  # par image : un ticket GitHub est limité à 65 536 caractères


def run(*args: str) -> str:
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, text=True).stdout


def images() -> dict[str, list[str]]:
    """Image et version de chaque fiche, avec les branches qui la proposent."""
    found: dict[str, list[str]] = {}
    for branch in BRANCHES:
        for path in run("git", "ls-tree", "-r", "--name-only", f"origin/{branch}").splitlines():
            if path.count("/") == 1 and path.endswith(("/config.yaml", "/config.json")):
                config = yaml.safe_load(run("git", "show", f"origin/{branch}:{path}"))
                if config.get("image"):
                    found.setdefault(f"{config['image']}:{config['version']}", []).append(branch)
    return found


def summarize(report: dict) -> dict:
    """Une ligne par faille et par bibliothèque, les critiques d'abord."""
    rows = {(v["VulnerabilityID"], v["PkgName"], v["InstalledVersion"], v.get("FixedVersion", ""), v["Severity"],
             v.get("PkgPath") or ("système" if result.get("Class") == "os-pkgs" else result.get("Target", "?")))
            for result in report.get("Results") or [] for v in result.get("Vulnerabilities") or []}
    system = (report.get("Metadata") or {}).get("OS") or {}
    return {"system": f"{system.get('Family', '?')} {system.get('Name', '?')}", "ended": bool(system.get("EOSL")),
            "flaws": sorted(map(list, rows), key=lambda r: (r[4] != "CRITICAL", r[1], r[0]))}


def scan(image: str) -> dict:
    # Cache en mémoire : celui sur disque n'accepte qu'une analyse à la fois.
    return summarize(json.loads(run("trivy", "image", "--quiet", "--skip-db-update", "--cache-backend", "memory", "--scanners", "vuln", "--severity", "HIGH,CRITICAL",
                                    "--ignore-unfixed", "--format", "json", "--timeout", "10m", image)))


def keys(report: dict) -> list[str]:
    """Ce qui distingue un rapport d'un autre : sert à ne prévenir que du nouveau."""
    return sorted({f"{image.rpartition(':')[0]} {flaw[0]} {flaw[1]}" for image, r in report.items() for flaw in r["flaws"]}
                  | {f"{image.rpartition(':')[0]} {r['system']}" for image, r in report.items() if r["ended"]})


def body(report: dict) -> str:
    text = ["Analyse hebdomadaire des images publiées. Seules les failles élevées ou critiques qui ont déjà un "
            "correctif sont listées. À traiter selon le cahier des charges, §3 : tout de suite si l'app livrée est touchée."]
    for image, r in sorted(report.items()):
        if not r["flaws"] and not r["ended"]:
            continue
        text.append(f"\n### `{image}` ({', '.join(r['branches'])})\n")
        if r["ended"]:
            text.append(f"**{r['system']} n'est plus suivi par son éditeur** : ses failles ne sont plus corrigées.\n")
        if r["flaws"]:
            text += ["| Faille | Gravité | Bibliothèque | Installée | Corrigée dans | Emplacement |", "|---|---|---|---|---|---|"]
            text += [f"| {i} | {'critique' if s == 'CRITICAL' else 'élevée'} | {p} | {v} | {f} | {w} |" for i, p, v, f, s, w in r["flaws"][:MAX_ROWS]]
            if len(r["flaws"]) > MAX_ROWS:
                text.append(f"\nEt {len(r['flaws']) - MAX_ROWS} autres.")
    return "\n".join(text)


def ticket(report: dict) -> None:
    now = keys(report)
    marks = {key: hashlib.sha256(key.encode()).hexdigest()[:10] for key in now}
    issues = json.loads(run("gh", "issue", "list", "--state", "open", "--author", "app/github-actions", "--limit", "100", "--json", "number,title,body"))
    current = next((issue for issue in issues if issue["title"] == TITLE), None)
    if not now:
        if current:
            run("gh", "issue", "close", str(current["number"]), "--comment", "Plus aucune faille élevée ou critique à corriger.")
        return
    Path("ticket.md").write_text(f"{body(report)}\n\n<!-- connues : {' '.join(marks.values())} -->\n", encoding="utf-8")
    if not current:
        print(run("gh", "issue", "create", "--title", TITLE, "--body-file", "ticket.md"))
        return
    before = current["body"]
    run("gh", "issue", "edit", str(current["number"]), "--body-file", "ticket.md")
    new = [key for key in now if marks[key] not in before]
    if new:
        run("gh", "issue", "comment", str(current["number"]), "--body", "Nouveau cette semaine :\n\n" + "\n".join(f"- {key}" for key in new[:MAX_ROWS]))


def main() -> None:
    action, path = sys.argv[1], Path(sys.argv[2])
    if action == "ticket":
        ticket(json.loads(path.read_text(encoding="utf-8")))
        return
    found = images()
    run("trivy", "image", "--quiet", "--download-db-only")
    with ThreadPoolExecutor(3) as pool:
        report = {image: {**result, "branches": found[image]} for image, result in zip(found, pool.map(scan, found))}
    path.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
    for image, r in sorted(report.items()):
        print(f"{image} ({r['system']}{', plus suivi' if r['ended'] else ''}) : {len(r['flaws'])} faille(s)")
    print(body(report))


if __name__ == "__main__":
    main()
