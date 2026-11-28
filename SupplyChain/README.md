# Aufgabe 3.1 – Supply Chain Vulnerability (OWASP LLM04)

Dieser Ordner enthält die Umsetzung der Projektaufgabe 3.1 für die Ableitungsrechner-API aus
**Aufgabe 1.1 «DevOps lokal»** (FastAPI + SymPy, `DevOps/`) und **Aufgabe 1.2 «DevOps cloud»**
(Deployment von GitHub auf Render, `https://ableitung.onrender.com`).

## 1. Ausgangslage: Wo ist unsere Supply Chain angreifbar?

Der deployte Dienst besteht aus wenig eigenem Code (`main.py`, `ableitung.py`), aber aus vielen
fremden Bausteinen. Diese kommen auf verschiedenen Wegen in die Anwendung:

| Glied der Kette | Risiko | Beispiel |
|---|---|---|
| **PyPI-Pakete** (fastapi, uvicorn, pydantic, sympy + 11 transitive Pakete) | Bekannte Schwachstellen (CVEs), kompromittierte oder ausgetauschte Pakete, Typosquatting | Ein Angreifer veröffentlicht eine manipulierte Version eines Pakets |
| **Transitive Abhängigkeiten** | In `requirements.txt` stehen nur 4 Pakete, installiert werden aber 15. Die übrigen 11 waren **nicht gepinnt** und wurden bei jedem Render-Build neu aufgelöst | `starlette`, `pydantic-core`, `anyio` … ändern sich ohne unser Wissen |
| **Eigene Artefakte** (Code, Requirements, Datensätze) | Kleine, unauffällige Änderung bei gleichem Dateinamen und gleicher Version (Beispiel aus den Folien) | `ableitung.py` wird im Repo/Build leicht verändert |
| **Build in der Cloud** (Render installiert bei jedem Deploy neu) | Was lokal getestet wurde, ist nicht zwingend das, was in der Cloud läuft | Neue Paketversion zwischen Test und Deploy |

## 2. Gewählte Überprüfungen und Begründung

Weil das Projekt ein kleiner Python-Webservice ohne eigenes Modell-Training und ohne eigenes
Container-Image ist, passen vor allem Prüfungen der **Abhängigkeiten** und der **Integrität der
Artefakte**. Container-Scans (z. B. Trivy) oder Modell-Signaturen (z. B. Sigstore für Modellgewichte)
wären hier nicht sinnvoll, weil es weder ein Dockerfile noch eigene Modellgewichte gibt.

### 2.1 Hash-Pinning aller Abhängigkeiten (`requirements.lock`)
- Mit `uv pip compile --generate-hashes` werden **alle 15 Pakete inkl. transitiver** auf eine
  exakte Version festgelegt und mit den SHA-256-Hashes der offiziellen PyPI-Dateien versehen.
- Bei `pip install --require-hashes -r SupplyChain/requirements.lock` bricht die Installation ab,
  sobald ein heruntergeladenes Paket nicht genau diesen Hash hat.
- **Begründung:** Schützt gegen ausgetauschte oder manipulierte Pakete und macht die lokale
  Umgebung (1.1) und das Cloud-Deployment (1.2) **reproduzierbar identisch**.

### 2.2 Schwachstellen-Scan (SCA) mit `pip-audit`
- Prüft jedes Paket im Lockfile gegen die PyPI Advisory Database / OSV auf bekannte CVEs.
- **Begründung:** Das ist die direkteste Massnahme gegen LLM04 «verwundbare Komponenten».
  Da neue CVEs auch für unveränderte Pakete veröffentlicht werden, läuft der Scan zusätzlich
  wöchentlich (siehe 2.5).
- Ergebnis aktuell: **keine bekannten Schwachstellen** (`reports/pip-audit.md`).

### 2.3 SBOM (Software Bill of Materials) mit CycloneDX
- `reports/sbom.cdx.json` listet alle Komponenten mit Version, Paket-URL (purl) und Hashes.
- **Begründung:** Wird später eine neue Schwachstelle bekannt, sieht man sofort, ob und wo
  das Paket verwendet wird. Die SBOM ist ein Standardformat und kann in Tools wie Dependency-Track
  eingelesen werden.

### 2.4 SHA-256-Hash-Manifest der eigenen Artefakte
- `artefakt_hashes.sha256` enthält die SHA-256-Werte von Code, Requirements, Lockfile und den
  Datensätzen aus der AzureML-Aufgabe (bei ML-Systemen gehören Datensätze ebenfalls zu den
  deploybaren Artefakten, siehe Folie «Hashes für Modell-Artefakte»).
