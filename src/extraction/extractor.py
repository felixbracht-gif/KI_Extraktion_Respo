from __future__ import annotations  # Zukunftssichere Typen-Annotationen
import json  # JSON-Serialisierung der Ergebnisse
from pathlib import Path  # Pfad-Handling fuer Dateien
from typing import Any, Iterable  # Typen fuer Hilfsfunktionen
from instructor import from_openai  # Instructor-Wrapper fuer OpenAI
from openai import AzureOpenAI  # Azure OpenAI Client
from src.config import (  # Konfiguration importieren
    AZURE_OPENAI_API_KEY,  # Azure OpenAI Key
    AZURE_OPENAI_API_VERSION,  # API-Version
    AZURE_OPENAI_DEPLOYMENT,  # Deployment-Name
    AZURE_OPENAI_ENDPOINT,  # Endpoint
)  # Ende der Konfig-Imports
from src.extraction.schema import ExtractionResult, Requirement  # Modelle importieren

PROCESSED_DIR_NAME = "processed"  # Ordnername fuer Markdown
OUTPUTS_DIR_NAME = "outputs"  # Ordnername fuer Ergebnisse
OUTPUT_FILENAME = "extraction.json"  # Dateiname fuer Extraktion
MD_SUFFIX = ".md"  # Dateiendung fuer Markdown
ENCODING = "utf-8"  # Einheitliche Textkodierung
MAX_CHARS = 12000  # Maximale Zeichen pro Chunk
SYSTEM_PROMPT = (  # Systemprompt fuer Extraktion
    "Du bist ein Extraktionsassistent fuer RFP-Anforderungen."  # Systemanweisung
)  # Ende des Systemprompts
USER_PROMPT_PREFIX = (  # Prefix fuer den User-Prompt
    "Extrahiere alle Anforderungen aus dem folgenden Text."  # Einleitung
)  # Ende des Prefix


def chunk_text(text: str, max_chars: int) -> list[str]:  # Text in Chunks teilen
    if len(text) <= max_chars:  # Kurzer Text
        return [text]  # Ein Chunk reicht
    chunks: list[str] = []  # Ergebnisliste fuer Chunks
    start = 0  # Startindex fuer Chunking
    while start < len(text):  # Solange Text uebrig ist
        end = min(start + max_chars, len(text))  # Endindex berechnen
        chunks.append(text[start:end])  # Chunk speichern
        start = end  # Startindex verschieben
    return chunks  # Alle Chunks zurueckgeben


def read_markdown_files(processed_dir: Path) -> list[Path]:  # Markdown-Dateien lesen
    return [  # Liste der Markdown-Dateien
        path  # Aktueller Pfad
        for path in processed_dir.rglob(f"*{MD_SUFFIX}")  # Rekursiv suchen
        if path.is_file()  # Nur Dateien behalten
    ]  # Ende der Liste


def to_dict(model: ExtractionResult) -> dict[str, Any]:  # Pydantic zu Dict
    if hasattr(model, "model_dump"):  # Pydantic v2 erkennen
        return model.model_dump()  # v2-Serialisierung
    return model.dict()  # v1-Serialisierung


def merge_items(chunks: Iterable[ExtractionResult]) -> ExtractionResult:  # Chunks mergen
    all_items: list[Requirement] = []  # Alle Anforderungen sammeln
    for result in chunks:  # Alle Chunk-Ergebnisse durchlaufen
        all_items.extend(result.items)  # Anforderungen sammeln
    return ExtractionResult(  # Gesamtresultat bauen
        items=all_items,  # Alle Anforderungen setzen
        hat_ergebnisse=len(all_items) > 0,  # Ergebnisindikator setzen
    )  # Ende des Ergebnisses


