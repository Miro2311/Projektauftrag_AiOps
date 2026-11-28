# Aufgabe 3.1 – Supply Chain (OWASP LLM04)

Geprüft wird die Ableitungsrechner-API aus 1.1/1.2 (FastAPI + SymPy, Deployment aus GitHub).
Es gibt kein Dockerfile und keine eigenen Modellgewichte. Deshalb liegt das Risiko bei den
PyPI-Paketen und den eigenen Dateien.

| Prüfung | Umsetzung | Begründung |
|---|---|---|
| Hash-Pinning | `requirements.lock`: alle 16 Pakete (auch die 12 transitiven) mit fester Version und SHA-256 | Manipulierte oder ausgetauschte Pakete werden bei `pip install --require-hashes` abgelehnt, lokal und in der Cloud wird dasselbe installiert |
| Schwachstellen-Scan | `pip-audit` gegen die OSV-/PyPI-Advisory-Datenbank | Findet bekannte CVEs in den Abhängigkeiten. Ergebnis: keine bekannten Schwachstellen |
| SBOM | CycloneDX-Stückliste aller Pakete | Bei einer neuen CVE ist sofort klar, ob das Projekt betroffen ist |
| Artefakt-Hashes | `artefakt_hashes.sha256` für Code, Requirements, Lockfile und AzureML-Datensätze | Erkennt Dateien, die gleich heissen, aber verändert wurden (schon ein einzelnes Leerzeichen) |
| Kontinuierlich | `.github/workflows/supply-chain.yml` bei jedem Push/PR und jeden Montag, dazu `.github/dependabot.yml` | Neue CVEs und ungeprüfte Paket-Updates fallen vor dem Deployment auf. Die Dependabot-PRs scheitern absichtlich, bis Lockfile und Hashes bewusst erneuert werden |

## Ausführen (im Projekt-Root, benötigt `uv`)

```bash
python SupplyChain/supply_chain_check.py all      # Hashes prüfen + pip-audit + SBOM (nach SupplyChain/reports/)
python SupplyChain/supply_chain_check.py lock     # Lockfile neu erzeugen
python SupplyChain/supply_chain_check.py hashes   # Hash-Manifest nach gewollter Änderung neu schreiben
```

## Abgabe-ZIP und Hash

Das ZIP enthält Projektdokumentation, Screenvideos und Projektpräsentation (Ordner `Abgabe_AIOps_Miro_Blenke`).

```bash
cd "Ai Operations" && zip -r Abgabe_AIOps_Miro_Blenke.zip Abgabe_AIOps_Miro_Blenke && sha256sum Abgabe_AIOps_Miro_Blenke.zip
```