- Das Format ist kompatibel zu `sha256sum -c`, also auch ohne unser Skript prüfbar.
- **Begründung:** Erkennt genau das Szenario aus den Folien: Datei heisst gleich, ist aber
  verändert. Bereits ein einziges Leerzeichen wird erkannt – siehe `reports/manipulationstest.txt`.

### 2.5 Kontinuierliche Prüfung in der Pipeline (GitHub Actions + Dependabot)
- `github/workflows/supply-chain.yml` (aktiv unter `.github/workflows/` im Repo-Root) führt bei
  jedem Push, jedem Pull Request und **jeden Montag** automatisch aus:
  1. Hash-Manifest prüfen, 2. prüfen, ob das Lockfile zu `requirements.txt` passt,
  3. Installation mit `--require-hashes`, 4. `pip-audit`, 5. SBOM erzeugen und als Build-Artefakt ablegen.
- `github/dependabot.yml` (aktiv unter `.github/dependabot.yml`) erstellt wöchentlich Pull Requests
  für Sicherheits-Updates der Pakete und GitHub Actions.
- **Begründung:** Die Aufgabe verlangt eine *kontinuierliche* Überprüfung. Da Render direkt aus
  dem GitHub-Repo deployt (Aufgabe 1.2), ist GitHub der richtige Ort dafür: Ein roter Check zeigt
  vor dem Deployment, dass etwas nicht stimmt.
- **Empfehlung für Render:** Build-Command auf
  `pip install --require-hashes -r SupplyChain/requirements.lock` umstellen, damit auch in der
  Cloud nur die geprüften Pakete installiert werden.

## 3. Ausführen

Voraussetzung: Python 3 und [`uv`](https://docs.astral.sh/uv/) (startet pip-audit und cyclonedx-py
ohne separate Installation). Alle Befehle im Projekt-Root ausführen:

```bash
python SupplyChain/supply_chain_check.py all      # Hashes prüfen + pip-audit + SBOM
python SupplyChain/supply_chain_check.py verify   # nur Artefakt-Hashes prüfen
python SupplyChain/supply_chain_check.py lock     # Lockfile nach Änderung an requirements.txt neu erzeugen
python SupplyChain/supply_chain_check.py hashes   # Hash-Manifest nach gewollter Änderung neu schreiben
```

Ohne Skript (wie in den Folien):

```bash
sha256sum -c SupplyChain/artefakt_hashes.sha256                       # Linux
shasum -a 256 -c SupplyChain/artefakt_hashes.sha256                   # Mac
```

## 4. Hash des Abgabe-ZIPs

```bash
python SupplyChain/abgabe_zip.py
```

Das Skript packt das gesamte Projekt (alle Aufgaben, ohne `.venv`, `.env`, Caches) in
`Abgabe_AIOps_Miro_Blenke.zip`, berechnet den SHA-256-Hash und schreibt ihn in
`Abgabe_AIOps_Miro_Blenke.zip.sha256`. Dieser Hash wird an roman.brun@fhnw.ch geschickt.
Nach dem Hashen darf das ZIP nicht mehr verändert werden.

Gegenprüfung durch den Empfänger:

```powershell
(Get-FileHash .\Abgabe_AIOps_Miro_Blenke.zip -Algorithm SHA256).Hash -eq "<HASH>"
```
```bash
echo "<hash>  Abgabe_AIOps_Miro_Blenke.zip" | shasum -a 256 -c -
```

## 5. Dateien in diesem Ordner

| Datei | Zweck |
|---|---|
| `Aufgabenstellung_3.1_Supply_Chain.pdf` | Aufgabenstellung |
| `supply_chain_check.py` | Lockfile, pip-audit, SBOM, Hash-Manifest erzeugen/prüfen |
| `requirements.lock` | Alle Abhängigkeiten gepinnt inkl. SHA-256-Hashes |
| `artefakt_hashes.sha256` | Erwartete Hashes der Projekt-Artefakte |
| `github/workflows/supply-chain.yml` | CI-Pipeline (Kopie von `.github/workflows/`) |
| `github/dependabot.yml` | Dependabot-Konfiguration (Kopie von `.github/`) |
| `abgabe_zip.py` | Abgabe-ZIP erstellen und hashen |
| `reports/pip-audit.md` | Ergebnis Schwachstellen-Scan |
| `reports/sbom.cdx.json` | SBOM im CycloneDX-Format |
| `reports/manipulationstest.txt` | Nachweis, dass eine Manipulation erkannt wird |
