"""PaperMind core pipeline.

借鉴来源：
- AcademicRAG: 分块带元数据、schema 化抽取、概念图谱、论文对比工具。
- PaperQA2: 解析→分块→检索→证据摘要→带引用回答。
- llm-literature-knowledge-graph: schema-first 抽取、mock provider、NetworkX/PyVis 图谱导出。

本模块只依赖 Python 标准库；PDF 解析在 pypdf 可用时自动启用。
"""

from __future__ import annotations

import json
import math
import os
import re
from collections import Counter, defaultdict
from typing import Any, Dict, Iterable, List, Optional, Tuple

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200

# 章节名同时支持中文与英文，使真实英文 PDF 也能正确切分
SECTION_NAMES = [
    "摘要", "引言", "方法", "数据集", "实验结果", "结论",
    "Abstract", "Introduction", "Methods", "Method", "Dataset", "Results", "Conclusion",
]

# 句式触发词：中英双语，覆盖真实英文论文
CONTRIBUTION_CUES = ["提出", "引入", "结合", "本文", "propose", "present", "introduce", "we develop", "we design"]
RESULT_CUES = ["实验", "结果", "提升", "取得", "优于", "results show", "achieve", "outperform", "we demonstrate", "improves"]
LIMITATION_CUES = ["局限", "不足", "差距", "仍存在", "limitation", "however", "remains a challenge", "drawback"]
FUTURE_CUES = ["未来", "后续", "future work", "future studies", "in future"]
PROBLEM_CUES = ["关键", "问题", "挑战", "需要", "困难", "成本", "效率", "challenge", "problem", "need", "cost", "efficient"]

TASK_KEYWORDS = [
    "结构预测", "序列设计", "活性预测", "序列优化", "分子性质预测", "候选生成",
    "structure prediction", "sequence design", "activity prediction", "sequence optimization",
    "property prediction", "candidate generation", "drug discovery", "molecule generation",
]
METHOD_KEYWORDS = [
    "CycloGraph", "MultiTask-AMP", "ProteinMPNN", "ESM-2", "图神经网络",
    "图注意力网络", "主动学习", "一维卷积", "双向长短期记忆网络", "CNN", "SVM",
    "随机采样", "分子动力学模拟",
    "diffusion model", "diffusion modeling", "generative model", "generative AI",
    "large language model", "transformer", "graph neural network", "active learning",
    "molecular dynamics", "reinforcement learning", "Bayesian optimization", "fine-tuning",
]
DATASET_KEYWORDS = ["CYCLOPep-DB", "AMPdb", "PeptideBench", "PDB", "UniProt", "ChEMBL", "ZINC", "MoleculeNet"]
METRIC_KEYWORDS = [
    "RMSD", "TM-score", "AUC", "敏感性", "Hit rate", "结合亲和力", "最小抑菌浓度",
    "precision", "recall", "F1", "accuracy", "ROC-AUC", "MIC", "specificity",
]
CONCEPT_KEYWORDS = [
    "环肽", "抗菌肽", "多肽设计", "结构预测", "序列设计", "活性预测",
    "深度学习", "图神经网络", "主动学习", "蛋白质语言模型", "耐药菌", "药物发现",
    "antimicrobial peptide", "cyclic peptide", "peptide design", "protein language model",
    "deep learning", "drug discovery", "antibiotic", "low toxicity",
]

SCHEMA_VERSION = "1.0"


def _read_text(path: str) -> str:
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8", "gb18030", "utf-16"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _extract_pdf_text(path: str) -> str:
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError:
        raise RuntimeError(
            "未安装 PDF 解析依赖。请执行 pip install pypdf，或先把论文转换为 .txt/.md 后上传。"
        )
    reader = PdfReader(path)
    parts = []
    for i, page in enumerate(reader.pages, start=1):
        parts.append(f"\n[第{i}页]\n{page.extract_text() or ''}")
    return "".join(parts)


