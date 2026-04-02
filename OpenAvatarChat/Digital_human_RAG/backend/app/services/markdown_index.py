"""Shared Markdown parsing helpers for PageIndex and Milvus ingestion."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


HEADER_RE = re.compile(r"^(#{1,6})\s+(.+)$")
CODE_FENCE_RE = re.compile(r"^```")


@dataclass(slots=True)
class MarkdownNode:
    node_id: str
    title: str
    level: int
    line_start: int
    line_end: int
    text: str
    summary: str
    heading_path: str
    tree_path: str
    parent_node_id: str | None
    children: list[str] = field(default_factory=list)


def _iter_headers(lines: list[str]) -> list[dict[str, Any]]:
    headers: list[dict[str, Any]] = []
    in_code = False
    for index, line in enumerate(lines, start=1):
        stripped = line.rstrip()
        if CODE_FENCE_RE.match(stripped.strip()):
            in_code = not in_code
            continue
        if in_code:
            continue
        matched = HEADER_RE.match(stripped.strip())
        if not matched:
            continue
        headers.append(
            {
                "level": len(matched.group(1)),
                "title": matched.group(2).strip(),
                "line": index,
            }
        )
    return headers


def parse_markdown_document(*, title: str, content: str) -> list[MarkdownNode]:
    lines = content.splitlines()
    headers = _iter_headers(lines)

    if not headers:
        body = content.strip() or title
        return [
            MarkdownNode(
                node_id="0001",
                title=title,
                level=1,
                line_start=1,
                line_end=max(1, len(lines)),
                text=body,
                summary=body[:240].strip(),
                heading_path=title,
                tree_path="/0001",
                parent_node_id=None,
                children=[],
            )
        ]

    nodes: list[MarkdownNode] = []
    stack: list[MarkdownNode] = []
    for index, header in enumerate(headers, start=1):
        start_line = header["line"]
        end_line = headers[index]["line"] - 1 if index < len(headers) else len(lines)
        section_lines = lines[start_line - 1 : end_line]
        section_text = "\n".join(section_lines).strip()
        node_id = str(index).zfill(4)

        while stack and stack[-1].level >= header["level"]:
            stack.pop()

        parent = stack[-1] if stack else None
        heading_titles = [node.title for node in stack] + [header["title"]]
        tree_path = "/" + "/".join([node.node_id for node in stack] + [node_id])
        node = MarkdownNode(
            node_id=node_id,
            title=header["title"],
            level=header["level"],
            line_start=start_line,
            line_end=end_line,
            text=section_text or header["title"],
            summary=(section_text or header["title"])[:240].strip(),
            heading_path=" / ".join(heading_titles),
            tree_path=tree_path,
            parent_node_id=parent.node_id if parent else None,
        )
        if parent:
            parent.children.append(node.node_id)
        nodes.append(node)
        stack.append(node)

    return nodes


def select_relevant_nodes(nodes: list[MarkdownNode], query: str, *, scorer) -> list[MarkdownNode]:
    ranked = []
    for node in nodes:
        score = scorer(query, f"{node.title}\n{node.summary}\n{node.text}")
        if score <= 0:
            continue
        ranked.append((score, node))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [node for _, node in ranked]
