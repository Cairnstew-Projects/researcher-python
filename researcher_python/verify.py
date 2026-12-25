"""Verify references against the sources before they reach a bibliography.

The research-methods reference is explicit that any source located with
assistance must be independently verified, and a reference list is where a
hallucinated or stale citation does the most damage (§9.2, §1.5).

This module is split in two layers:

* **Pure comparison / parsing** — :func:`parse_bibtex`, :func:`compare_reference`
  and the report dataclasses.  No network, deterministic, unit-testable on
  fixtures.
* **Resolution** — :func:`verify_reference` / :func:`verify_references` call
  :func:`researcher_python.pipeline.get` or a title-scoped search.  A failure
  of every source is reported as ``source-error`` (not ``not-found``), so a
  throttle is never mistaken for a fabricated citation.

Nothing here edits or auto-corrects a reference: mismatches are reported and
the author decides.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from . import pipeline
from .config import Settings
from .errors import ConfigurationError, NotFoundError, ResearcherError
from .export import from_jsonl, read_envelope
from .ids import (
    is_arxiv_id,
    is_doi,
    is_isbn,
    is_pmid,
    normalize_arxiv_id,
    normalize_doi,
    normalize_isbn,
    normalize_pmid,
    normalize_title,
)
from .models import Paper
from .sources.base import SearchFilters

__all__ = [
    "Mismatch",
    "Reference",
    "STATUSES",
    "VerificationOutcome",
    "VerificationReport",
    "compare_reference",
    "load_references",
    "parse_bibtex",
    "parse_ris",
    "reference_from_identifier",
    "reference_from_paper",
    "resolve_reference",
    "verify_reference",
    "verify_references",
]

STATUSES = (
    "verified",
    "metadata-mismatch",
    "not-found",
    "unverifiable",
    "source-error",
)

_TITLE_SIMILARITY = 0.85
_PICK_SIMILARITY = 0.60

#: Entry types that carry no bibliographic record.
_NON_RECORD_TYPES = {"comment", "preamble", "string"}


@dataclass(frozen=True, slots=True)
class Reference:
    key: str = ""
    doi: str = ""
    arxiv_id: str = ""
    pmid: str = ""
    isbn: str = ""
    title: str = ""
    year: int | None = None
    authors: tuple[str, ...] = ()
    venue: str = ""
    raw: str = ""

    def primary_id(self) -> str:
        return self.doi or self.arxiv_id or self.pmid or self.isbn

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "doi": self.doi,
            "arxiv_id": self.arxiv_id,
            "pmid": self.pmid,
            "isbn": self.isbn,
            "title": self.title,
            "year": self.year,
            "authors": list(self.authors),
            "venue": self.venue,
        }


@dataclass(frozen=True, slots=True)
class Mismatch:
    field: str
    expected: str
    found: str

    def to_dict(self) -> dict[str, str]:
        return {"field": self.field, "expected": self.expected, "found": self.found}


@dataclass(frozen=True, slots=True)
class VerificationOutcome:
    reference: Reference
    status: str
    paper: Paper | None = None
    mismatches: tuple[Mismatch, ...] = ()
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "reference": self.reference.to_dict(),
            "status": self.status,
            "mismatches": [m.to_dict() for m in self.mismatches],
        }
        if self.paper is not None:
            payload["matched"] = {
                "title": self.paper.title,
                "doi": self.paper.doi,
                "arxiv_id": self.paper.arxiv_id,
                "pmid": self.paper.pmid,
                "year": self.paper.year,
                "venue": self.paper.venue,
                "authors": [a.name for a in self.paper.authors],
            }
        if self.error:
            payload["error"] = self.error
        return payload


@dataclass(frozen=True, slots=True)
class VerificationReport:
    results: tuple[VerificationOutcome, ...]

    @property
    def summary(self) -> dict[str, int]:
        counts = {status: 0 for status in STATUSES}
        for result in self.results:
            counts[result.status] = counts.get(result.status, 0) + 1
        return counts

    def to_dict(self) -> dict[str, Any]:
        return {
            "total": len(self.results),
            "summary": self.summary,
            "results": [r.to_dict() for r in self.results],
        }


# ---------------------------------------------------------------------- #
# BibTeX parsing
# ---------------------------------------------------------------------- #


def _read_balanced(text: str, start: int, opener: str, closer: str) -> tuple[str, int]:
    depth = 1
    in_quotes = False
    escaped = False
    i = start + 1
    while i < len(text):
        ch = text[i]
        if in_quotes:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_quotes = False
        else:
            if ch == '"':
                in_quotes = True
            elif ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
                if depth == 0:
                    return text[start + 1 : i], i + 1
        i += 1
    raise ConfigurationError("malformed BibTeX: unbalanced brace or parenthesis")


def _iter_bib_entries(text: str) -> Iterable[tuple[str, str]]:
    i = 0
    n = len(text)
    while i < n:
        at = text.find("@", i)
        if at == -1:
            return
        j = at + 1
        while j < n and text[j].isspace():
            j += 1
        start_type = j
        while j < n and (text[j].isalnum() or text[j] in "_-"):
            j += 1
        entry_type = text[start_type:j].lower()
        while j < n and text[j].isspace():
            j += 1
        if j >= n or text[j] not in "{(":
            i = at + 1
            continue
        opener = text[j]
        closer = "}" if opener == "{" else ")"
        body, end = _read_balanced(text, j, opener, closer)
        yield entry_type, body
        i = end


def _top_level_comma(text: str, start: int = 0) -> int:
    depth = 0
    in_quotes = False
    escaped = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_quotes:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_quotes = False
            continue
        if ch == '"':
            in_quotes = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            return i
    return -1


def _parse_fields(rest: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    i = 0
    n = len(rest)
    while i < n:
        while i < n and (rest[i].isspace() or rest[i] == ","):
            i += 1
        if i >= n:
            break
        name_start = i
        while i < n and not rest[i].isspace() and rest[i] != "=":
            i += 1
        name = rest[name_start:i].strip().lower()
        while i < n and rest[i].isspace():
            i += 1
        if i >= n or rest[i] != "=":
            # Tolerate a stray token, but do not loop forever.
            while i < n and rest[i] != ",":
                i += 1
            continue
        i += 1
        while i < n and rest[i].isspace():
            i += 1
        if i >= n:
            fields[name] = ""
            break
        if rest[i] == "{":
            value, i = _read_balanced(rest, i, "{", "}")
        elif rest[i] == '"':
            j = i + 1
            escaped = False
            while j < n:
                ch = rest[j]
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    break
                j += 1
            if j >= n:
                raise ConfigurationError("malformed BibTeX: unterminated quoted value")
            value = rest[i + 1 : j]
            i = j + 1
        else:
            j = i
            while j < n and rest[j] not in ",\n":
                j += 1
            value = rest[i:j]
            i = j
        fields[name] = " ".join(value.split())
    return fields


def _strip_braces(value: str) -> str:
    return " ".join(value.replace("{", "").replace("}", "").split())


def _split_authors(value: str) -> tuple[str, ...]:
    if not value.strip():
        return ()
    parts = re.split(r"\s+and\s+", value, flags=re.IGNORECASE)
    return tuple(_strip_braces(part) for part in parts if _strip_braces(part))


def parse_bibtex(text: str) -> list[Reference]:
    """Parse the BibTeX entry shape this package emits (and common variants)."""
    references: list[Reference] = []
    for entry_type, body in _iter_bib_entries(text or ""):
        if entry_type in _NON_RECORD_TYPES:
            continue
        comma = _top_level_comma(body)
        if comma == -1:
            key = body.strip()
            rest = ""
        else:
            key = body[:comma].strip()
            rest = body[comma + 1 :]
        if not key and not rest.strip():
            continue
        fields = _parse_fields(rest)
        doi = normalize_doi(fields.get("doi"))
        eprint = fields.get("eprint", "").strip()
        arxiv_id = normalize_arxiv_id(
            fields.get("arxiv_id")
            or fields.get("arxiv")
            or (eprint if is_arxiv_id(eprint) else "")
        )
        pmid = normalize_pmid(fields.get("pmid"))
        isbn = normalize_isbn(fields.get("isbn"))
        year: int | None = None
        year_text = fields.get("year", "") or fields.get("date", "")
        match = re.search(r"(?:19|20)\d{2}", year_text)
        if match:
            year = int(match.group(0))
        venue = (
            fields.get("journal")
            or fields.get("booktitle")
            or fields.get("howpublished")
            or fields.get("institution")
            or ""
        )
        references.append(
            Reference(
                key=key,
                doi=doi,
                arxiv_id=arxiv_id,
                pmid=pmid,
                isbn=isbn,
                title=_strip_braces(fields.get("title", "")),
                year=year,
                authors=_split_authors(fields.get("author", "")),
                venue=_strip_braces(venue),
                raw=f"@{entry_type}{{{body}}}",
            )
        )
    return references


# ---------------------------------------------------------------------- #
# RIS parsing
# ---------------------------------------------------------------------- #


def parse_ris(text: str) -> list[Reference]:
    """Parse RIS records (``TY`` .. ``ER``) into references."""
    records: list[list[tuple[str, str]]] = []
    current: list[tuple[str, str]] = []

    def flush() -> None:
        nonlocal current
        if any(tag != "TY" for tag, _ in current):
            records.append(current)
        current = []

    for raw_line in (text or "").splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        if line[0].isspace():
            if current:
                tag, value = current[-1]
                current[-1] = (tag, f"{value} {line.strip()}".strip())
            continue
        match = re.match(r"^([A-Za-z0-9]{2})\s*-\s?(.*)$", line)
        if not match:
            continue
        tag = match.group(1).upper()
        value = " ".join(match.group(2).split())
        if tag == "TY":
            flush()
            current = [("TY", value)]
        elif tag == "ER":
            flush()
        elif current:
            current.append((tag, value))
    flush()

    references: list[Reference] = []
    for record in records:
        fields: dict[str, list[str]] = {}
        for tag, value in record:
            if value:
                fields.setdefault(tag, []).append(value)

        def first(*tags: str) -> str:
            for tag in tags:
                values = fields.get(tag)
                if values:
                    return values[0]
            return ""

        year: int | None = None
        match = re.search(r"(?:19|20)\d{2}", first("PY", "Y1", "DA"))
        if match:
            year = int(match.group(0))
        arxiv_candidate = first("AN")
        isbn = next(
            (
                value
                for value in (
                    normalize_isbn(candidate)
                    for candidate in fields.get("SN", [])
                )
                if value
            ),
            "",
        )
        references.append(
            Reference(
                key=first("ID"),
                doi=normalize_doi(first("DO")),
                arxiv_id=(
                    normalize_arxiv_id(arxiv_candidate)
                    if is_arxiv_id(arxiv_candidate)
                    else ""
                ),
                isbn=isbn,
                title=first("TI", "T1"),
                year=year,
                authors=tuple(fields.get("AU") or fields.get("A1") or []),
                venue=first("JO", "JF", "T2", "JA", "J2"),
                raw="\n".join(f"{tag}  - {value}" for tag, value in record),
            )
        )
    return references


# ---------------------------------------------------------------------- #
# CSL-JSON / JSON-array parsing
# ---------------------------------------------------------------------- #


def _csl_author(value: Any) -> str:
    if isinstance(value, Mapping):
        literal = value.get("literal")
        if literal:
            return _strip_braces(str(literal))
        family = _strip_braces(str(value.get("family") or ""))
        given = _strip_braces(str(value.get("given") or ""))
        if family and given:
            return f"{family}, {given}"
        return family or given
    return _strip_braces(str(value)) if isinstance(value, str) else ""


def _csl_year(item: Mapping[str, Any]) -> int | None:
    issued = item.get("issued")
    if not isinstance(issued, Mapping):
        return None
    parts = issued.get("date-parts")
    if isinstance(parts, Sequence) and not isinstance(parts, (str, bytes)):
        for part in parts:
            if (
                isinstance(part, Sequence)
                and not isinstance(part, (str, bytes))
                and part
            ):
                value = part[0]
                if isinstance(value, int) and not isinstance(value, bool):
                    return value
                match = re.search(r"(?:19|20)\d{2}", str(value))
                if match:
                    return int(match.group(0))
    literal = issued.get("literal")
    if literal:
        match = re.search(r"(?:19|20)\d{2}", str(literal))
        if match:
            return int(match.group(0))
    return None


def _reference_from_csl(item: Mapping[str, Any], index: int) -> Reference:
    title = item.get("title")
    venue = item.get("container-title")
    raw_authors = item.get("author")
    authors: tuple[str, ...] = ()
    if isinstance(raw_authors, Sequence) and not isinstance(raw_authors, (str, bytes)):
        authors = tuple(
            name for name in (_csl_author(author) for author in raw_authors) if name
        )
    return Reference(
        key=str(item.get("id") or ""),
        doi=normalize_doi(item.get("DOI")),
        pmid=normalize_pmid(item.get("PMID")),
        isbn=normalize_isbn(item.get("ISBN")),
        title=_strip_braces(title) if isinstance(title, str) else "",
        year=_csl_year(item),
        authors=authors,
        venue=_strip_braces(venue) if isinstance(venue, str) else "",
        raw=json.dumps(dict(item), ensure_ascii=False, sort_keys=True),
    )


def _references_from_json_array(payload: list[Any]) -> list[Reference]:
    if payload and all(
        isinstance(item, Mapping) and "sources" in item for item in payload
    ):
        references: list[Reference] = []
        for index, item in enumerate(payload):
            try:
                references.append(reference_from_paper(Paper.from_dict(item)))
            except Exception as exc:  # noqa: BLE001 - reported with its location
                raise ConfigurationError(
                    f"paper at index {index} could not be read: {exc}"
                ) from exc
        return references
    references = []
    for index, item in enumerate(payload):
        if not isinstance(item, Mapping):
            raise ConfigurationError(
                f"CSL-JSON item {index} must be an object, got {type(item).__name__}"
            )
        references.append(_reference_from_csl(item, index))
    return references


# ---------------------------------------------------------------------- #
# Inputs / comparison / resolution
# ---------------------------------------------------------------------- #


def reference_from_paper(paper: Paper) -> Reference:
    return Reference(
        key=paper.primary_id() or paper.title,
        doi=normalize_doi(paper.doi),
        arxiv_id=normalize_arxiv_id(paper.arxiv_id),
        pmid=normalize_pmid(paper.pmid),
        isbn=normalize_isbn(paper.isbn),
        title=paper.title,
        year=paper.year,
        authors=tuple(a.name for a in paper.authors),
        venue=paper.venue,
    )


def reference_from_identifier(value: str) -> Reference:
    text = (value or "").strip()
    if not text:
        raise ConfigurationError("empty reference identifier")
    if is_doi(text):
        return Reference(key=text, doi=normalize_doi(text))
    if is_arxiv_id(text):
        return Reference(key=text, arxiv_id=normalize_arxiv_id(text))
    if is_pmid(text):
        return Reference(key=text, pmid=normalize_pmid(text))
    if is_isbn(text):
        return Reference(key=text, isbn=normalize_isbn(text))
    # Not a recognised identifier: treat it as a title to look up rather than
    # silently reporting it as unverifiable.
    return Reference(key=text, title=text)


def load_references(path: str | Path) -> list[Reference]:
    target = Path(path)
    if not target.is_file():
        raise ConfigurationError(f"cannot read {target}: no such file")
    suffix = target.suffix.lower()
    try:
        if suffix == ".bib":
            text = target.read_text(encoding="utf-8")
            return parse_bibtex(text)
        if suffix == ".ris":
            text = target.read_text(encoding="utf-8")
            return parse_ris(text)
        if suffix == ".jsonl":
            return [reference_from_paper(p) for p in from_jsonl(target)]
        if suffix == ".json":
            try:
                payload = json.loads(target.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise ConfigurationError(
                    f"invalid JSON in {target}: {exc}"
                ) from exc
            if isinstance(payload, list):
                return _references_from_json_array(payload)
            return [reference_from_paper(p) for p in read_envelope(target).papers]
    except OSError as exc:
        raise ConfigurationError(f"cannot read {target}: {exc}") from exc
    except ResearcherError as exc:
        raise ConfigurationError(f"cannot read references from {target}: {exc}") from exc
    raise ConfigurationError(
        f"unsupported reference file {target}; supported: .bib, .ris, .json, .jsonl"
    )


def _surname(name: str) -> str:
    text = _strip_braces(name).strip()
    if "," in text:
        return normalize_title(text.split(",", 1)[0])
    parts = text.split()
    return normalize_title(parts[-1]) if parts else ""


def _title_similarity(left: str, right: str) -> float:
    a = normalize_title(left)
    b = normalize_title(right)
    if not a or not b:
        return 0.0
    return 1.0 if a == b else SequenceMatcher(None, a, b).ratio()


def compare_reference(ref: Reference, paper: Paper) -> list[Mismatch]:
    """Return metadata differences between a reference and a resolved record."""
    mismatches: list[Mismatch] = []
    ref_doi = normalize_doi(ref.doi)
    if ref_doi:
        found_doi = normalize_doi(paper.doi)
        if ref_doi != found_doi:
            mismatches.append(Mismatch("doi", ref_doi, found_doi or "(missing)"))
    if ref.arxiv_id:
        found_arxiv = normalize_arxiv_id(paper.arxiv_id)
        if normalize_arxiv_id(ref.arxiv_id) != found_arxiv:
            mismatches.append(
                Mismatch(
                    "arxiv_id",
                    normalize_arxiv_id(ref.arxiv_id),
                    found_arxiv or "(missing)",
                )
            )
    if ref.title and paper.title:
        similarity = _title_similarity(ref.title, paper.title)
        if similarity < _TITLE_SIMILARITY:
            mismatches.append(
                Mismatch("title", ref.title, paper.title)
            )
    if ref.year is not None and paper.year is not None and ref.year != paper.year:
        mismatches.append(Mismatch("year", str(ref.year), str(paper.year)))
    if ref.authors and paper.authors:
        expected_surname = _surname(ref.authors[0])
        found_surnames = {_surname(a.name) for a in paper.authors}
        if expected_surname and expected_surname not in found_surnames:
            mismatches.append(
                Mismatch(
                    "author",
                    ref.authors[0],
                    paper.authors[0].name,
                )
            )
    return mismatches


def _lookup(
    ref: Reference,
    settings: Settings,
    sources: Sequence[str] | str | None,
) -> tuple[Paper | None, str]:
    """Resolve a reference; returns ``(paper, error_message)``."""
    errors: list[str] = []
    identifier = ref.primary_id()
    if identifier:
        try:
            return pipeline.get(identifier, settings=settings), ""
        except NotFoundError:
            pass
        except ResearcherError as exc:
            errors.append(f"get {identifier}: {type(exc).__name__}: {exc}")
    if not ref.title:
        return None, "; ".join(errors)

    try:
        result = pipeline.search(
            ref.title,
            sources=sources,
            max_results=5,
            filters=SearchFilters(field="title"),
            settings=settings,
            enrich=False,
        )
    except ResearcherError as exc:
        errors.append(f"search: {type(exc).__name__}: {exc}")
        return None, "; ".join(errors)

    if result.papers:
        def rank(paper: Paper) -> tuple[float, int, str]:
            similarity = _title_similarity(ref.title, paper.title)
            year_penalty = (
                0
                if ref.year is None or paper.year is None or ref.year == paper.year
                else 1
            )
            return (-similarity, year_penalty, paper.primary_id() or paper.title)

        best = sorted(result.papers, key=rank)[0]
        if _title_similarity(ref.title, best.title) >= _PICK_SIMILARITY:
            return best, ""

    attempted = list(result.by_source)
    failed = [name for name in attempted if name in result.errors]
    if attempted and len(failed) == len(attempted):
        detail = "; ".join(
            f"{name}: {type(result.errors[name]).__name__}: {result.errors[name]}"
            for name in failed
        )
        errors.append(detail or "all sources failed")
    return None, "; ".join(errors)


def resolve_reference(
    ref: Reference,
    settings: Settings | None = None,
    sources: Sequence[str] | str | None = None,
) -> Paper | None:
    """Resolve one reference to a :class:`Paper`, or ``None`` when not found."""
    paper, _error = _lookup(ref, settings or Settings(), sources)
    return paper


def verify_reference(
    ref: Reference,
    settings: Settings | None = None,
    sources: Sequence[str] | str | None = None,
) -> VerificationOutcome:
    """Verify one reference: resolve it, then compare its metadata."""
    if not ref.primary_id() and not ref.title.strip():
        return VerificationOutcome(ref, "unverifiable", error="no identifier or title")
    paper, error = _lookup(ref, settings or Settings(), sources)
    if paper is None:
        if error:
            return VerificationOutcome(ref, "source-error", error=error)
        return VerificationOutcome(ref, "not-found")
    mismatches = tuple(compare_reference(ref, paper))
    status = "metadata-mismatch" if mismatches else "verified"
    return VerificationOutcome(ref, status, paper=paper, mismatches=mismatches)


def verify_references(
    references: Iterable[Reference],
    settings: Settings | None = None,
    sources: Sequence[str] | str | None = None,
) -> VerificationReport:
    """Verify every reference in input order, without mutating any of them."""
    return VerificationReport(
        results=tuple(
            verify_reference(ref, settings=settings, sources=sources)
            for ref in references
        )
    )