def load_documents(paths: Iterable[str]) -> List[Dict[str, Any]]:
    docs = []
    for idx, path in enumerate(paths, start=1):
        ext = os.path.splitext(path)[1].lower()
        if ext == ".pdf":
            text = _extract_pdf_text(path)
        else:
            text = _read_text(path)
        doc_id = f"paper{idx}_{os.path.splitext(os.path.basename(path))[0]}"
        meta = parse_metadata(text, os.path.basename(path))
        docs.append({
            "doc_id": doc_id,
            "source_file": os.path.basename(path),
            "title": meta["title"],
            "authors": meta["authors"],
            "year": meta["year"],
            "venue": meta["venue"],
            "text": text,
        })
    return docs


def parse_metadata(text: str, fallback: str) -> Dict[str, Any]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    result = {"title": fallback, "authors": [], "year": "", "venue": ""}
    for ln in lines[:20]:
        if ln.startswith("标题：") or ln.startswith("Title:"):
            result["title"] = ln.split("：", 1)[-1].split(":", 1)[-1].strip()
        elif ln.startswith("作者：") or ln.startswith("Authors:"):
            value = ln.split("：", 1)[-1].split(":", 1)[-1].strip()
            result["authors"] = [a.strip() for a in re.split(r"[,，、]", value) if a.strip()]
        elif ln.startswith("年份：") or ln.startswith("Year:"):
            result["year"] = re.sub(r"\D", "", ln)[:4]
        elif ln.startswith("来源：") or ln.startswith("Source:"):
            result["venue"] = ln.split("：", 1)[-1].split(":", 1)[-1].strip()
    # 兜底：从文件名/正文前几行提取 4 位年份（如 2026-NC-...）
    if not result["year"]:
        m = re.search(r"(19|20)\d{2}", fallback + " " + " ".join(lines[:5]))
        if m:
            result["year"] = m.group(0)
    return result


def split_sections(text: str) -> Dict[str, str]:
    sections: Dict[str, List[str]] = defaultdict(list)
    current = "正文"
    skip_prefixes = ("标题：", "作者：", "年份：", "来源：", "Title:", "Authors:", "Year:", "Source:", "课程演示用模拟论文文本")
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(skip_prefixes):
            continue
        matched = None
        for name in SECTION_NAMES:
            if stripped.startswith(name):
                matched = name
                break
        if matched:
            current = matched
            remainder = stripped[len(matched):].lstrip("：: ").strip()
            if remainder:
                sections[current].append(remainder)
            continue
        if stripped:
            sections[current].append(stripped)
    return {k: " ".join(v) for k, v in sections.items()}


def chunk_text(doc: Dict[str, Any], chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[Dict[str, Any]]:
    sections = split_sections(doc["text"])
    chunks = []
    counter = 0
    for section, body in sections.items():
        if not body:
            continue
        start = 0
        while start < len(body):
            end = min(start + chunk_size, len(body))
            piece = body[start:end]
            chunks.append({
                "chunk_id": f"{doc['doc_id']}_c{counter}",
                "doc_id": doc["doc_id"],
                "title": doc["title"],
                "section": section,
                "text": piece,
                "citation": f"{doc['title']} · {section}",
            })
            counter += 1
            if end >= len(body):
                break
            start = max(0, end - overlap)
    return chunks


def _sentences(text: str) -> List[str]:
    # 同时支持中文句号与英文句号/分号；先按换行拆，再按标点拆，避免英文长段落混成一句
    parts = re.split(r"[\n\r]+|[。！？!?;；]", text)
    return [s.strip() for s in parts if s.strip()]


def _pick(text: str, keywords: Iterable[str]) -> List[str]:
    """大小写不敏感地匹配术语，命中后返回词表中的标准写法。"""
    lowered = text.lower()
    found = []
    for kw in keywords:
        if kw.lower() in lowered and kw not in found:
            found.append(kw)
    return found


def _first_sentence_with(text: str, keywords: Iterable[str]) -> str:
    for sentence in _sentences(text):
        if any(k.lower() in sentence.lower() for k in keywords):
            return sentence
    return ""


# LLM 有时会把字符串字段输出成列表、把列表字段输出成字符串（字段类型漂移）。
# 在数据入口统一归一化，避免下游 .split() / '、'.join() 因类型不符而崩溃。
_TEXT_FIELDS = [
    "title", "year", "venue", "abstract", "research_problem", "task",
    "method_name", "methodology",
]
_LIST_FIELDS = [
    "authors", "contributions", "datasets", "baselines", "metrics",
    "main_results", "limitations", "future_work", "related_papers", "keywords",
]


def _as_text(value: Any) -> str:
    """把字符串/列表/None 统一转成用顿号连接的字符串。"""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (list, tuple)):
        return "、".join(_as_text(item) for item in value if item not in (None, ""))
    if isinstance(value, dict):
        return "、".join(_as_text(v) for v in value.values() if v not in (None, ""))
    return str(value)


