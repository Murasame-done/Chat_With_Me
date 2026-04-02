"""Markdown-first PageIndex adapter backed by Redis and cache files."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Callable

from backend.app.services.markdown_index import parse_markdown_document, select_relevant_nodes
from backend.app.services.redis_store import RedisStateStore
from backend.app.services.text_match import token_score


class PageIndexAdapter:
    def __init__(
        self,
        cache_dir: Path,
        store: RedisStateStore,
        *,
        selector_mode: str = "deterministic",
        llm_selector: Callable[[str, list[dict[str, Any]]], list[str]] | None = None,
    ) -> None:
        self.cache_dir = cache_dir
        self.store = store
        self.selector_mode = selector_mode
        self.llm_selector = llm_selector

    def _tree_key(self, document_id: str) -> str:
        return f"pageindex:tree:{document_id}"

    def ingest_documents(self, base_id: str, documents: list[dict[str, Any]]) -> int:
        ingested = 0
        for document in documents:
            nodes = parse_markdown_document(
                title=document["title"],
                content=document.get("content") or document["title"],
            )
            payload = {
                "document_id": document["id"],
                "base_id": base_id,
                "title": document["title"],
                "source_path": document.get("source_path"),
                "tree": [
                    {
                        "node_id": node.node_id,
                        "title": node.title,
                        "summary": node.summary,
                        "level": node.level,
                        "line_range": [node.line_start, node.line_end],
                        "tree_path": node.tree_path,
                        "heading_path": node.heading_path,
                        "parent_node_id": node.parent_node_id,
                        "children": node.children,
                        "text": node.text,
                    }
                    for node in nodes
                ],
            }
            self.store.set_json(self._tree_key(document["id"]), payload)
            cache_path = self.cache_dir / base_id
            cache_path.mkdir(parents=True, exist_ok=True)
            with (cache_path / f"{document['id']}.json").open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
            ingested += 1
        return ingested

    def _candidate_documents(self, filters: dict[str, Any]) -> list[dict[str, Any]]:
        document_id = filters.get("document_id")
        if document_id:
            payload = self.store.get_json(self._tree_key(document_id))
            return [payload] if payload else []
        base_id = filters.get("base_id")
        if not base_id:
            return []
        docs = self.store.hgetall_json(f"kb:docs:{base_id}")
        payloads: list[dict[str, Any]] = []
        for document_payload in docs.values():
            payload = self.store.get_json(self._tree_key(document_payload["document_id"]))
            if payload:
                payloads.append(payload)
        return payloads

    def _apply_llm_selector(
        self,
        *,
        query: str,
        candidate_nodes: list[dict[str, Any]],
    ) -> set[str]:
        if self.llm_selector is None:
            return set()
        try:
            return set(self.llm_selector(query, candidate_nodes))
        except Exception:
            return set()

    def query(
        self,
        query: str,
        *,
        top_k: int = 3,
        filters: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        filters = filters or {}
        hits: list[dict[str, Any]] = []
        candidate_documents = self._candidate_documents(filters)
        trace_nodes: list[dict[str, Any]] = []
        for document in candidate_documents:
            ranked_nodes = select_relevant_nodes(
                [
                    type("NodeProxy", (), node)()
                    for node in document.get("tree", [])
                ],
                query,
                scorer=token_score,
            )
            candidate_nodes = [document["tree"][int(node.node_id) - 1] for node in ranked_nodes if node.node_id.isdigit()]
            if not candidate_nodes:
                candidate_nodes = document.get("tree", [])
            llm_selected = self._apply_llm_selector(query=query, candidate_nodes=candidate_nodes[: max(top_k * 2, 4)])

            for node in candidate_nodes:
                score = token_score(query, f"{node.get('title', '')}\n{node.get('summary', '')}\n{node.get('text', '')}")
                if score <= 0:
                    continue
                llm_selected_flag = bool(llm_selected) and node["node_id"] in llm_selected
                if self.selector_mode == "deepseek" and llm_selected and not llm_selected_flag:
                    continue
                hits.append(
                    {
                        "id": f"{document['document_id']}::{node['node_id']}",
                        "text": node["summary"],
                        "score": score + (1.0 if llm_selected_flag else 0.0),
                        "source": "pageindex",
                        "pageindex_node_id": node["node_id"],
                        "pageindex_title": node["title"],
                        "pageindex_line_range": node["line_range"],
                        "metadata": {
                            "document_id": document["document_id"],
                            "base_id": document["base_id"],
                            "pageindex_reasoning_selected": llm_selected_flag or self.selector_mode == "deterministic",
                            "tree_path": node["tree_path"],
                            "heading_path": node["heading_path"],
                        },
                    }
                )
                trace_nodes.append(
                    {
                        "document_id": document["document_id"],
                        "node_id": node["node_id"],
                        "title": node["title"],
                        "line_range": node["line_range"],
                        "selected_by_llm": llm_selected_flag,
                        "tree_path": node["tree_path"],
                    }
                )
        hits = sorted(hits, key=lambda item: item["score"], reverse=True)[:top_k]
        return {
            "results": deepcopy(hits),
            "trace": {
                "pageindex_selected_nodes": trace_nodes[:top_k],
                "tree_search_prompt_doc_count": len(candidate_documents),
            },
        }

    def base_status(self, base_id: str) -> dict[str, Any]:
        docs = self.store.hgetall_json(f"kb:docs:{base_id}")
        cache_count = 0
        for payload in docs.values():
            if self.store.get_json(self._tree_key(payload["document_id"])):
                cache_count += 1
        return {
            "base_id": base_id,
            "status": "ready",
            "pageindex_cache_count": cache_count,
        }
