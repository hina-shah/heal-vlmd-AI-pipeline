"""Tests for build_fixtures.py, the script that cuts fixture excerpts out of local source files.

Put tests here for its row selection, redaction and per-format extraction, called directly
on small in-memory tables or temp files, never on a real source dictionary.
"""

import sys
import types

import build_fixtures
import pytest

# --- Usage errors ---
# Bad --pages or --match values exit with a message, not a traceback.


@pytest.fixture
def two_page_pdf(monkeypatch):
    """A stand-in pypdf whose reader always has two pages, so these tests don't need a PDF."""

    class PdfReader:
        def __init__(self, path):
            self.pages = ["page 1", "page 2"]

    class PdfWriter:
        def __init__(self):
            self.pages = []

        def add_page(self, page):
            self.pages.append(page)

        def write(self, f):
            f.write(repr(self.pages).encode())

    monkeypatch.setitem(
        sys.modules, "pypdf", types.SimpleNamespace(PdfReader=PdfReader, PdfWriter=PdfWriter)
    )


def test_pdf_without_pages_is_a_usage_error(two_page_pdf, tmp_path):
    with pytest.raises(SystemExit, match="needs --pages"):
        build_fixtures.extract_pdf(tmp_path / "in.pdf", tmp_path / "out.pdf", {})


def test_pdf_page_past_the_end_is_a_usage_error(two_page_pdf, tmp_path):
    with pytest.raises(SystemExit, match=r"out of range: in.pdf has 2 pages"):
        build_fixtures.extract_pdf(tmp_path / "in.pdf", tmp_path / "out.pdf", {"pages": "2-3"})


def test_pdf_pages_in_range_are_copied(two_page_pdf, tmp_path):
    build_fixtures.extract_pdf(tmp_path / "in.pdf", tmp_path / "out.pdf", {"pages": "2"})
    assert (tmp_path / "out.pdf").read_text() == "['page 2']"


def test_pdf_redact_is_refused_because_pages_are_copied_unchanged(two_page_pdf, tmp_path):
    args = {"pages": "1", "redact": ["Smith=>NAME"]}
    with pytest.raises(SystemExit, match="can't be applied to a PDF"):
        build_fixtures.extract_pdf(tmp_path / "in.pdf", tmp_path / "out.pdf", args)
    assert not (tmp_path / "out.pdf").exists()


def test_match_column_missing_from_header_names_the_sheet_and_columns():
    rows = [["a", "b"], ["1", "2"]]
    with pytest.raises(SystemExit, match=r"'Field Type' is not in the header of sheet 'S2'.*'a'"):
        build_fixtures.select_rows(rows, {"match": ["Field Type=x"]}, where=" of sheet 'S2'")


def test_match_selects_rows_whose_column_matches():
    rows = [["a", "b"], ["1", "2"], ["3", "x"]]
    assert build_fixtures.select_rows(rows, {"first": 0, "match": ["b=x"]}) == [
        ["a", "b"],
        ["3", "x"],
    ]