def _as_list(value: Any) -> List[str]:
    """把字符串/列表/None 统一转成字符串列表（兼容顿号、逗号、分号、换行分隔）。"""
    if value is None:
        return []
    if isinstance(value, str):
        parts = re.split(r"[、,，;；\n\r]+", value)
        return [p.strip() for p in parts if p.strip()]
    if isinstance(value, (list, tuple)):
        return [_as_text(item) for item in value if item not in (None, "")]
    if isinstance(value, dict):
        return [_as_text(v) for v in value.values() if v not in (None, "")]
    return [_as_text(value)]


def _normalize_paper(data: Dict[str, Any], doc: Dict[str, Any]) -> Dict[str, Any]:
    """归一化抽取结果字段类型，并补齐 doc 中的基础元数据。"""
    out = dict(data)
    for field in _TEXT_FIELDS:
        if field in out:
            out[field] = _as_text(out[field])
    for field in _LIST_FIELDS:
        if field in out:
            out[field] = _as_list(out[field])
    if not isinstance(out.get("confidence"), dict):
        out["confidence"] = {}
    for field in ("doc_id", "source_file", "title", "authors", "year", "venue"):
        if not out.get(field):
            out[field] = doc.get(field, "" if field in ("title", "year", "venue") else [])
    out.setdefault("schema_version", SCHEMA_VERSION)
    out.setdefault("extractor", "llm")
    out["abstract"] = out.get("abstract") or _as_text(doc.get("text", ""))[:300]
    return out


