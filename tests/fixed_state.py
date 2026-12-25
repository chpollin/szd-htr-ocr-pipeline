"""Real objects in a fixed state, because every review changes the files in results/."""

UNRECORDED_REVIEW = {
    "status": "approved", "edited_pages": [], "reviewed_by": "tool default",
    "reviewed_at": "2026-04-02T11:27:39+00:00", "reviewer_recorded": False,
}


def as_transcribed(data: dict, review: dict | None = None) -> dict:
    """Take corrections, queries and status off a result or its entry in docs/data."""
    for page in (data.get("result") or data).get("pages") or []:
        page["transcription"] = page.pop("transcription_llm", page["transcription"])
        page.pop("edit_history", None)
    data.pop("consult", None)
    data.pop("review", None)
    if review:
        data["review"] = dict(review)
    return data
