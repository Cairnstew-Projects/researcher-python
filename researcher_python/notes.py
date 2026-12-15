"""Markdown scaffold for extracting information from an article.

The research-methods reference's extraction template (§3) is a set of prompts:
A. Research Question (topic/motivation/importance, background issues/trends,
the RQ), B. Answering the Research Question (likely outputs and professional /
social / ethical issues, professional responsibilities), C. Methodology
(resources, new skills, validation data).

:func:`render_extraction_template` renders those prompts as a human-owned note
sheet with a bibliographic header and optional page-anchored quotes.  It never
writes prose answers or invents citations.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .models import Paper
from .sources.base import squash_text

__all__ = ["EXTRACTION_SECTIONS", "render_extraction_template"]

#: ``(section_title, [(prompt_id, prompt_text), ...]), ...`` matching §3.
EXTRACTION_SECTIONS: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    (
        "A. Research question",
        (
            ("A1a", "What is the topic of the article?"),
            (
                "A1b",
                "What is the motivation behind it — why did they conduct the research?",
            ),
            (
                "A1c",
                "Why is this topic important for the thematic area — what will it "
                "provide, what problem does it solve, what advancement does it allow?",
            ),
            (
                "A2a",
                "What are the main issues in current technologies (as framed by "
                "the article)?",
            ),
            ("A2b", "What are the current trends?"),
            (
                "A2c",
                "What developments in technologies, processes and practices are "
                "relevant to the topic?",
            ),
            (
                "A3a",
                "What is the research question of the article? (It may have to be "
                "inferred if not directly stated.)",
            ),
        ),
    ),
    (
        "B. Answering the research question",
        (
            (
                "Ba",
                "What is likely to be created in a project based on this work, and "
                "what professional, social or ethical issues may arise?",
            ),
            (
                "Bb",
                "What professional responsibilities are related to the project? "
                "Discuss briefly.",
            ),
        ),
    ),
    (
        "C. Methodology",
        (
            ("Ca", "What resources are needed to create and evaluate the project?"),
            ("Cb", "What new skills need to be learned?"),
            ("Cc", "What validation data needs to be collected?"),
        ),
    ),
)


def _metadata_lines(paper: Paper | None, source_label: str) -> list[str]:
    if paper is None:
        return [f"- Source: {source_label}"]
    lines = [f"- Title: {squash_text(paper.title) or '(untitled)'}"]
    authors = "; ".join(squash_text(a.name) for a in paper.authors if a.name)
    if authors:
        lines.append(f"- Authors: {authors}")
    if paper.year is not None:
        lines.append(f"- Year: {paper.year}")
    if paper.venue:
        lines.append(f"- Venue: {squash_text(paper.venue)}")
    for label, value in (
        ("DOI", paper.doi),
        ("arXiv", paper.arxiv_id),
        ("PMID", paper.pmid),
        ("ISBN", paper.isbn),
        ("URL", paper.url or paper.pdf_url),
    ):
        if value:
            lines.append(f"- {label}: {squash_text(value)}")
    return lines


def _quote_lines(quotes: Sequence[dict[str, Any]] | None) -> list[str]:
    if not quotes:
        return []
    lines = ["", "## Extracted quotes (page-anchored)", ""]
    for quote in quotes:
        if not isinstance(quote, dict):
            continue
        page = quote.get("page")
        text = squash_text(quote.get("text"))
        if not text:
            continue
        term = squash_text(quote.get("term"))
        page_label = f"p. {page}" if page is not None else "page unknown"
        suffix = f" _(term: {term})_" if term else ""
        lines.append(f"- {page_label} — \"{text}\"{suffix}")
    return lines if len(lines) > 3 else []


def render_extraction_template(
    source_label: str,
    paper: Paper | None = None,
    quotes: Sequence[dict[str, Any]] | None = None,
) -> str:
    """Render the §3 extraction note sheet as deterministic Markdown."""
    title = squash_text(paper.title) if paper is not None else ""
    heading = title or squash_text(source_label) or "Article"
    lines = [f"# Extraction notes — {heading}", ""]
    lines.extend(_metadata_lines(paper, source_label))
    for section, prompts in EXTRACTION_SECTIONS:
        lines.extend(["", f"## {section}", ""])
        for prompt_id, prompt_text in prompts:
            lines.extend(
                [
                    f"- [ ] **{prompt_id}** — {prompt_text}",
                    "",
                    "      Answer:",
                    "",
                ]
            )
    lines.extend(_quote_lines(quotes))
    return "\n".join(lines).rstrip() + "\n"