def extract_paper(doc: Dict[str, Any], llm_client: Optional[Any] = None) -> Dict[str, Any]:
    """Schema-first extraction with heuristic fallback.

    Schema 参考 llm-literature-knowledge-graph，字段参考 AcademicRAG 的 constructs/methods/claims。
    """
    sections = split_sections(doc["text"])
    abstract = (
        sections.get("摘要") or sections.get("Abstract")
        or sections.get("正文", "")[:300]
    )
    all_text = doc["text"]
    llm_error = ""

    if llm_client is not None:
        try:
            data = llm_client.extract(all_text)
            if isinstance(data, dict) and data.get("title"):
                # 关键修复：先归一化字段类型，再交给下游构建图谱/报告。
                # 大模型常把 task/method_name 返回为列表，直接 .split() 会崩溃。
                return _normalize_paper(data, doc)
        except Exception as exc:
            # 把失败原因随结果返回，方便界面提示，而不是静默回退
            llm_error = f"{type(exc).__name__}: {exc}"

    intro = sections.get("引言", "") or sections.get("Introduction", "") or all_text
    research_problem = _first_sentence_with(intro, PROBLEM_CUES) or (_sentences(all_text)[0] if _sentences(all_text) else "")

    contributions = [s for s in _sentences(all_text) if any(k.lower() in s.lower() for k in CONTRIBUTION_CUES)][:3]
    main_results = [s for s in _sentences(all_text) if any(k.lower() in s.lower() for k in RESULT_CUES)][:3]
    limitations = [s for s in _sentences(all_text) if any(k.lower() in s.lower() for k in LIMITATION_CUES)][:2]
    future_work = [s for s in _sentences(all_text) if any(k.lower() in s.lower() for k in FUTURE_CUES)]

    method_text = f"{doc['title']} {abstract} {sections.get('方法', '')} {sections.get('Methods', '')} {sections.get('Method', '')}"
    methods = _pick(method_text, METHOD_KEYWORDS)
    tasks = _pick(all_text, TASK_KEYWORDS)
    datasets = _pick(all_text, DATASET_KEYWORDS)
    metrics = _pick(all_text, METRIC_KEYWORDS)
    concepts = _pick(all_text, CONCEPT_KEYWORDS)
    baselines = [m for m in methods if m in {"CNN", "SVM", "随机采样"}]

    return {
        "schema_version": SCHEMA_VERSION,
        "extractor": "heuristic",
        "llm_error": llm_error,
        "doc_id": doc["doc_id"],
        "source_file": doc["source_file"],
        "title": doc["title"],
        "authors": doc["authors"],
        "year": doc["year"],
        "venue": doc["venue"],
        "abstract": abstract,
        "research_problem": research_problem,
        "task": "、".join(tasks) if tasks else "未识别",
        "method_name": "、".join(methods) if methods else "未识别",
        "contributions": contributions,
        "methodology": (sections.get("方法") or sections.get("Methods") or sections.get("Method", ""))[:500],
        "datasets": datasets,
        "baselines": baselines,
        "metrics": metrics,
        "main_results": main_results,
        "limitations": limitations,
        "future_work": future_work,
        "related_papers": [],
        "keywords": list(dict.fromkeys(concepts + methods + tasks)),
        "confidence": {
            "datasets": 0.95 if datasets else 0.3,
            "baselines": 0.8 if baselines else 0.4,
            "metrics": 0.95 if metrics else 0.3,
            "methodology": 0.85 if (sections.get("方法") or sections.get("Methods") or sections.get("Method")) else 0.4,
        },
    }


def extract_all(docs: List[Dict[str, Any]], llm_client: Optional[Any] = None) -> List[Dict[str, Any]]:
    return [extract_paper(doc, llm_client=llm_client) for doc in docs]


