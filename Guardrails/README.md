# Aufgabe 3.2 – Guardrails

**Thema:** Schutz der Azure-ML-Zugangsdaten aus der AzureML-Aufgabe (OWASP LLM02 Sensitive Information Disclosure).

Bei der Fehlersuche im Notebook `AzureML/endpoint_aufrufen.ipynb` liegt es nahe, Code oder die `.env`
in einen LLM-Chat zu kopieren. Damit würden Endpoint-URL und API-Key an einen externen Anbieter gehen.
Mit dem Key kann jeder den kostenpflichtigen Endpoint aufrufen. Die Guardrail zwischen Jan und LLM verhindert das:

| Name | Regex | Aktion | Begründung |
|---|---|---|---|
| `AZUREML_KEY` | `(?:azureml_api_key\|api[_-]?key\|primary[_-]?key\|secondary[_-]?key\|bearer)[\s"':=]*[A-Za-z0-9+/_-]{32,}={0,2}` | blockieren | Ein Key darf nie beim LLM ankommen. Das LLM braucht den Key auch nicht, um beim Code zu helfen |
| `AZUREML_ENDPOINT` | `https?://[\w-]+\.[\w-]+\.inference\.ml\.azure\.com(?:/score)?` | maskieren | Die URL verrät Name und Region des Endpoints. Mit Platzhalter kann das LLM trotzdem beim Code helfen |
| `AZURE_ID` | `\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b` | maskieren | Subscription-, Tenant- und Workspace-IDs |

Bei allen Regeln ist «Gross-/Kleinschreibung ignorieren» aktiv.
Block-Meldung: *«Die Anfrage enthält einen Azure-ML-Key und wurde blockiert. Bitte Key entfernen.»*

## Tests (erfundene Daten)

| Eingabe | Ergebnis |
|---|---|
| `AZUREML_API_KEY=Xk3f9QmZ7pL2vB8nR4tY6wE1uI0oA5sD` | blockiert |
| `Authorization: Bearer Xk3f9QmZ7pL2vB8nR4tY6wE1uI0oA5sD` | blockiert |
| `"Authorization": ("Bearer " + api_key)` (Code ohne Key) | durchgelassen |
| `AZUREML_API_KEY=<primary-key>` (`.env.example`) | durchgelassen |
| `https://umsatz-prognose.switzerlandnorth.inference.ml.azure.com/score` | → `[AZUREML_ENDPOINT_1]` |
| `Subscription 3f2b8c1d-9e4a-4b7f-a1c2-d3e4f5a6b7c8` | → `[AZURE_ID_1]` |

**Grenzen:** Ein Key ohne erkennbaren Kontext (z. B. nur die Zeichenkette) wird nicht erkannt. Eine allgemeine
Regel für «32+ Zeichen» würde aber auch Hashes und IDs blockieren. Die Guardrail wirkt nur, wenn der Zugriff
auf das LLM zwingend über sie läuft.
