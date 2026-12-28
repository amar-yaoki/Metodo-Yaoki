"""P.6 (lista METODO): il Piano dichiara la codifica UTF-8 nei primi 1024 byte, così si legge bene anche aperto dal disco."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano as g  # noqa: E402


def test_template_declares_utf8_within_first_1024_bytes():
    head = g.TEMPLATE.read_bytes()[:1024].decode("utf-8", errors="ignore").lower()
    assert '<meta charset="utf-8">' in head
