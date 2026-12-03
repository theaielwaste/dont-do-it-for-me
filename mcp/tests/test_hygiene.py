import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.(com|org|io|net|edu|dev)\b", re.IGNORECASE)
PHONE = re.compile(r"(?:\+\d{10,15}\b|\b\d{3}[-.]\d{3}[-.]\d{4}\b)")
SKIP = {".git", "__pycache__", ".pytest_cache", ".venv", "venv"}


def test_repo_has_no_personal_contact_details():
    offenders = []
    for path in REPO.rglob("*"):
        if not path.is_file() or any(part in SKIP for part in path.parts):
            continue
        if path.suffix in {".png", ".gif", ".sqlite"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if EMAIL.search(text) or PHONE.search(text):
            offenders.append(str(path.relative_to(REPO)))
    assert offenders == []
