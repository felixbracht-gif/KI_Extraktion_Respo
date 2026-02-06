from __future__ import annotations  # Zukunftssichere Typen-Annotationen
from enum import Enum  # Enum fuer Kategorien
from typing import Optional  # Optional fuer optionale Felder
from pydantic import BaseModel, Field  # Pydantic-Basisklassen


class RequirementCategory(str, Enum):  # Kategorien fuer Anforderungen
    FRIST = "FRIST"  # Fristen und Termine
    LEISTUNG = "LEISTUNG"  # Leistungsumfang und Inhalte
    EIGNUNG = "EIGNUNG"  # Eignungskriterien und Nachweise
    SONSTIGES = "SONSTIGES"  # Weitere Anforderungen


class Requirement(BaseModel):  # Einzelne Anforderung
    text: str = Field(  # Volltext der Anforderung
        description="Wortlaut der Anforderung aus dem Dokument",  # Feldbeschreibung
        min_length=1,  # Mindestens ein Zeichen
    )  # Ende des Feldes
    category: RequirementCategory = Field(  # Kategorisierung der Anforderung
        description=(  # Ausfuehrliche Beschreibung
            "Kategorie der Anforderung: FRIST, LEISTUNG, EIGNUNG oder SONSTIGES"  # Hinweis
        ),  # Ende der Beschreibung
    )  # Ende des Feldes
    mandatory: bool = Field(  # Pflichtindikator
        description=(  # Ausfuehrliche Beschreibung
            "True, wenn es sich um eine verpflichtende Anforderung handelt"  # Hinweis
        ),  # Ende der Beschreibung
    )  # Ende des Feldes
    source_hint: Optional[str] = Field(  # Fundstellenhinweis
        default=None,  # Standardwert ohne Hinweis
        description=(  # Ausfuehrliche Beschreibung
            "Kurzer Hinweis auf Abschnitt oder Seite, falls erkennbar"  # Hinweis
        ),  # Ende der Beschreibung
    )  # Ende des Feldes


class ExtractionResult(BaseModel):  # Gesamtergebnis der Extraktion
    items: list[Requirement] = Field(  # Liste der Anforderungen
        description="Alle extrahierten Anforderungen aus dem Case",  # Feldbeschreibung
    )  # Ende des Feldes
    hat_ergebnisse: bool = Field(  # Ergebnisindikator
        description="True, wenn mindestens eine Anforderung gefunden wurde",  # Feldbeschreibung
    )  # Ende des Feldes
