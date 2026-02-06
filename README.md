# extraktionsprojekt_rfp

Pipeline fuer die Verarbeitung von RFP-Dokumenten mit Docling und strukturierter Extraktion via Instructor und Azure OpenAI.

## Struktur
- `cases/<RFP_ID>/docs` enthaelt alle Originaldokumente
- `cases/<RFP_ID>/processed` enthaelt Markdown und `summary.json`
- `cases/<RFP_ID>/outputs` enthaelt `extraction.json`

## Nutzung
- Vorverarbeitung: `python -m src.preprocessing.pipeline cases/RFP_001`
- Extraktion: `python -m src.extraction.extractor cases/RFP_001`

## Hinweis
Der Azure OpenAI Key ist fest in `src/config.py` hinterlegt und muss manuell ersetzt werden.
