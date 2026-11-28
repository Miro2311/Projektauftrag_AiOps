"""Erstellt das Abgabe-ZIP (gesamtes Projekt, alle Aufgaben) und dessen SHA-256-Hash.

Aufruf aus dem Projekt-Root:
    python SupplyChain/abgabe_zip.py

Ins ZIP kommen alle von Git verwalteten bzw. nicht ignorierten Dateien
(also ohne .venv, .env, __pycache__ ...). Der Hash wird zusaetzlich in
<zip>.sha256 abgelegt und muss an roman.brun@fhnw.ch geschickt werden.
WICHTIG: Das ZIP nach dem Hashen nicht mehr veraendern oder neu erzeugen.
"""

import hashlib
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ZIP = ROOT / "Abgabe_AIOps_Miro_Blenke.zip"

dateien = subprocess.run(
    ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
    cwd=ROOT, capture_output=True, text=True, check=True,
).stdout.splitlines()
dateien = sorted(d for d in dateien if not d.startswith("Abgabe_") and (ROOT / d).is_file())

with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
    for d in dateien:
        z.write(ROOT / d, d)

h = hashlib.sha256(ZIP.read_bytes()).hexdigest()
(ZIP.with_suffix(".zip.sha256")).write_text(f"{h}  {ZIP.name}\n", encoding="utf-8")

print(f"{len(dateien)} Dateien -> {ZIP.name}")
print(f"SHA-256: {h}")
print("Pruefen (Linux/Mac):  sha256sum -c " + ZIP.name + ".sha256")
print(f'Pruefen (PowerShell): (Get-FileHash .\\{ZIP.name} -Algorithm SHA256).Hash -eq "{h.upper()}"')
