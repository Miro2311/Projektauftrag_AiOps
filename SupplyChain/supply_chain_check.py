"""Supply-Chain-Pruefungen fuer Aufgabe 1.1 / 1.2 (Ableitungsrechner-API).

Aufruf aus dem Projekt-Root:
    python SupplyChain/supply_chain_check.py all       # alles ausser "lock" und "hashes"
    python SupplyChain/supply_chain_check.py lock      # Lockfile mit Hashes neu erzeugen
    python SupplyChain/supply_chain_check.py audit     # bekannte Schwachstellen (pip-audit)
    python SupplyChain/supply_chain_check.py sbom      # SBOM (CycloneDX) erzeugen
    python SupplyChain/supply_chain_check.py hashes    # Hash-Manifest der Artefakte neu schreiben
    python SupplyChain/supply_chain_check.py verify    # Artefakte gegen Hash-Manifest pruefen

Benoetigt nur die Standardbibliothek; die Werkzeuge pip-audit, cyclonedx-py
und uv werden ueber "uvx" bzw. "uv" gestartet (siehe README.md).
"""

import hashlib
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # Projekt-Root
HERE = Path(__file__).resolve().parent  # SupplyChain/
REPORTS = HERE / "reports"

REQUIREMENTS = ROOT / "DevOps" / "requirements.txt"
LOCKFILE = HERE / "requirements.lock"
MANIFEST = HERE / "artefakt_hashes.sha256"

# Artefakte, deren Integritaet ueberwacht wird (Code, Abhaengigkeiten, Daten).
ARTEFAKTE = [
    "DevOps/Code/main.py",
    "DevOps/Code/ableitung.py",
    "DevOps/requirements.txt",
    "DevOps/requirements-dev.txt",
    "DevOps/test_api.py",
    "SupplyChain/requirements.lock",
    "AzureML/amazon_sales_daily.csv",
    "AzureML/amazon_sales_dataset.csv",
    "AzureML/requirements.txt",
]


def run(cmd: list[str]) -> int:
    print("$", " ".join(cmd))
    return subprocess.run(cmd, cwd=ROOT).returncode


def sha256(pfad: Path) -> str:
    h = hashlib.sha256()
    with pfad.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def lock() -> int:
    """Alle (auch transitive) Abhaengigkeiten exakt pinnen inkl. SHA-256-Hashes."""
    return run([
        "uv", "pip", "compile", str(REQUIREMENTS.relative_to(ROOT)),
        "--generate-hashes", "--universal", "--python-version", "3.12", "--quiet",
        "-o", str(LOCKFILE.relative_to(ROOT)),
    ])


def audit() -> int:
    """Bekannte Schwachstellen (PyPI Advisory DB / OSV) in allen Paketen suchen."""
    REPORTS.mkdir(exist_ok=True)
    cmd = [
        "uvx", "pip-audit", "-r", str(LOCKFILE.relative_to(ROOT)),
        "--require-hashes", "--disable-pip", "--desc", "-f", "markdown",
    ]
    print("$", " ".join(cmd))
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    ergebnis = res.stdout.strip() or "No known vulnerabilities found"
    if res.returncode not in (0, 1):  # 1 = Schwachstellen gefunden, sonst Werkzeugfehler
        ergebnis = "FEHLER beim Ausfuehren von pip-audit:\n" + res.stderr
    bericht = (
        f"# pip-audit Bericht ({datetime.now():%Y-%m-%d %H:%M})\n\n"
        f"Gepruefte Datei: `{LOCKFILE.relative_to(ROOT)}`\n\n{ergebnis}\n"
    )
    (REPORTS / "pip-audit.md").write_text(bericht, encoding="utf-8")
    print(ergebnis)
    return res.returncode


def sbom() -> int:
    """Software Bill of Materials im CycloneDX-Format erzeugen."""
    REPORTS.mkdir(exist_ok=True)
    return run([
        "uvx", "--from", "cyclonedx-bom", "cyclonedx-py", "requirements",
        str(LOCKFILE.relative_to(ROOT)), "--of", "JSON",
        "-o", str((REPORTS / "sbom.cdx.json").relative_to(ROOT)),
    ])


def hashes() -> int:
    """Hash-Manifest (Format kompatibel zu 'sha256sum -c') neu schreiben."""
    zeilen = [f"{sha256(ROOT / a)}  {a}" for a in ARTEFAKTE]
    MANIFEST.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print(f"{len(zeilen)} Hashes nach {MANIFEST.relative_to(ROOT)} geschrieben.")
    return 0


def verify() -> int:
    """Jedes Artefakt neu hashen und mit dem erwarteten Wert vergleichen."""
    fehler = 0
    for zeile in MANIFEST.read_text(encoding="utf-8").splitlines():
        erwartet, pfad = zeile.split(maxsplit=1)
        datei = ROOT / pfad
        ist = sha256(datei) if datei.exists() else "FEHLT"
        ok = ist == erwartet
        fehler += not ok
        print(f"[{'OK' if ok else 'MANIPULIERT'}] {pfad}")
    print("Alle Artefakte unveraendert." if not fehler else f"{fehler} Artefakt(e) abweichend!")
    return 1 if fehler else 0


BEFEHLE = {"lock": lock, "audit": audit, "sbom": sbom, "hashes": hashes, "verify": verify}

if __name__ == "__main__":
    befehl = sys.argv[1] if len(sys.argv) > 1 else "all"
    if befehl == "all":
        sys.exit(max(verify(), audit(), sbom()))
    if befehl not in BEFEHLE:
        sys.exit(f"Unbekannter Befehl '{befehl}'. Erlaubt: all, {', '.join(BEFEHLE)}")
    sys.exit(BEFEHLE[befehl]())
