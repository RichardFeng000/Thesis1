#!/usr/bin/env python3
"""Lightweight local knowledge retrieval for modeling flows."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
CASES_DIR = ROOT / "agent-knowledge" / "cases"
CASE_INDEX_DIR = ROOT / "agent-knowledge" / "indexes" / "cases"


_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]{2,}")

_GENERIC_TOKENS = {
    "a",
    "case",
    "example",
    "houdini",
    "python",
    "sop",
    "vfx",
    "一个",
    "案例",
    "工具",
    "工具分享",
    "学习",
    "学习分享",
    "分享",
    "小案例",
    "角色",
}

_MODELING_TECHNIQUE_TOKENS = {
    "attribute",
    "array",
    "bend",
    "boolean",
    "branch",
    "carve",
    "connect",
    "copy",
    "copy-to-points",
    "cross",
    "crystal",
    "curve",
    "density",
    "displacement",
    "edge",
    "edge transport",
    "extrude",
    "growth",
    "group",
    "guide",
    "heightfield",
    "iteration",
    "lattice",
    "mask",
    "matrix",
    "metaball",
    "noise",
    "normal",
    "outline",
    "path",
    "path search",
    "patch",
    "polyextrude",
    "project",
    "projection",
    "quaternion",
    "remesh",
    "resample",
    "rest",
    "scatter",
    "sdf",
    "seam",
    "sew",
    "shortest path",
    "smooth",
    "sweep",
    "taper",
    "topology",
    "uv",
    "vdb",
    "vex",
    "vop",
    "volume",
    "weave",
    "wrap",
    "位移",
    "体积",
    "体积融合",
    "体积塑型",
    "偏移",
    "倒角",
    "几何",
    "分支",
    "切割",
    "叉乘",
    "复制",
    "多分支",
    "属性",
    "属性驱动",
    "实例",
    "导向",
    "布尔",
    "布尔切割",
    "弯曲",
    "弯曲权重",
    "形变",
    "投射",
    "投影",
    "接缝",
    "挤出",
    "排列",
    "曲率",
    "曲线",
    "晶体",
    "最短路径",
    "朝向",
    "根茎",
    "梯度",
    "矩阵",
    "矩阵变换",
    "法线",
    "法线朝向",
    "流动线条",
    "混合",
    "生成",
    "程序化",
    "程序化生成",
    "穿插",
    "线条",
    "缠绕",
    "编织",
    "网格",
    "表面",
    "表面投射",
    "贴片",
    "轮廓",
    "轮廓提取",
    "连接",
    "重采样",
    "阵列",
    "随机",
    "随机排列",
    "面向",
    "面方向",
    "路径",
    "路径搜索",
    "边缘传输",
    "邻点",
    "镂空",
    "缝合",
    "补丁",
    "生长",
    "噪波",
    "噪波置换",
    "置换",
    "变换",
    "循环",
    "迭代",
    "密度",
    "齿轮",
    "塔柱",
}

_MODELING_INTENT_TOKENS = {
    "建模",
    "构建",
    "形体",
    "模型",
    "节点",
    "网络",
    "拓扑",
    "模块",
    "组织",
}

_BROAD_MODELING_TOKENS = {
    "建模",
    "构建",
    "形体",
    "模型",
    "节点",
    "网络",
    "模块",
    "组织",
    "生成",
    "程序化",
    "程序化生成",
}


def _tokens(text: str) -> set[str]:
    normalized = (text or "").lower()
    tokens: set[str] = set()
    for raw in _TOKEN_RE.findall(normalized):
        tokens.add(raw)
        if re.fullmatch(r"[\u4e00-\u9fff]{2,}", raw):
            max_len = min(6, len(raw))
            for length in range(2, max_len + 1):
                for start in range(0, len(raw) - length + 1):
                    tokens.add(raw[start:start + length])
    return tokens


def _searchable_tokens(tokens: set[str]) -> set[str]:
    return {token for token in tokens if token not in _GENERIC_TOKENS}


def _scoring_tokens(tokens: set[str]) -> set[str]:
    scoring = set()
    curated = _MODELING_TECHNIQUE_TOKENS | _MODELING_INTENT_TOKENS
    for token in tokens:
        if token in curated:
            scoring.add(token)
        elif re.fullmatch(r"[A-Za-z0-9_]+", token) and token not in _GENERIC_TOKENS:
            scoring.add(token)
    return scoring


def _load_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def _case_entries() -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for index_path in sorted(CASE_INDEX_DIR.glob("*.json")):
        index = _load_json(index_path)
        if not index:
            continue
        manifest_path = ROOT / str(index.get("manifest_path") or "")
        manifest = _load_json(manifest_path) if manifest_path.is_file() else None
        if manifest and isinstance(manifest.get("cases"), list):
            for item in manifest["cases"]:
                if not isinstance(item, dict):
                    continue
                title = str(item.get("title") or item.get("folder_name") or "")
                text = " ".join([
                    title,
                    str(item.get("folder_name") or ""),
                    str(item.get("month_folder") or ""),
                    str(item.get("category") or ""),
                    " ".join((item.get("extensions") or {}).keys()),
                ])
                entries.append({
                    "collection": index.get("title") or manifest.get("name") or index_path.stem,
                    "title": title,
                    "category": item.get("category"),
                    "relative_path": item.get("relative_path"),
                    "file_count": item.get("file_count"),
                    "extensions": item.get("extensions") or {},
                    "has_hip": item.get("has_hip"),
                    "has_hda": item.get("has_hda"),
                    "has_media": item.get("has_media"),
                    "tokens": _tokens(text),
                })
        else:
            text = " ".join([
                str(index.get("title") or ""),
                str(index.get("type") or ""),
                json.dumps(index.get("extension_counts_top20") or {}, ensure_ascii=False),
            ])
            entries.append({
                "collection": index.get("title") or index_path.stem,
                "title": index.get("title") or index_path.stem,
                "category": index.get("type"),
                "relative_path": index.get("case_path"),
                "file_count": index.get("file_count"),
                "extensions": index.get("extension_counts_top20") or {},
                "tokens": _tokens(text),
            })
    return entries


def _feedback_text(feedback: dict[str, Any] | None) -> str:
    if not feedback:
        return ""
    pieces = []
    for key in ("purpose", "assessment", "diagnostic", "error", "traceback"):
        if feedback.get(key):
            pieces.append(str(feedback[key]))
    if feedback.get("audit_result"):
        pieces.append(json.dumps(feedback["audit_result"], ensure_ascii=False, default=str))
    if feedback.get("execution_result"):
        pieces.append(json.dumps(feedback["execution_result"], ensure_ascii=False, default=str))
    if feedback.get("visual_result"):
        pieces.append(json.dumps(feedback["visual_result"], ensure_ascii=False, default=str))
    return "\n".join(pieces)


def _score_entries(query_text: str, limit: int) -> list[dict[str, Any]]:
    query_tokens = _tokens(query_text)
    searchable_query_tokens = _searchable_tokens(query_tokens)
    scoring_query_tokens = _scoring_tokens(searchable_query_tokens)
    query_technique_tokens = scoring_query_tokens & (_MODELING_TECHNIQUE_TOKENS | _MODELING_INTENT_TOKENS)
    scored: list[tuple[int, dict[str, Any]]] = []
    for entry in _case_entries():
        entry_tokens = set(entry.get("tokens") or set())
        searchable_entry_tokens = _searchable_tokens(entry_tokens)
        scoring_entry_tokens = _scoring_tokens(searchable_entry_tokens)
        overlap = scoring_query_tokens & scoring_entry_tokens
        generic_overlap = query_tokens & entry_tokens & _GENERIC_TOKENS
        technique_overlap = overlap & _MODELING_TECHNIQUE_TOKENS
        intent_overlap = overlap & _MODELING_INTENT_TOKENS
        broad_overlap = overlap & _BROAD_MODELING_TOKENS
        specific_overlap = overlap - _BROAD_MODELING_TOKENS
        if not overlap:
            continue
        score = len(overlap) * 8
        score += len(technique_overlap - _BROAD_MODELING_TOKENS) * 22
        score += len(intent_overlap - _BROAD_MODELING_TOKENS) * 8
        score += len(broad_overlap) * 2
        title = str(entry.get("title") or "")
        lowered = title.lower()
        for token in scoring_query_tokens:
            if token and token in lowered:
                score += 2 if token in _BROAD_MODELING_TOKENS else 6
        if query_technique_tokens and (technique_overlap - _BROAD_MODELING_TOKENS):
            score += 20
        if (query_technique_tokens - _BROAD_MODELING_TOKENS) and not specific_overlap:
            score -= 55
        if not technique_overlap and generic_overlap:
            score -= len(generic_overlap) * 12
        if score <= 0:
            continue
        if entry.get("has_hip"):
            score += 3
        if entry.get("has_hda"):
            score += 2
        item = dict(entry)
        item.pop("tokens", None)
        item["matched_keywords"] = sorted(overlap)
        item["matched_techniques"] = sorted(technique_overlap)
        item["generic_matches_ignored"] = sorted(generic_overlap)
        item["score"] = score
        scored.append((score, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:limit]]


def retrieve_knowledge(
    prompt: str,
    feedback: dict[str, Any] | None = None,
    *,
    queries: list[str] | None = None,
    limit: int = 6,
) -> dict[str, Any]:
    query_texts = [str(query).strip() for query in (queries or []) if str(query).strip()]
    if not query_texts:
        query_texts = ["\n".join(part for part in (prompt, _feedback_text(feedback)) if part)]

    merged: dict[str, dict[str, Any]] = {}
    per_query: list[dict[str, Any]] = []
    all_tokens: set[str] = set()
    for query in query_texts:
        all_tokens.update(_tokens(query))
        hits = _score_entries(query, limit)
        per_query.append({"query": query, "hits": hits})
        for hit in hits:
            key = str(hit.get("relative_path") or hit.get("title") or "")
            if not key:
                continue
            previous = merged.get(key)
            if previous is None or int(hit.get("score") or 0) > int(previous.get("score") or 0):
                merged[key] = hit

    hits = sorted(merged.values(), key=lambda item: int(item.get("score") or 0), reverse=True)[:limit]
    return {
        "queries": query_texts,
        "query_tokens": sorted(all_tokens),
        "hits": hits,
        "per_query": per_query,
        "source": str(CASE_INDEX_DIR),
    }


def format_knowledge_for_prompt(retrieval: dict[str, Any]) -> str:
    hits = retrieval.get("hits") or []
    if not hits:
        return (
            "<retrieved_knowledge>\n"
            "No local Houdini case matches were found for this generation loop.\n"
            "</retrieved_knowledge>"
        )
    lines = [
        "<retrieved_knowledge>",
        "Use these local Houdini case references as inspiration only. Do not copy file paths into generated Houdini code; infer techniques and node strategies.",
    ]
    for index, hit in enumerate(hits, start=1):
        ext_top = ", ".join(f"{k}:{v}" for k, v in list((hit.get("extensions") or {}).items())[:6])
        lines.append(
            f"{index}. {hit.get('title')} | collection={hit.get('collection')} | "
            f"category={hit.get('category')} | score={hit.get('score')} | "
            f"matched={', '.join(hit.get('matched_keywords') or []) or '-'} | "
            f"techniques={', '.join(hit.get('matched_techniques') or []) or '-'} | "
            f"path={hit.get('relative_path')} | files={hit.get('file_count')} | ext={ext_top}"
        )
    lines.append("</retrieved_knowledge>")
    return "\n".join(lines)
