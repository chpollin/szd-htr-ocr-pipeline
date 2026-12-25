"""Reviewer-Identitaet fuer schreibende Zugriffe auf results/.

Jeder Review-Eintrag traegt einen Namen (`review.reviewed_by`, `edited_by` in
`edit_history`). Dieser Name darf nirgends fest verdrahtet sein: der Checkout
liegt auf mehreren Rechnern, und eine falsche Zuschreibung entwertet genau die
Aussage, auf der das Trust-Tier-Modell beruht — `approved` und `gt_verified`
bedeuten "diese Person hat am Faksimile gegengelesen".

Aufloesung in dieser Reihenfolge:
  1. `SZD_REVIEWER` (Umgebungsvariable oder .env) — explizite Setzung
  2. `git config user.name` des Checkouts — stimmt per Definition mit dem
     Commit-Autor ueberein, unter dem die Aenderung spaeter gepusht wird
  3. "Unbekannt" — nie ein Personenname als Rueckfallwert

Das Frontend kann pro Browser einen abweichenden Namen senden (geteilter
Rechner, zwei Personen an einem Login); der wird hier nur normalisiert.
"""

import os
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent

UNKNOWN_REVIEWER = "Unbekannt"
MAX_LEN = 80

_cached_default: str | None = None


def _git_user_name() -> str:
    """git config user.name des Checkouts, oder '' wenn nicht ermittelbar."""
    try:
        proc = subprocess.run(
            ["git", "config", "user.name"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",  # git writes UTF-8 also where Windows expects cp1252
            errors="replace",
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return proc.stdout.strip() if proc.returncode == 0 else ""


def default_reviewer(*, refresh: bool = False) -> str:
    """Rueckfall-Name fuer Schreibzugriffe ohne explizite Angabe.

    Wird beim ersten Aufruf ermittelt und gecacht (der Wert aendert sich
    waehrend einer Serverlaufzeit nicht). `refresh=True` erzwingt Neuermittlung.
    """
    global _cached_default
    if _cached_default is not None and not refresh:
        return _cached_default

    name = normalize(os.environ.get("SZD_REVIEWER", ""))
    if not name:
        name = normalize(_git_user_name())
    _cached_default = name or UNKNOWN_REVIEWER
    return _cached_default


def normalize(value) -> str:
    """Whitespace zusammenfassen, laengenbegrenzen; ungueltig -> ''."""
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:MAX_LEN]


def reviewer_recorded(review: dict | None) -> bool:
    """False nur bei Freigaben, deren Pruefende:r nicht festgehalten ist.

    Bis Commit 4c81570 (2026-07-28) trug der Viewer ohne Nachfrage einen festen
    Namen ein. Solche Freigaben behalten Status, Namen und Zeitpunkt und stehen
    mit `reviewer_recorded: false` in den Daten. Als menschlich geprueft zaehlen
    sie erst nach einer erneuten Pruefung unter eigenem Namen.
    """
    return (review or {}).get("reviewer_recorded") is not False


def record_reviewer(review: dict, sent_name) -> None:
    """Vermerk entfernen, sobald jemand mit ausdruecklich genanntem Namen prueft.

    Der Rueckfall auf default_reviewer() genuegt nicht, weil ein eingesetzter
    Name genau der Fehler war, den der Vermerk festhaelt.
    """
    if normalize(sent_name):
        review.pop("reviewer_recorded", None)


def clean_reviewer(value) -> str:
    """Gesendeten Namen normalisieren.

    Ohne Angabe (Skripte) gilt default_reviewer(). Eine leere Angabe des Viewers
    heisst, dass die Namensfrage abgelehnt wurde, und schreibt niemandem etwas zu.
    """
    if value is None:
        return default_reviewer()
    return normalize(value) or UNKNOWN_REVIEWER
