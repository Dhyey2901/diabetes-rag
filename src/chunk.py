# src/chunk.py
"""
Section- and recommendation-aware chunking for the cleaned ADA Markdown
files in data/clean/.

Replaces the old fixed 500-word / 100-word-overlap sliding window with a
structure-aware pass: it detects each chapter's own ADA numbering (parsed
from the file's own first line, not the file's position in SECTION_TITLES),
groups each numbered recommendation (e.g. "6.3a") into its own atomic unit
so it is never split across chunks, and keeps section headers and
discussion paragraphs as separate prose units. Units are then packed
greedily into ~250-400 word chunks, splitting only oversized prose/
recommendation units at sentence boundaries with a small overlap.
"""
import re, json
from pathlib import Path
from typing import List, Dict, Optional
from tqdm import tqdm

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data/clean"
OUT_JSONL = BASE_DIR / "index/chunks.jsonl"
OUT_JSONL.parent.mkdir(parents=True, exist_ok=True)

TARGET_MIN_WORDS = 250
TARGET_MAX_WORDS = 400
OVERSIZE_MULTIPLIER = 2       # split a unit only once it exceeds 2x TARGET_MAX_WORDS
SENTENCE_OVERLAP = 1          # sentences of trailing overlap when splitting an oversized unit
MAX_REC_WORDS = 120           # a recommendation statement should never need more than this many
                               # words to reach its own grade-letter marker; bounds the search so a
                               # coincidental trailing capital letter deep in unrelated text (e.g. an
                               # author initial in the references list) can't be mistaken for one

_PAGE_NOISE_RE = re.compile(
    r"^(S\d{2,4}|Diabetes Care Volume.*|©American ?Diabetes ?Association.*)$"
)
# Standalone ADA evidence-grade letter ending a clause, e.g. "...quality of life. A"
_GRADE_LETTER_RE = re.compile(r"(?:^|[\s.])([ABCE])\s*$")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(])")


# ---------------- Chapter / structure detection ----------------

def detect_chapter_number(text: str) -> Optional[str]:
    """Parse the chapter's own ADA number from the first non-empty line of
    the file (e.g. "10. Cardiovascular Disease and" -> "10"). This is NOT
    the same as the file's position in SECTION_TITLES/ingest.py's
    SECTION_TITLES order -- ADA's internal chapter numbers don't match the
    1-19 TOC order (e.g. Cardiovascular is file #12 but ADA chapter 10).
    Returns None for front-matter chapters with no numbered recommendations
    (Introduction and Methodology, Summary of Revisions)."""
    stripped = text.strip()
    if not stripped:
        return None
    first_line = stripped.splitlines()[0]
    m = re.match(r"(\d+)\.", first_line)
    return m.group(1) if m else None


def strip_page_noise(lines: List[str]) -> List[str]:
    return [l for l in lines if not _PAGE_NOISE_RE.match(l.strip())]


def find_recommendation_starts(lines: List[str], chap_num: Optional[str]) -> set:
    """Line indices where a numbered recommendation (e.g. '6.3a') begins.
    Anchored to this chapter's OWN number so that unrelated numeric data
    from other chapters/tables that happens to start a line (e.g. a stray
    '5.4' or '7.0' in a table) is never mistaken for a recommendation."""
    if chap_num is None:
        return set()
    pat = re.compile(rf"^{re.escape(chap_num)}\.\d+[a-z]?\s")
    return {i for i, l in enumerate(lines) if pat.match(l.strip())}


def find_section_headers(lines: List[str]) -> set:
    """ALL-CAPS header lines (e.g. 'GLYCEMIC GOALS'), excluding page-noise
    and short acronyms, used as hard chunk-boundary anchors."""
    idxs = set()
    for i, l in enumerate(lines):
        s = l.strip()
        if len(s) < 8 or len(s) > 60:
            continue
        if s != s.upper():
            continue
        if not re.search(r"[A-Z]{4,}", s):
            continue
        if re.match(r"^S?\d", s):
            continue
        idxs.add(i)
    return idxs


# ---------------- Unit extraction ----------------

