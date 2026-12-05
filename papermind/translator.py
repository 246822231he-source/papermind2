"""结果中文化模块：术语词典（离线）+ 可选 LLM 段落翻译。

设计目标：
- 不依赖网络也能把任务 / 方法 / 数据集 / 指标 / 概念等术语翻译成中文，
  解决英文论文抽取结果"字段全是英文"的问题。
- 配置免费 AI Key 后，摘要、贡献、结果、局限等整句也可由大模型翻译。
- 翻译只作用于展示层，不改原始抽取数据，JSON 下载仍保留原文。

借鉴 PaperQA2 的"证据层"思路：翻译后仍保留 citation / doc_id，引用可回溯。
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

# 英 → 中术语词典。键使用论文中的常见写法，匹配时忽略大小写。
TERM_ZH: Dict[str, str] = {
    # 研究任务
    "structure prediction": "结构预测",
    "sequence design": "序列设计",
    "activity prediction": "活性预测",
    "sequence optimization": "序列优化",
    "property prediction": "分子性质预测",
    "candidate generation": "候选生成",
    "drug discovery": "药物发现",
    "molecule generation": "分子生成",
    "drug design": "药物设计",
    # 方法 / 模型
    "diffusion modeling": "扩散建模",
    "diffusion model": "扩散模型",
    "generative model": "生成模型",
    "generative AI": "生成式人工智能",
    "large language model": "大语言模型",
    "protein language model": "蛋白质语言模型",
    "graph neural network": "图神经网络",
    "graph attention network": "图注意力网络",
    "active learning": "主动学习",
    "molecular dynamics": "分子动力学模拟",
    "molecular dynamics simulation": "分子动力学模拟",
    "reinforcement learning": "强化学习",
    "Bayesian optimization": "贝叶斯优化",
    "fine-tuning": "微调",
    "one-dimensional convolution": "一维卷积",
    "bidirectional LSTM": "双向长短期记忆网络",
    "random sampling": "随机采样",
    "transformer": "Transformer 架构",
    "CNN": "卷积神经网络（CNN）",
    "SVM": "支持向量机（SVM）",
    "ESM-2": "ESM-2 蛋白质语言模型",
    "ProteinMPNN": "ProteinMPNN 蛋白序列设计模型",
    "CycloGraph": "CycloGraph 环肽图模型",
    "MultiTask-AMP": "MultiTask-AMP 多任务抗菌肽模型",
    # 数据集
    "CYCLOPep-DB": "CYCLOPep-DB 环肽数据库",
    "AMPdb": "AMPdb 抗菌肽数据库",
    "PeptideBench": "PeptideBench 多肽基准数据集",
    "PDB": "PDB 蛋白质结构数据库",
    "UniProt": "UniProt 蛋白质数据库",
    "ChEMBL": "ChEMBL 生物活性数据库",
    "ZINC": "ZINC 化合物数据库",
    "MoleculeNet": "MoleculeNet 分子基准数据集",
    # 指标
    "RMSD": "均方根偏差（RMSD）",
    "TM-score": "TM-score 结构相似度",
    "ROC-AUC": "ROC 曲线下面积（ROC-AUC）",
    "AUC": "曲线下面积（AUC）",
    "Hit rate": "命中率（Hit rate）",
    "precision": "精确率",
    "recall": "召回率",
    "F1": "F1 值",
    "accuracy": "准确率",
    "specificity": "特异性",
    "sensitivity": "敏感性",
    "MIC": "最小抑菌浓度（MIC）",
    "minimum inhibitory concentration": "最小抑菌浓度（MIC）",
    "binding affinity": "结合亲和力",
    # 概念
    "antimicrobial peptide": "抗菌肽",
    "cyclic peptide": "环肽",
    "peptide design": "多肽设计",
    "protein language model": "蛋白质语言模型",
    "deep learning": "深度学习",
    "drug discovery": "药物发现",
    "antibiotic": "抗生素",
    "low toxicity": "低毒性",
    "toxicity": "毒性",
    "generative": "生成式",
    "generative modeling": "生成式建模",
    # 章节名（仅在整词出现时翻译；句中 Results show 等不误译）
    "Abstract": "摘要",
    "Introduction": "引言",
    "Methods": "方法",
    "Dataset": "数据集",
    "Conclusion": "结论",
}

# 单次替换：按长度降序，避免 "model" 抢先匹配 "diffusion model"；
# 每个词加字母数字边界，防止 "MIC" 命中 "Physicochemical" 这类单词内部。
_TERM_ITEMS = sorted(TERM_ZH.items(), key=lambda kv: -len(kv[0]))
_TERM_PATTERN = re.compile(
    "|".join(
        r"(?<![A-Za-z0-9])" + re.escape(k) + r"(?![A-Za-z0-9])"
        for k, _ in _TERM_ITEMS
    ),
    flags=re.IGNORECASE,
)
_TERM_LOOKUP = {k.lower(): v for k, v in TERM_ZH.items()}

SHORT_FIELDS = ["title", "task", "method_name", "datasets", "baselines", "metrics", "keywords"]
DEEP_FIELDS = [
    "abstract", "research_problem", "contributions", "methodology",
    "main_results", "limitations", "future_work",
]


def translate_text(text: Any, client: Optional[Any] = None, deep: bool = False) -> Any:
    """翻译单段文本；deep=True 且提供 client 时调用 LLM，失败自动回退词典。"""
    if not isinstance(text, str) or not text.strip():
        return text
    if deep and client is not None:
        try:
            data = client.translate({"text": text})
            value = data.get("text") if isinstance(data, dict) else None
            if isinstance(value, str) and value.strip():
                return value
        except Exception:
            pass
    return _TERM_PATTERN.sub(lambda m: _TERM_LOOKUP[m.group(0).lower()], text)


def _translate_value(value: Any) -> Any:
    if isinstance(value, str):
        return translate_text(value)
    if isinstance(value, list):
        return [_translate_value(v) for v in value]
    if isinstance(value, dict):
        return {k: _translate_value(v) for k, v in value.items()}
    return value


def translate_paper(paper: Dict[str, Any], client: Optional[Any] = None, deep: bool = False) -> Dict[str, Any]:
    """返回一份"中文展示版"论文，原始字典不被修改。"""
    out = dict(paper)
    # 保留原文标题，便于中文标题失真时回溯
    if isinstance(paper.get("title"), str) and re.search(r"[A-Za-z]", paper["title"]):
        out["原文标题"] = paper["title"]
    for key in SHORT_FIELDS:
        if key in out:
            out[key] = _translate_value(out[key])

    if deep and client is not None:
        payload = {k: paper.get(k) for k in DEEP_FIELDS if paper.get(k)}
        if payload:
            try:
                translated = client.translate(payload)
                if isinstance(translated, dict):
                    for key in DEEP_FIELDS:
                        if key in translated:
                            out[key] = translated[key]
                    out["_translation_mode"] = "llm"
                else:
                    raise ValueError("LLM 未返回 JSON 对象")
            except Exception:
                for key in DEEP_FIELDS:
                    out[key] = _translate_value(paper.get(key))
                out["_translation_mode"] = "dictionary"
        else:
            out["_translation_mode"] = "dictionary"
    else:
        for key in DEEP_FIELDS:
            out[key] = _translate_value(paper.get(key))
        out["_translation_mode"] = "dictionary"

    out["_translated"] = True
    return out


def translate_papers(papers: List[Dict[str, Any]], client: Optional[Any] = None, deep: bool = False) -> List[Dict[str, Any]]:
    return [translate_paper(p, client=client, deep=deep) for p in papers]


def translate_graph(graph: Dict[str, Any]) -> Dict[str, Any]:
    """翻译图谱节点标签；节点 id 保持不变，保证边仍能正确连接。"""
    out: Dict[str, Any] = {"nodes": [], "edges": list(graph.get("edges", [])), "analysis": {}}
    for node in graph.get("nodes", []):
        item = dict(node)
        item["label"] = translate_text(node.get("label", ""))
        if "abstract" in item:
            item["abstract"] = translate_text(item["abstract"])
        out["nodes"].append(item)
    analysis = dict(graph.get("analysis", {}))
    analysis["shared_entities"] = [
        {**s, "entity": translate_text(s.get("entity", ""))}
        for s in analysis.get("shared_entities", [])
    ]
    out["analysis"] = analysis
    out["_translated"] = True
    return out


def translate_report(report: str) -> str:
    return translate_text(report)


def translate_answer(text: str, client: Optional[Any] = None, deep: bool = False) -> str:
    return translate_text(text, client=client, deep=deep)
