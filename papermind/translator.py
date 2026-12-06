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
    "antibiotics": "抗生素",
    "low toxicity": "低毒性",
    "low-toxicity": "低毒性",
    "toxicity": "毒性",
    "cytotoxicity": "细胞毒性",
    "generative": "生成式",
    "generative modeling": "生成式建模",
    # 论文标题 / 任务句中的高频学术词（来自真实英文论文截图）
    "de novo": "从头",
    "de novo design": "从头设计",
    "high-affinity": "高亲和力",
    "high affinity": "高亲和力",
    "affinity": "亲和力",
    "protein-binding": "蛋白结合",
    "protein binding": "蛋白结合",
    "macrocycle": "大环化合物",
    "macrocycles": "大环化合物",
    "macrocyclic": "大环",
    "binders": "结合物",
    "binder": "结合物",
    "protein targets": "蛋白靶点",
    "targets of interest": "目标靶点",
    "sequence redesign": "序列重设计",
    "hallucination": "幻觉生成",
    "cyclization": "环化",
    "cyclization outcomes": "环化结果",
    "cyclopeptides": "环肽",
    "therapeutic cyclopeptides": "治疗性环肽",
    "protein complexes": "蛋白复合物",
    "crystal structures": "晶体结构",
    "X-ray crystal": "X 射线晶体",
    "backbones": "骨架",
    "scaffolds": "骨架",
    "residues": "残基",
    "machine learning": "机器学习",
    "platform": "平台",
    "fully automated": "全自动化",
    "standardized dataset": "标准化数据集",
    "dataset of": "数据集",
    "synthesis": "合成",
    "optimization": "优化",
    "potency": "效力",
    "antimicrobial potency": "抗菌效力",
    "pathogens": "病原菌",
    "clinical pathogens": "临床病原菌",
    "extant organisms": "现存生物体",
    "novelty": "新颖性",
    "sequence novelty": "序列新颖性",
    "consistency": "一致性",
    "prediction consistency": "预测一致性",
    "rule-embedded": "规则嵌入",
    "constrained": "受限",
    "therapeutics": "治疗",
    "peptide therapeutics": "多肽疗法",
    "peptide scaffolds": "多肽骨架",
    "existing peptide scaffolds": "现有多肽骨架",
    "design constraints": "设计约束",
    "practical design constraints": "实际设计约束",
    "emerging": "新兴",
    "challenge": "挑战",
    "remains a challenge": "仍具挑战",
    "binding": "结合",
    "protein design": "蛋白质设计",
    "generative optimization": "生成式优化",
    "peptide sequences": "多肽序列",
    "through diffusion": "通过扩散",
    # 整句本地化高频实词：词典模式把英文整句压成中文术语串
    "predicting": "预测",
    "predicted": "预测",
    "prediction": "预测",
    "predictions": "预测",
    "optimizing": "优化",
    "optimized": "优化",
    "optimize": "优化",
    "therapeutic": "治疗性",
    "physicochemical": "物理化学",
    "automated synthesis": "自动化合成",
    "automated": "自动化",
    "approach": "方法",
    "approaches": "方法",
    "machine learning (ML)": "机器学习（ML）",
    "prediction accuracy": "预测准确率",
    "artificial intelligence": "人工智能",
    "generative artificial intelligence": "生成式人工智能",
    "recent advances": "近期进展",
    "advances": "进展",
    "residue": "残基",
    "structures": "结构",
    "constrained peptide": "受限多肽",
    # 具体模型 / 数据集名（保留英文并补中文）
    "RFpeptides": "RFpeptides 环肽设计模型",
    "AlphaFold2": "AlphaFold2 结构预测模型",
    "AfycDesign": "AfycDesign 环肽设计模型",
    "CycloBot": "CycloBot 环肽合成平台",
    "CycloPepper": "CycloPepper 环肽预测平台",
    "ARCADIAMP": "ARCADIAMP 抗菌肽设计模型",
    "ApexGO": "ApexGO 优化算法",
    "Rosetta": "Rosetta 分子设计软件",
    "DBAASP": "DBAASP 抗菌肽数据库",
    "X-ray": "X 射线",
    "LC50": "半数致死浓度（LC50）",
    "F1 score": "F1 分数",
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
# 整句字段：任务/方法在真实英文论文里常是一整句（如 "Designing macrocyclic binders
# against protein targets of interest"），必须交给 LLM 翻译，词典无能为力。
SENTENCE_FIELDS = ["title", "task", "method_name", "research_problem", "abstract"]


def _has_english(text: Any) -> bool:
    return isinstance(text, str) and bool(re.search(r"[A-Za-z]{3}", text))


