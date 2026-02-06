import argparse                                                     # CLI-Argumente
import json                                                         # summary.json schreiben
import re                                                           # Dateinamen säubern
import time                                                         # Laufzeiten messen
import hashlib                                                      # Hash gegen Namenskollisionen
from pathlib import Path                                             # Pfade sauber bauen

from docling.document_converter import DocumentConverter             # Docling Converter (PDF/DOCX/XLSX/...)


print(f"[DEBUG] Running pipeline from: {__file__}")                  # damit du sofort siehst: das ist DIE Datei, die läuft


def _export_text(conv_res) -> str:
    doc = getattr(conv_res, "document", None)                        # meistens hängt hier das eigentliche Dokument dran
    if doc is not None and hasattr(doc, "export_to_markdown"):       # bester Fall: Markdown geht
        return doc.export_to_markdown()                              # -> Markdown
    if doc is not None and hasattr(doc, "export_to_text"):           # fallback: Text geht auch
        return doc.export_to_text()                                  # -> Text
    if hasattr(conv_res, "export_to_text"):                          # manche Versionen bieten Text am Result
        return conv_res.export_to_text()                             # -> Text
    if doc is not None and hasattr(doc, "export_to_dict"):           # notfalls: struktur als JSON
        return json.dumps(doc.export_to_dict(), ensure_ascii=False, indent=2)  # -> JSON-String
    return str(conv_res)                                             # letzter Notnagel: irgendwas zurückgeben statt crashen


def _safe_filename(original_name: str, max_len: int = 120) -> str:
    name = re.sub(r'[\\/:*?"<>|]+', "_", original_name)              # Windows-verbote raus
    name = re.sub(r"\s+", " ", name).strip()                         # Whitespace normalisieren
    h = hashlib.sha1(original_name.encode("utf-8")).hexdigest()[:10] # kurzer Hash -> eindeutig
    if len(name) > max_len:                                          # zu lang? kürzen
        name = name[:max_len].rstrip()                               # abschneiden
    return f"{name}__{h}.md"                                         # immer .md, immer eindeutig


def process_case(case_dir: Path) -> None:
    docs_dir = case_dir / "docs"                                     # hier liegen die Input-Dokumente
    out_dir = case_dir / "processed"                                 # hier schreiben wir alles rein
    out_dir.mkdir(parents=True, exist_ok=True)                       # ordner anlegen, wenn nötig

    print(f"Starte Verarbeitung: {docs_dir}")                        # log
    print(f"Output-Ordner: {out_dir}")                               # super wichtig zum debuggen

    converter = DocumentConverter()                                  # Converter einmal erstellen (schneller)

    summary = {
        "case": str(case_dir),                                       # meta
        "docs_dir": str(docs_dir),                                   # meta
        "out_dir": str(out_dir),                                     # meta
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),            # startzeit
        "documents": [],                                             # pro dokument ein eintrag
        "ok": 0,                                                     # ok counter
        "failed": 0,                                                 # fail counter
        "written": 0,                                                # wirklich geschriebene Dateien
    }

    files = sorted([p for p in docs_dir.rglob("*") if p.is_file()])  # alles einsammeln
    if not files:
        print("[WARN] Keine Dateien gefunden unter docs/.")          # falls dein Pfad falsch ist
        return

    for path in files:
        rel = path.relative_to(case_dir)                             # schöner relativer Pfad fürs summary
        t0 = time.time()                                             # timer start

        try:
            conv_res = converter.convert(str(path))                  # Docling konvertiert
            text = _export_text(conv_res)                            # robust export (KEIN export_to_markdown am Result!)
            cleaned = text.strip()                                   # trim
            chars = len(cleaned)                                     # länge

            out_name = _safe_filename(path.name)                     # sicherer Dateiname
            out_path = out_dir / out_name                            # output pfad
            out_path.write_text(text, encoding="utf-8")              # schreiben

            dt = round(time.time() - t0, 2)                          # dauer
            summary["documents"].append({
                "file": str(rel),                                    # input file
                "status": "ok",                                      # status
                "seconds": dt,                                       # dauer
                "chars": chars,                                      # textlänge
                "out_file": str(out_path.relative_to(case_dir)),     # output file
                "preview": cleaned[:300],                            # mini preview zum sanity check
            })
            summary["ok"] += 1                                       # counter hoch
            summary["written"] += 1                                  # geschrieben hoch

            print(f"[OK] {rel} -> {out_path.relative_to(case_dir)} (chars={chars})")  # du siehst jeden write
        except Exception as e:
            dt = round(time.time() - t0, 2)                          # dauer auch bei fehler
            summary["documents"].append({
                "file": str(rel),                                    # input file
                "status": "failed",                                  # status
                "seconds": dt,                                       # dauer
                "error": f"{type(e).__name__}: {e}",                 # fehlertext
            })
            summary["failed"] += 1                                   # fail counter hoch
            print(f"[FAIL] {rel} -> {type(e).__name__}: {e}")        # sichtbar im terminal

    summary["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")      # ende
    summary_path = out_dir / "summary.json"                          # summary pfad
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")  # speichern

    print(f"Summary gespeichert: {summary_path}")                    # fertig
    print(f"Geschrieben: {summary['written']} | OK: {summary['ok']} | FAIL: {summary['failed']}")  # overview


def main() -> None:
    parser = argparse.ArgumentParser()                               # parser bauen
    parser.add_argument("case", type=str, help="Case-Ordner, z.B. cases/RFP_001")  # case param
    args = parser.parse_args()                                       # args lesen

    case_dir = Path(args.case)                                       # pfad bauen
    if not case_dir.exists():                                        # existiert?
        raise SystemExit(f"Case nicht gefunden: {case_dir}")         # sauber beenden

    process_case(case_dir)                                           # los gehts


if __name__ == "__main__":
    main()                                                           # main starten