def _node(label: str, node_type: str, paper_id: str, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    node = {
        "id": f"{node_type}:{label}",
        "label": label,
        "type": node_type,
        "papers": [paper_id],
    }
    if extra:
        node.update(extra)
    return node


def build_graph(papers: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Build a concept graph. Uses NetworkX when available, with a pure-Python fallback."""
    nodes: Dict[str, Dict[str, Any]] = {}
    edges: List[Dict[str, Any]] = []

    def add_node(node: Dict[str, Any]) -> None:
        nid = node["id"]
        if nid in nodes:
            for p in node.get("papers", []):
                if p not in nodes[nid]["papers"]:
                    nodes[nid]["papers"].append(p)
        else:
            nodes[nid] = node

    def add_edge(source: str, target: str, edge_type: str, paper_id: str) -> None:
        if source == target:
            return
        key = (source, target, edge_type)
        for e in edges:
            if (e["source"], e["target"], e["type"]) == key:
                if paper_id not in e["papers"]:
                    e["papers"].append(paper_id)
                return
        edges.append({"source": source, "target": target, "type": edge_type, "papers": [paper_id]})

    for p in papers:
        pid = p["doc_id"]
        title = _as_text(p.get("title")) or "未命名论文"
        add_node(_node(title, "paper", pid, {"year": _as_text(p.get("year")), "abstract": _as_text(p.get("abstract"))[:200]}))

        methods = [m for m in _as_list(p.get("method_name")) if m and m != "未识别"]
        methods += _as_list(p.get("keywords"))
        methods = list(dict.fromkeys(methods))

        paper_node_id = f"paper:{title}"
        for method in methods:
            if method in TASK_KEYWORDS:
                add_node(_node(method, "task", pid))
                add_edge(paper_node_id, f"task:{method}", "研究任务", pid)
            elif method in CONCEPT_KEYWORDS or method in ["多肽设计", "药物发现", "耐药菌"]:
                add_node(_node(method, "concept", pid))
                add_edge(paper_node_id, f"concept:{method}", "涉及概念", pid)
            elif method.startswith("paper") or method == "未识别":
                continue
            else:
                add_node(_node(method, "method", pid))
                add_edge(paper_node_id, f"method:{method}", "使用方法", pid)

        for task in _as_list(p.get("task")):
            if task and task != "未识别":
                add_node(_node(task, "task", pid))
                add_edge(paper_node_id, f"task:{task}", "研究任务", pid)

        for dataset in _as_list(p.get("datasets")):
            add_node(_node(dataset, "dataset", pid))
            add_edge(paper_node_id, f"dataset:{dataset}", "使用数据集", pid)

        for metric in _as_list(p.get("metrics")):
            add_node(_node(metric, "metric", pid))
            add_edge(paper_node_id, f"metric:{metric}", "报告指标", pid)

    # 跨论文关联：共享节点自动产生论文间的间接关系，并写入 analysis。
    shared: Dict[str, List[str]] = defaultdict(list)
    for n in nodes.values():
        if n["type"] in {"method", "dataset", "task", "concept", "metric"} and len(n["papers"]) > 1:
            shared[n["label"]] = n["papers"]

    analysis = {
        "node_count": len(nodes),
        "edge_count": len(edges),
        "shared_entities": [
            {"entity": k, "papers": v, "paper_count": len(v)}
            for k, v in sorted(shared.items(), key=lambda x: -len(x[1]))
        ],
        "type_counts": dict(Counter(n["type"] for n in nodes.values())),
    }

    try:
        import networkx as nx  # type: ignore
        g = nx.Graph()
        for n in nodes.values():
            g.add_node(n["id"], **n)
        for e in edges:
            g.add_edge(e["source"], e["target"], **e)
        analysis["networkx_nodes"] = g.number_of_nodes()
        analysis["networkx_edges"] = g.number_of_edges()
    except ImportError:
        analysis["networkx_nodes"] = "NetworkX 未安装，使用内置图结构"
        analysis["networkx_edges"] = None

    return {"nodes": list(nodes.values()), "edges": edges, "analysis": analysis}


def compare_papers(papers: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    rows = []
    for p in papers:
        rows.append({
            "论文": _as_text(p.get("title")),
            "年份": _as_text(p.get("year")),
            "研究任务": _as_text(p.get("task")),
            "核心方法": _as_text(p.get("method_name")),
            "数据集": "、".join(_as_list(p.get("datasets"))),
            "基线": "、".join(_as_list(p.get("baselines"))),
            "评价指标": "、".join(_as_list(p.get("metrics"))),
            "主要结果": (_as_list(p.get("main_results")) or [""])[0],
            "局限": (_as_list(p.get("limitations")) or [""])[0],
        })
    return rows


def _tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9-]+", text.lower())
    cn = re.findall(r"[\u4e00-\u9fff]", text)
    tokens += ["".join(cn[i:i + 2]) for i in range(len(cn) - 1)]
    return tokens


def retrieve(chunks: List[Dict[str, Any]], question: str, top_k: int = 6) -> List[Dict[str, Any]]:
    """TF-IDF retrieval borrowed from PaperQA2's evidence stage (keyword side)."""
    docs_tokens = [_tokenize(c["text"]) for c in chunks]
    df: Counter = Counter()
    for toks in docs_tokens:
        df.update(set(toks))
    n = len(chunks)
    idf = {t: math.log((n + 1) / (d + 1)) + 1 for t, d in df.items()}

    q_tokens = _tokenize(question)
    q_tf = Counter(q_tokens)
    q_vec = {t: (1 + math.log(tf)) * idf.get(t, 1.0) for t, tf in q_tf.items()}

    scored = []
    for chunk, toks in zip(chunks, docs_tokens):
        tf = Counter(toks)
        vec = {t: (1 + math.log(c)) * idf.get(t, 1.0) for t, c in tf.items() if t in idf}
        dot = sum(q_vec.get(t, 0) * v for t, v in vec.items())
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1
        d_norm = math.sqrt(sum(v * v for v in vec.values())) or 1
        score = dot / (q_norm * d_norm)
        scored.append({**chunk, "score": round(score, 4)})

    scored.sort(key=lambda x: -x["score"])
    return scored[:top_k]


def answer_question(question: str, papers: List[Dict[str, Any]], chunks: List[Dict[str, Any]], llm_client: Optional[Any] = None) -> Dict[str, Any]:
    """PaperQA2-style: retrieve evidence, summarize, then answer with citations."""
    evidence = retrieve(chunks, question, top_k=6)
    if llm_client is not None:
        try:
            context = "\n".join(
                f"[{i + 1}] {e['citation']}\n{e['text'][:600]}" for i, e in enumerate(evidence)
            )
            answer = llm_client.answer(question, context)
            return {"answer": answer, "evidence": evidence, "mode": "llm"}
        except Exception:
            pass

    top = evidence[:3]
    joined = "；".join(
        f"{e['citation']}：{_first_sentence_with(e['text'], _tokenize(question)) or e['text'][:80]}"
        for e in top
    )
    answer = (
        f"根据当前论文知识库，与“{question}”最相关的证据来自：{joined}。"
        "以上结论仅基于已上传/示范论文，引用位置可在证据列表中查看。"
    )
    return {"answer": answer, "evidence": evidence, "mode": "heuristic"}


def generate_report(papers: List[Dict[str, Any]], graph: Dict[str, Any]) -> str:
    lines = [
        "# PaperMind 论文对比分析报告",
        "",
        "## 1. 论文概况",
        "",
    ]
    for p in papers:
        lines.append(f"- **{_as_text(p.get('title')) or '未命名论文'}**（{_as_text(p.get('year')) or '年份未知'}）：任务={_as_text(p.get('task'))}；方法={_as_text(p.get('method_name'))}；数据集={'、'.join(_as_list(p.get('datasets')))}。")
    lines += ["", "## 2. 横向对比", "", "| 论文 | 任务 | 方法 | 数据集 | 指标 |", "|---|---|---|---|---|"]
    for p in papers:
        title = _as_text(p.get("title")) or "未命名论文"
        lines.append(f"| {title[:24]}{'…' if len(title) > 24 else ''} | {_as_text(p.get('task'))} | {_as_text(p.get('method_name'))} | {'、'.join(_as_list(p.get('datasets')))} | {'、'.join(_as_list(p.get('metrics')))} |")
    lines += ["", "## 3. 研究关联", ""]
    if graph["analysis"]["shared_entities"]:
        for item in graph["analysis"]["shared_entities"]:
            lines.append(f"- **{item['entity']}** 被 {item['paper_count']} 篇论文共享：{'、'.join(item['papers'])}")
    else:
        lines.append("- 当前论文集合未发现跨论文共享实体。")
    lines += ["", "## 4. 研究空白建议", ""]
    all_text = " ".join(" ".join(_as_list(p.get("keywords"))) for p in papers)
    if "主动学习" not in all_text:
        lines.append("- 可引入主动学习策略，提高候选筛选效率。")
    if "结构预测" in all_text and "序列设计" in all_text:
        lines.append("- 可探索“结构预测—序列设计—活性验证”一体化闭环流程。")
    lines.append("- 可增加真实湿实验数据与跨数据集泛化评估。")
    return "\n".join(lines)
