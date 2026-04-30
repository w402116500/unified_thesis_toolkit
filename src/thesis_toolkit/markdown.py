from __future__ import annotations

import re
from dataclasses import dataclass


SPLIT_MODE_SECTION = "section"
SPLIT_MODE_BLOCK = "block"
SPLIT_MODE_CHOICES = (SPLIT_MODE_SECTION, SPLIT_MODE_BLOCK)

SECTION_HEADING_PATTERN = re.compile(r"(?m)^(#{2,3})\s+(.*)$")
DOCUMENT_HEADING_PATTERN = re.compile(r"(?m)^(#{1,6})\s+(.*)$")
BLOCK_SPLIT_PATTERN = re.compile(r"(?m)^(?=#{1,4}\s+)")


@dataclass(frozen=True)
class MarkdownSection:
    index: int
    level: int
    title: str
    heading_line: str
    body: str
    markdown: str
    start: int
    end: int


def normalize_split_mode(split_mode: str) -> str:
    if split_mode not in SPLIT_MODE_CHOICES:
        raise ValueError(f"Unsupported split mode: {split_mode}")
    return split_mode


def split_markdown_blocks(markdown_text: str) -> list[str]:
    return BLOCK_SPLIT_PATTERN.split(markdown_text)


def _build_section(index: int, match: re.Match[str], markdown_text: str, end: int) -> MarkdownSection:
    start = match.start()
    block = markdown_text[start:end]
    heading_line = match.group(0)
    title = match.group(2).strip()
    level = len(match.group(1))

    line_end = block.find("\n")
    if line_end == -1:
        body = ""
    else:
        body = block[line_end + 1 :]

    return MarkdownSection(
        index=index,
        level=level,
        title=title,
        heading_line=heading_line,
        body=body,
        markdown=block,
        start=start,
        end=end,
    )


def split_markdown_sections(markdown_text: str, fallback_to_document: bool = True) -> list[MarkdownSection]:
    matches = list(SECTION_HEADING_PATTERN.finditer(markdown_text))
    sections: list[MarkdownSection] = []

    for idx, match in enumerate(matches, start=1):
        end = matches[idx].start() if idx < len(matches) else len(markdown_text)
        sections.append(_build_section(idx, match, markdown_text, end))

    if sections or not fallback_to_document or not markdown_text.strip():
        return sections

    document_match = DOCUMENT_HEADING_PATTERN.search(markdown_text)
    if document_match:
        return [_build_section(1, document_match, markdown_text, len(markdown_text))]

    return [
        MarkdownSection(
            index=1,
            level=1,
            title="全文",
            heading_line="",
            body=markdown_text,
            markdown=markdown_text,
            start=0,
            end=len(markdown_text),
        )
    ]


def replace_section_body(markdown_text: str, block_index: int, new_body: str) -> str:
    sections = split_markdown_sections(markdown_text)
    if not sections:
        raise ValueError("No ##/### sections found in markdown text.")

    try:
        section = next(item for item in sections if item.index == block_index)
    except StopIteration as exc:
        raise IndexError(f"Section block index {block_index} was not found.") from exc

    replacement = section.heading_line
    normalized_body = new_body.strip("\n")
    if normalized_body:
        if replacement:
            replacement += "\n\n" + normalized_body
        else:
            replacement = normalized_body
    if not replacement.endswith("\n"):
        replacement += "\n"

    return markdown_text[: section.start] + replacement + markdown_text[section.end :]