def build_units(text: str) -> List[Dict]:
    """Split chapter text into atomic units: either one complete numbered
    recommendation or a paragraph of prose. Each unit carries its current
    section header and, if applicable, its recommendation id."""
    chap_num = detect_chapter_number(text)
    raw_lines = text.splitlines()
    lines = strip_page_noise(raw_lines)

    rec_starts = find_recommendation_starts(lines, chap_num)
    header_idxs = find_section_headers(lines)

    units: List[Dict] = []
    current_section: Optional[str] = None
    i = 0
    n = len(lines)
    buf: List[str] = []
    buf_kind = "prose"
    buf_rec_id: Optional[str] = None

    def flush():
        nonlocal buf, buf_kind, buf_rec_id
        joined = " ".join(l.strip() for l in buf if l.strip())
        if joined.strip():
            units.append({
                "text": joined.strip(),
                "kind": buf_kind,
                "section": current_section,
                "recommendation_id": buf_rec_id,
            })
        buf, buf_kind, buf_rec_id = [], "prose", None

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if i in header_idxs:
            flush()
            current_section = stripped
            i += 1
            continue

        if i in rec_starts:
            flush()
            buf_kind = "recommendation"
            m = re.match(rf"^({re.escape(chap_num)}\.\d+[a-z]?)\s", stripped)
            buf_rec_id = m.group(1)
            buf.append(line)
            i += 1
            last_grade_pos = 0 if _GRADE_LETTER_RE.search(line) else -1
            words_so_far = len(line.split())
            # Consume lines until the next recommendation/header, but bound
            # the search for this recommendation's own grade-letter marker
            # (A/B/C/E) to MAX_REC_WORDS: real ADA recommendations are short
            # (a few sentences), so once we're well past that and still have
            # no marker, stop growing the buffer here rather than risk
            # absorbing an entire downstream discussion/references section
            # looking for one, and rather than let a coincidental trailing
            # capital letter far away (an author initial, a journal
            # abbreviation) get mistaken for this recommendation's own grade.
            while i < n and i not in rec_starts and i not in header_idxs:
                if words_so_far > MAX_REC_WORDS:
                    break
                buf.append(lines[i])
                words_so_far += len(lines[i].split())
                if _GRADE_LETTER_RE.search(lines[i]):
                    last_grade_pos = len(buf) - 1
                i += 1
            if 0 <= last_grade_pos < len(buf) - 1:
                leftover = buf[last_grade_pos + 1:]
                buf = buf[:last_grade_pos + 1]
                flush()
                for l in leftover:
                    if buf_kind != "prose":
                        flush()
                    buf.append(l)
                    if l.strip() == "" and any(b.strip() for b in buf):
                        flush()
                continue
            flush()
            continue

        # ordinary prose line
        if buf_kind != "prose":
            flush()
        buf.append(line)
        i += 1

        # end a prose unit at a blank line (paragraph boundary)
        if stripped == "" and buf and any(b.strip() for b in buf):
            flush()

    flush()
    return [u for u in units if u["text"]]


# ---------------- Oversized-unit splitting ----------------

def split_oversized_unit(unit: Dict) -> List[Dict]:
    """Split a single unit at sentence boundaries if it's more than
    2x the target chunk size, carrying SENTENCE_OVERLAP trailing sentence(s)
    into the next piece. Units under that size are returned unchanged."""
    words = unit["text"].split()
    if len(words) <= TARGET_MAX_WORDS * OVERSIZE_MULTIPLIER:
        return [unit]

    sentences = [s for s in _SENTENCE_SPLIT_RE.split(unit["text"]) if s.strip()]
    if len(sentences) <= 1:
        return [unit]  # nothing to split on; leave as one (rare) oversized unit

    pieces: List[str] = []
    cur: List[str] = []
    cur_words = 0
    for s in sentences:
        wc = len(s.split())
        if cur_words + wc > TARGET_MAX_WORDS and cur:
            pieces.append(" ".join(cur))
            cur = cur[-SENTENCE_OVERLAP:] if SENTENCE_OVERLAP else []
            cur_words = sum(len(c.split()) for c in cur)
        cur.append(s)
        cur_words += wc
    if cur:
        pieces.append(" ".join(cur))

    return [{**unit, "text": p} for p in pieces]


# ---------------- Packing ----------------

def pack_units_into_chunks(units: List[Dict], source_id: str, section_title: str) -> List[Dict]:
    """Greedily pack units into ~250-400 word chunks. A recommendation unit
    is never split across chunks (split_oversized_unit only runs on units
    that are already pathologically large, e.g. > 800 words, which no
    correctly-bounded recommendation should ever be)."""
    chunks: List[Dict] = []
    cur_units: List[Dict] = []
    cur_words = 0
    idx = 0

    def flush():
        nonlocal cur_units, cur_words, idx
        if not cur_units:
            return
        text = " ".join(u["text"] for u in cur_units)
        rec_ids = [u["recommendation_id"] for u in cur_units if u["recommendation_id"]]
        sections = [u["section"] for u in cur_units if u["section"]]
        chunks.append({
            "id": f"{source_id}__{idx}",
            "text": text,
            "source_id": source_id,
            "section": section_title,
            "subsection": sections[0] if sections else None,
            "recommendation_ids": rec_ids,
            "page": None,  # not available: data/clean/*.md loses page boundaries at ingest time
            "year": "2025",
            "url": "",
            "chunk_idx": idx,
        })
        idx += 1
        cur_units, cur_words = [], 0

    for u in units:
        for piece in split_oversized_unit(u):
            wc = len(piece["text"].split())

            if piece["kind"] == "recommendation":
                if cur_words + wc > TARGET_MAX_WORDS and cur_units:
                    flush()
                cur_units.append(piece)
                cur_words += wc
                if cur_words >= TARGET_MIN_WORDS:
                    flush()
                continue

            if cur_words + wc > TARGET_MAX_WORDS and cur_units:
                flush()
            cur_units.append(piece)
            cur_words += wc
            if cur_words >= TARGET_MAX_WORDS:
                flush()

    flush()
    return chunks


# ---------------- Top-level build ----------------

def guess_section_title(md_path: Path) -> str:
    clean = re.sub(r"^ADA2025_\d+_", "", md_path.stem)
    return clean.replace("_", " ")


def chunk_file(fp: Path) -> List[Dict]:
    source_id = fp.stem
    section_title = guess_section_title(fp)
    text = fp.read_text(encoding="utf-8", errors="ignore")
    units = build_units(text)
    return pack_units_into_chunks(units, source_id, section_title)


def build_chunks():
    files = sorted(DATA_DIR.glob("ADA2025_*.md"))
    items: List[Dict] = []
    for fp in tqdm(files, desc="Chunking"):
        items.extend(chunk_file(fp))

    with OUT_JSONL.open("w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(f"✅ Wrote {len(items)} chunks → {OUT_JSONL}")


if __name__ == "__main__":
    build_chunks()
