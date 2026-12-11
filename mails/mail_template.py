from pathlib import Path

_TEMPLATES_DIR = Path(__file__).resolve().parent


def header() -> str:
	return (_TEMPLATES_DIR / "mail_header.html").read_text(encoding="utf-8")


def footer() -> str:
	return (_TEMPLATES_DIR / "mail_footer.html").read_text(encoding="utf-8")
