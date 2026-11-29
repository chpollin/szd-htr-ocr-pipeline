"""Documented object-specific metadata for the public Page-JSON and TEI exports."""

import json
from hashlib import sha256

# Keep the published notes from the audited 2215 export (1341eb6). For this
# object, missing entries also suppress notes from the internal HTR source.
PUBLIC_PAGE_NOTES = {
    ("aufsatzablage", "o_szd.2215"): {
        1: (
            'Die handschriftliche Annotation links oben wurde nicht transkribiert, '
            'da sie nur aus Strichen/Kritzeleien besteht. Der handschriftliche Text '
            'über dem Foto ist teilweise durch das Foto selbst und die Überlagerung '
            'unleserlich.'
        ),
        2: (
            'Der Text ist ein fortlaufender Zeitungsartikel. Die Trennung in zwei '
            'Spalten wurde beibehalten.'
        ),
        3: (
            'Dies ist eine Wiederholung von Ausschnitten aus Seite 2, bedingt durch '
            'die Platzierung auf der Farbkarte/Grauskala-Vorlage.'
        ),
    },
}

# Page-text fingerprint and scope of the recorded status in the audited export.
REVIEW_SCOPES = {
    ("aufsatzablage", "o_szd.2215", "approved"): (
        "a58838eecafae1971884ed814e5bf8b1acdb775607d273ad7725c0683a11b84b",
        "The recorded approval concerns the printed text. "
        "The reproduced manuscript contains unresolved or obscured passages.",
    ),
}


def page_text_sha256(pages: list[dict]) -> str:
    """Hash the ordered page numbers and exact transcription strings."""
    page_text = [(page["page"], page.get("text", "")) for page in pages]
    serialized = json.dumps(page_text, ensure_ascii=False, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()
