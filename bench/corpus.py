"""The test files and which task runs on which file."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "corpus/generated"
DL = ROOT / "corpus/download"


@dataclass(frozen=True)
class Doc:
    id: str
    path: Path
    pages: int
    kind: str  # accuracy | real | stress | robustness
    title: str
    truth: Path | None = None
    note: str = ""


DOCS = {
    d.id: d
    for d in [
        Doc("prose", GEN / "prose.pdf", 30, "accuracy", "Prose, 30 pages, Helvetica", GEN / "prose.txt"),
        Doc("unicode", GEN / "unicode.pdf", 5, "accuracy", "11 scripts, embedded TrueType", GEN / "unicode.txt",
            "Indonesian, German, French, Polish, Vietnamese, Greek, Russian, Chinese, Japanese, Korean, symbols"),
        Doc("columns", GEN / "columns.pdf", 8, "accuracy", "Two-column layout", GEN / "columns.txt",
            "Truth reads the left column, then the right"),
        Doc("tables", GEN / "tables.pdf", 6, "accuracy", "Ruled tables", GEN / "tables.txt",
            "Truth reads row by row"),
        Doc("nospaces", GEN / "nospaces.pdf", 10, "accuracy", "Words placed without space characters", GEN / "nospaces.txt",
            "Each word is positioned on its own, like pdfTeX output; spaces must be inferred from gaps"),
        Doc("shuffled", GEN / "shuffled.pdf", 10, "accuracy", "Lines stored out of reading order", GEN / "shuffled.txt",
            "One column, but lines sit in the content stream in random order; needs position sorting"),
        Doc("arxiv", DL / "1706.03762v7", 15, "real", "arXiv paper (pdfTeX, math)", None,
            "Attention Is All You Need, arXiv:1706.03762v7"),
        Doc("irs", DL / "p17.pdf", 142, "real", "IRS Publication 17 (tagged, tables)", None,
            "Your Federal Income Tax 2025, US public domain"),
        Doc("iso", DL / "PDF32000_2008.pdf", 756, "real", "ISO 32000-1 spec (RC4 encrypted)", None,
            "Adobe's free copy of the PDF 1.7 spec; empty user password, RC4, owner-locked against copying"),
        Doc("huge", GEN / "huge.pdf", 2000, "stress", "2,000 generated pages", GEN / "huge.txt"),
        Doc("bigtext", GEN / "bigtext.pdf", 60000, "stress", "100 MB, 60,000 text pages", GEN / "bigtext.txt",
            "Generated prose, every page unique"),
        Doc("bigscan", GEN / "bigscan.pdf", 72, "stress", "200 MB scanned book", GEN / "bigscan.txt",
            "One 300 DPI JPEG per page with an invisible OCR text layer"),
        Doc("truncated", GEN / "truncated.pdf", 15, "robustness", "arXiv paper cut at 90%", None,
            "No xref table or trailer; needs a recovery parse"),
        Doc("aes256", GEN / "aes256.pdf", 142, "robustness", "IRS Pub 17, AES-256 encrypted", None,
            "Re-encrypted with qpdf: empty user password, AES-256 (R6)"),
    ]
}

TEXT_DOCS = ["prose", "unicode", "columns", "tables", "nospaces", "shuffled", "arxiv", "irs", "iso", "huge", "bigtext", "bigscan", "truncated", "aes256"]
RENDER_DOCS = ["arxiv", "irs", "iso", "bigscan"]
MERGE_SET = ["arxiv", "irs", "huge"]
MERGE_ID = "arxiv+irs+huge"
MERGE_PAGES = sum(DOCS[d].pages for d in MERGE_SET)

TASK_DOCS: dict[str, list[str]] = {
    "count": [d for d in TEXT_DOCS if d not in ("nospaces", "shuffled")],
    "extract": TEXT_DOCS,
    "render": RENDER_DOCS,
    "merge": [MERGE_ID],
}


def inputs_for(task: str, doc_id: str) -> list[str]:
    if task == "merge":
        return [str(DOCS[d].path) for d in MERGE_SET]
    return [str(DOCS[doc_id].path)]


def expected_pages(task: str, doc_id: str) -> int:
    if task == "merge":
        return MERGE_PAGES
    if task == "render":
        return min(10, DOCS[doc_id].pages)
    return DOCS[doc_id].pages