# 整句 / 长短语级词典：报告中"任务=...；方法=..."这类英文句子，
# 逐词替换会留下 "Predicting cyclization outcomes and optimizing ..." 的英文骨架，
# 这里对整句做精确匹配，直接给出顺畅中文，彻底消除中英混杂。
PHRASE_ZH: Dict[str, str] = {
    "cyclopepper: a machine learning platform for predicting cyclization outcomes and optimizing synthesis of therapeutic cyclopeptides":
        "CycloPepper：预测环化结果并优化治疗性环肽合成的机器学习平台",
    "physicochemical rule-embedded generative modeling for constrained peptide therapeutics":
        "面向受限多肽疗法的物理化学规则嵌入生成式建模",
    "a generative artificial intelligence approach for peptide antibiotic optimization":
        "基于生成式人工智能的多肽抗生素优化方法",
    "predicting cyclization outcomes and optimizing the synthesis of therapeutic cyclopeptides using machine learning":
        "利用机器学习预测环化结果并优化治疗性环肽的合成",
    "machine learning (ML) approach using CycloBot platform for automated synthesis and CycloPepper platform for prediction":
        "结合 CycloBot（环肽自动化合成平台）与 CycloPepper（环肽预测平台）的机器学习方法",
    "standardized dataset of 306 cyclic peptides (2-14 residues)":
        "包含 306 条环肽（2-14 个残基）的标准化数据集",
    "generative modeling for constrained peptide therapeutics":
        "面向受限多肽疗法的生成式建模",
    "physicochemical rule-embedded generative modeling":
        "物理化学规则嵌入的生成式建模",
    "prediction accuracy、prediction consistency": "预测准确率、预测一致性",
    "prediction accuracy, prediction consistency": "预测准确率、预测一致性",
    "designing macrocyclic binders against protein targets of interest":
        "针对目标蛋白设计大环结合物",
    "de novo design of high-affinity protein-binding macrocycles using deep learning":
        "基于深度学习从头设计高亲和力蛋白结合大环化合物",
}
_PHRASE_ITEMS = sorted(PHRASE_ZH.items(), key=lambda kv: -len(kv[0]))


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
    # 先做整句级替换：用占位符保护已译出的中文，避免术语词典二次替换造成重复
    # （例如 CycloBot 已被译为"环肽合成平台"，二次替换会变成"环肽合成平台平台"）。
    protected: Dict[str, str] = {}

    def _protect(_m, zh_phrase=""):
        key = f"\x00P{len(protected)}\x00"
        protected[key] = zh_phrase
        return key

    for phrase, zh_phrase in _PHRASE_ITEMS:
        if phrase.lower() in text.lower():
            text = re.sub(re.escape(phrase), lambda m, v=zh_phrase: _protect(m, v), text, flags=re.IGNORECASE)
    text = _TERM_PATTERN.sub(lambda m: _TERM_LOOKUP[m.group(0).lower()], text)
    for key, value in protected.items():
        text = text.replace(key, value)
    return text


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
        # 把所有需要整句翻译的字段一次性交给 LLM，减少调用次数
        llm_keys = list(dict.fromkeys(DEEP_FIELDS + SENTENCE_FIELDS))
        payload = {k: paper.get(k) for k in llm_keys if paper.get(k)}
        if payload:
            try:
                translated = client.translate(payload)
                if isinstance(translated, dict):
                    for key in llm_keys:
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


def translate_graph(graph: Dict[str, Any], client: Optional[Any] = None, deep: bool = False) -> Dict[str, Any]:
    """翻译图谱节点标签；节点 id 保持不变，保证边仍能正确连接。

    deep=True 且有 client 时，把所有节点标签与共享实体一次性交给 LLM 翻译
    （节点常是论文标题/长短语，词典只能逐词替换，可读性差）。
    """
    out: Dict[str, Any] = {"nodes": [], "edges": list(graph.get("edges", [])), "analysis": {}}

    # 收集需要翻译的唯一标签，编号后一次性交给 LLM
    labels = [n.get("label", "") for n in graph.get("nodes", [])]
    entities = [s.get("entity", "") for s in graph.get("analysis", {}).get("shared_entities", [])]
    unique = list(dict.fromkeys([x for x in labels + entities if x]))
    llm_map: Dict[str, str] = {}
    if deep and client is not None and unique:
        try:
            payload = {f"k{i}": v for i, v in enumerate(unique)}
            translated = client.translate(payload)
            if isinstance(translated, dict):
                for i, original in enumerate(unique):
                    value = translated.get(f"k{i}")
                    if isinstance(value, str) and value.strip():
                        llm_map[original] = value
        except Exception:
            llm_map = {}

    def conv(value: str) -> str:
        if value in llm_map:
            return llm_map[value]
        if deep and client is not None and _has_english(value):
            # 批量没覆盖到时逐条兜底，但只翻长句，避免大量请求
            return translate_text(value, client=client, deep=True)
        return translate_text(value)

    for node in graph.get("nodes", []):
        item = dict(node)
        item["label"] = conv(node.get("label", ""))
        if "abstract" in item:
            item["abstract"] = translate_text(item["abstract"])
        out["nodes"].append(item)

    analysis = dict(graph.get("analysis", {}))
    analysis["shared_entities"] = [
        {**s, "entity": conv(s.get("entity", ""))}
        for s in analysis.get("shared_entities", [])
    ]
    out["analysis"] = analysis
    out["_translated"] = True
    return out


def translate_report(report: str, client: Optional[Any] = None, deep: bool = False) -> str:
    """翻译对比报告；深度模式用 LLM 保留 Markdown 结构整段翻译。"""
    if deep and client is not None and report.strip():
        try:
            value = translate_text(report, client=client, deep=True)
            if isinstance(value, str) and value.strip():
                return value
        except Exception:
            pass
    # 词典模式：逐行翻译，避免把 Markdown 标记整体交给 LLM 时丢失结构
    return "\n".join(translate_text(line) for line in report.split("\n"))


def translate_answer(text: str, client: Optional[Any] = None, deep: bool = False) -> str:
    return translate_text(text, client=client, deep=deep)
