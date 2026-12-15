"""Markdown report outlines for the literature review and research proposal.

The research-methods reference gives both structures explicitly: a standalone
literature-review report (§7.4) and a research proposal (§8), including the
Gantt/schedule and risk-register tables.  :func:`render_outline` renders the
headings and blank tables as a human-owned skeleton — no prose, no invented
citations, no generated content.
"""

from __future__ import annotations

from typing import Any

from .errors import ConfigurationError

__all__ = ["OUTLINE_KINDS", "render_outline"]

OUTLINE_KINDS: tuple[str, ...] = ("literature-review", "proposal")


def _topic_line(topic: str) -> list[str]:
    topic = " ".join(str(topic or "").split())
    return [f"**Topic:** {topic or '_(fill in)_'}", ""]


def _literature_review(topic: str) -> str:
    lines = [
        "# Literature review outline",
        "",
        *_topic_line(topic),
        "## 1. Introduction",
        "- Background",
        "- Motivation (significance of the problem)",
        "- Scope",
        "",
        "## 2. Definition of the research problem",
        "- Statement of the research problem",
        "- Research issues (unresolved issues in the area)",
        "- Aim and interlinked objectives",
        "",
        "## 3. States of the art",
        "### 3.1 Taxonomy of research issues and methods",
        "### 3.2 Overview of the state of the art (theme tree)",
        "#### Theme 1 — broadest / background theory",
        "#### Theme 2 — progressively more specific",
        "### 3.3 Critical discussion",
        "### Commentary on the literature (synthesis, not a parade of authors)",
        "",
        "## 4. Conclusion",
        "- Established theories/methods",
        "- Strengths and limitations",
        "- Open issues and challenges",
        "- Significance and future research",
        "",
    ]
    return "\n".join(lines)


def _proposal(topic: str, *, include_tables: bool = True) -> str:
    lines = [
        "# Research proposal outline",
        "",
        *_topic_line(topic),
        "## 1. Introduction",
        "- Project background",
        "- Project motivation",
        "- Research questions and hypotheses (cite references specifically)",
        "",
        "## 2. Description of the project",
        "- Problem statement",
        "- Project aim / goal",
        "- Project objectives",
        "  - Secondary-data-based objectives",
        "  - Primary-data-based objectives",
        "- Deliverables and milestones",
        "- Project roadmap",
        "",
        "## 3. Literature review",
        "- Taxonomy, key concepts and theories",
        "- Critical review of academic and professional literature",
        "- Research gaps and how the project addresses them",
        "",
        "## 4. Project methods",
        "- Project type",
        "- Research methodology",
        "- Artefact creation methods",
        "  - Software/systems: design (incl. analysis), development "
        "(prototyping/testing or configuration/experiments), deployment",
        "  - Data science: data pre-processing and EDA, model design, "
        "training and validation, deployment",
        "  - Hybrid: combine under a unified framework",
        "- Evaluation methods: data collection and analysis",
        "",
        "## 5. Project scheduling",
    ]
    if include_tables:
        lines.extend(
            [
                "",
                "| Stage | Activities | Expected outcomes | Resources | Dependencies |",
                "| --- | --- | --- | --- | --- |",
                "|  |  |  |  |  |",
            ]
        )
    lines.extend(
        [
            "",
            "## 6. Project risk management",
        ]
    )
    if include_tables:
        lines.extend(
            [
                "",
                "| Risk | Likelihood | Impact | Mitigation | Contingency |",
                "| --- | --- | --- | --- | --- |",
                "|  |  |  |  |  |",
            ]
        )
    lines.extend(
        [
            "",
            "## 7. References",
            "",
        ]
    )
    return "\n".join(lines)


def render_outline(
    kind: str = "literature-review",
    *,
    topic: str = "",
    include_tables: bool = True,
) -> str:
    """Render the literature-review or proposal heading/table skeleton."""
    if kind not in OUTLINE_KINDS:
        raise ConfigurationError(
            f"unknown outline kind {kind!r}; expected one of "
            f"{', '.join(OUTLINE_KINDS)}"
        )
    if kind == "literature-review":
        return _literature_review(topic)
    return _proposal(topic, include_tables=include_tables)