def extract_from_text(client: AzureOpenAI, text: str) -> ExtractionResult:  # LLM-Extraktion
    instructor_client = from_openai(client)  # Instructor-Client erzeugen
    prompt = f"{USER_PROMPT_PREFIX}\n\n{text}"  # Prompt zusammensetzen
    response = instructor_client.chat.completions.create(  # LLM-Aufruf
        model=AZURE_OPENAI_DEPLOYMENT,  # Deployment setzen
        response_model=ExtractionResult,  # Zielschema setzen
        messages=[  # Nachrichtenliste fuer Chat
            {"role": "system", "content": SYSTEM_PROMPT},  # Systemnachricht
            {"role": "user", "content": prompt},  # Usernachricht
        ],  # Ende der Nachrichtenliste
    )  # Ende des Aufrufs
    return response  # Extraktionsergebnis zurueckgeben


def extract_case(case_dir: Path) -> None:  # Extraktion fuer einen Case
    processed_dir = case_dir / PROCESSED_DIR_NAME  # Ordner mit Markdown
    outputs_dir = case_dir / OUTPUTS_DIR_NAME  # Ordner fuer Ausgabe
    outputs_dir.mkdir(parents=True, exist_ok=True)  # Ausgabedateien sicherstellen
    markdown_files = read_markdown_files(processed_dir)  # Markdown-Dateien laden
    client = AzureOpenAI(  # Azure OpenAI Client initialisieren
        api_key=AZURE_OPENAI_API_KEY,  # Key setzen
        azure_endpoint=AZURE_OPENAI_ENDPOINT,  # Endpoint setzen
        api_version=AZURE_OPENAI_API_VERSION,  # API-Version setzen
    )  # Ende der Client-Initialisierung
    all_results: list[ExtractionResult] = []  # Ergebnisse pro Datei sammeln
    print(f"Starte Extraktion: {processed_dir}")  # Startmeldung
    for md_path in markdown_files:  # Alle Markdown-Dateien durchlaufen
        try:  # Fehler pro Datei abfangen
            text = md_path.read_text(encoding=ENCODING)  # Text laden
            chunks = chunk_text(text, MAX_CHARS)  # Text in Chunks teilen
            chunk_results: list[ExtractionResult] = []  # Ergebnisse pro Chunk
            for chunk in chunks:  # Chunks durchlaufen
                chunk_result = extract_from_text(client, chunk)  # Chunk extrahieren
                chunk_results.append(chunk_result)  # Ergebnis speichern
            file_result = merge_items(chunk_results)  # Chunk-Ergebnisse mergen
            all_results.append(file_result)  # Dateiergebnis sammeln
            print(f"OK: {md_path}")  # Erfolgsmeldung
        except Exception as exc:  # Fehlerfall abfangen
            print(f"FEHLER: {md_path} -> {exc}")  # Fehlermeldung
            continue  # Naechste Datei verarbeiten
    final_result = merge_items(all_results)  # Gesamtergebnis mergen
    output_path = outputs_dir / OUTPUT_FILENAME  # Ausgabepfad bestimmen
    output_json = json.dumps(  # JSON-String erzeugen
        to_dict(final_result),  # Ergebnis serialisieren
        ensure_ascii=False,  # Umlaute behalten
        indent=2,  # Einrueckung fuer Lesbarkeit
    )  # Ende der JSON-Erzeugung
    output_path.write_text(output_json, encoding=ENCODING)  # Ergebnis speichern
    print(f"Extraktion gespeichert: {output_path}")  # Abschlussmeldung


def parse_args() -> Path:  # CLI-Argumente parsen
    import argparse  # argparse nur im CLI-Kontext importieren
    parser = argparse.ArgumentParser(  # Argumentparser initialisieren
        description="LLM-Extraktion fuer einen RFP-Case",  # Beschreibung setzen
    )  # Ende des Parsers
    parser.add_argument(  # Pfadargument hinzufuegen
        "case_dir",  # Name des Arguments
        type=str,  # Typ des Arguments
        help="Pfad zum Case-Ordner",  # Hilfe-Text
    )  # Ende des Arguments
    args = parser.parse_args()  # Argumente parsen
    return Path(args.case_dir)  # Pfadobjekt zurueckgeben


def main() -> None:  # CLI-Haupteinstiegspunkt
    case_dir = parse_args()  # Case-Pfad laden
    extract_case(case_dir)  # Extraktion starten


if __name__ == "__main__":  # Direkter Script-Start
    main()  # main-Funktion ausfuehren
