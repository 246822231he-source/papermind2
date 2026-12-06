"""PaperMind Streamlit application.

启动：
    streamlit run app.py

借鉴：
- AcademicRAG：侧边栏配置、论文处理流水线、论文对比工具。
- PaperQA2：检索证据→摘要→带引用回答。
- llm-literature-knowledge-graph：schema-first 抽取、mock/真实 LLM 切换、图谱导出。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from typing import Any, Dict, List

import streamlit as st

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from papermind.core import (  # noqa: E402
    answer_question,
    build_graph,
    chunk_text,
    compare_papers,
    extract_all,
    generate_report,
    load_documents,
    split_sections,
)
from papermind.graph_export import export_html  # noqa: E402
from papermind.translator import (  # noqa: E402
    translate_answer,
    translate_graph,
    translate_papers,
    translate_report,
    translate_text,
)
from papermind.llm import (  # noqa: E402
    DEFAULT_PRESET,
    FREE_MODEL_PRESETS,
    OpenAICompatibleClient,
    get_llm_client,
    get_preset,
)

st.set_page_config(page_title="PaperMind", page_icon="📚", layout="wide")

st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem; padding-bottom: 4rem;}
    .stTabs [data-baseweb="tab"] {font-weight: 700; font-size: 14px; padding: 10px 4px;}
    .stTabs [data-baseweb="tab"]:hover {color:#157a5a;}
    .stTabs [aria-selected="true"] {color:#157a5a !important; border-bottom-color:#157a5a !important;}
    .app-header {background:linear-gradient(120deg,#123e30 0%,#17684e 52%,#2a9a73 100%);
                 border-radius:16px;padding:18px 24px;color:#fff;margin-bottom:4px;
                 box-shadow:0 10px 28px rgba(18,62,48,.18);}
    .app-header h1 {font-size:26px;margin:0 0 4px;color:#fff;}
    .app-header p {margin:0;color:rgba(255,255,255,.82);font-size:12.5px;}
    div[data-testid="stMetric"] {background:#fff;border:1px solid #e1eae5;border-radius:14px;
        padding:14px 16px;box-shadow:0 4px 14px rgba(16,60,44,.06);}
    div[data-testid="stMetric"] label {color:#6b7d76;font-size:12px;}
    div[data-testid="stMetricValue"] {color:#105c44;font-size:26px;font-weight:800;}
    div[data-testid="stSidebar"] {background:linear-gradient(180deg,#fbfdfc,#f4f9f6);}
    .stButton > button {border-radius:10px;}
    .stButton > button[kind="primary"] {background:linear-gradient(135deg,#157a5a,#1d9870);
        border-color:transparent;box-shadow:0 4px 14px rgba(21,122,90,.26);font-weight:700;}
    .stDownloadButton > button {border-radius:10px;}
    .streamlit-expanderHeader {font-weight:600;color:#105c44;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="app-header">
      <h1>📚 PaperMind · AI 科研论文分析与知识图谱平台</h1>
      <p>Research Intelligence · Literature Mining · Knowledge Graph｜课程演示版</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def _demo_paths() -> List[str]:
    import glob
    return sorted(glob.glob(os.path.join(ROOT, "demo_data", "*.txt")))


def _save_uploads(files) -> List[str]:
    if not files:
        return []
    folder = os.path.join(ROOT, "temp_uploads")
    os.makedirs(folder, exist_ok=True)
    paths = []
    for f in files:
        path = os.path.join(folder, f.name)
        with open(path, "wb") as out:
            out.write(f.getbuffer())
        paths.append(path)
    return paths


def _init_state() -> None:
    for key in ["docs", "papers", "chunks", "graph", "processed", "papers_zh", "graph_zh", "report_zh", "translation_note"]:
        if key not in st.session_state:
            st.session_state[key] = None if key != "processed" else False


_init_state()

with st.sidebar:
    st.header("① 论文来源")
    uploaded = st.file_uploader(
        "上传论文 PDF / TXT / MD",
        type=["pdf", "txt", "md"],
        accept_multiple_files=True,
    )
    use_demo = st.checkbox("使用示范论文库（3 篇多肽主题）", value=True)
    st.caption("PDF 解析需要 pypdf；未安装时请上传 TXT/MD。")

    st.header("② 抽取模式")
    preset_name = st.selectbox(
        "免费模型预设",
        list(FREE_MODEL_PRESETS.keys()),
        index=list(FREE_MODEL_PRESETS.keys()).index(DEFAULT_PRESET),
        help="默认使用永久免费的智谱 GLM-4-Flash",
    )
    preset = get_preset(preset_name)
    st.caption(preset["note"])
    st.markdown(f"领取免费 Key：[{preset['signup']}]({preset['signup']})")
    mode = st.radio("选择 LLM 模式", ["OpenAI 兼容 API（推荐）", "内置规则（无需密钥）"], index=0)
    # 优先读输入框；留空时回退到环境变量 / Streamlit Secrets，使云端 Secrets 配置生效
    env_key = os.getenv("OPENAI_API_KEY", "")
    api_key = st.text_input(
        "API Key",
        type="password",
        value=env_key,
        help="留空会自动回退到内置规则。云端部署请在 Secrets 配置 OPENAI_API_KEY，会自动读取。",
    )
    base_url = st.text_input("Base URL", value=os.getenv("OPENAI_BASE_URL") or preset["base_url"])
    model = st.text_input("模型名", value=os.getenv("OPENAI_MODEL") or preset["model"])
    if mode.startswith("OpenAI"):
        if api_key:
            st.success(f"已启用免费 AI 抽取：{model}")
        else:
            st.info("当前无 API Key，将使用内置规则模式（已支持中英文论文）。")

    st.header("③ 运行与显示")
    chunk_size = st.slider("分块字符数", 600, 2000, 1200, step=100)
    zh_mode = st.checkbox("结果翻译成中文", value=True, help="术语即时翻译；配置 Key 后自动启用大模型整句翻译")
    translate_deep = st.checkbox(
        "整句深度翻译（需 API Key）",
        value=True,
        help="默认开启。有 Key 时自动翻译摘要/任务/方法/图谱标签/报告；无 Key 时自动回退词典，不影响演示",
    )
    run_btn = st.button("开始解析论文库", type="primary", use_container_width=True)


def _get_client():
    if mode.startswith("OpenAI"):
        if not api_key:
            st.warning(
                "未填写 API Key，已自动回退到内置规则模式。"
                f"如需免费 AI 抽取，请到 {preset['signup']} 免费领取 Key 并填入左侧。"
            )
            return None
        try:
            return OpenAICompatibleClient(api_key=api_key, base_url=base_url, model=model)
        except Exception as exc:
            st.warning(f"LLM 初始化失败：{exc}；已回退到内置规则模式。")
            return None
    return get_llm_client()


if run_btn:
    paths = _save_uploads(uploaded)
    if use_demo:
        paths = _demo_paths() + paths
    if not paths:
        st.error("请上传论文，或勾选使用示范论文库。")
    else:
        progress = st.progress(0.0, text="准备解析…")
        try:
            def _advance(value: float, label: str) -> None:
                progress.progress(value, text=label)

            _advance(0.05, f"① 读取 {len(paths)} 篇论文…")
            docs = load_documents(paths)
            _advance(0.25, "② 抽取论文结构化信息…")
            client = _get_client()
            papers = extract_all(docs, llm_client=client)
            _advance(0.55, "③ 切分文本块…")
            chunks = []
            for doc in docs:
                chunks.extend(chunk_text(doc, chunk_size=chunk_size, overlap=min(200, chunk_size // 4)))
            _advance(0.75, "④ 构建科研知识图谱…")
            graph = build_graph(papers)
            # 生成展示用中文版：术语词典即时翻译；深度翻译需 LLM 且用户勾选。
            _advance(0.88, "⑤ 生成中文展示版…")
            use_deep = bool(translate_deep and client is not None)
            papers_zh = translate_papers(papers, client=client, deep=use_deep) if zh_mode else []
            graph_zh = translate_graph(graph, client=client, deep=use_deep) if zh_mode else {}
            report_zh = translate_report(generate_report(papers, graph), client=client, deep=use_deep) if zh_mode else ""
            _advance(1.0, "⑥ 解析完成！")
            st.session_state.docs = docs
            st.session_state.papers = papers
            st.session_state.chunks = chunks
            st.session_state.graph = graph
            st.session_state.papers_zh = papers_zh
            st.session_state.graph_zh = graph_zh
            st.session_state.report_zh = report_zh
            st.session_state.translation_note = (
                f"大模型整句翻译（{model}，含图谱标签、任务方法与报告）" if use_deep
                else ("内置术语词典翻译（未检测到有效 Key，整句可能无法完全翻译）" if zh_mode else "未开启翻译")
            )
            st.session_state.processed = True
            extractor_modes = {p.get("extractor") for p in papers}
            llm_errors = [p.get("llm_error") for p in papers if p.get("llm_error")]
            if llm_errors:
                st.warning(
                    "大模型调用失败，已自动回退到规则模式。原因："
                    + llm_errors[0]
                    + "。请检查 API Key 是否有效、模型名是否正确、预算/额度是否充足。"
                )
            elif extractor_modes == {"llm"}:
                st.success("本次使用大模型抽取（LLM 模式）。")
            else:
                st.info("本次使用内置规则抽取（支持中英文论文）。配置 API Key 可启用大模型。")
            st.success(f"完成：{len(papers)} 篇论文，{len(chunks)} 个文本块，{graph['analysis']['node_count']} 个图谱节点。")
        except Exception as exc:
            st.error(f"解析失败：{exc}")


if not st.session_state.processed:
    st.info("请在左侧配置论文来源，然后点击“开始解析论文库”。也可以直接运行 `python3 run_demo.py` 查看离线演示。")
    st.stop()

papers: List[Dict[str, Any]] = st.session_state.papers
chunks = st.session_state.chunks
graph = st.session_state.graph
docs = st.session_state.docs
# 展示层：勾选翻译时用中文版数据；原始 papers/graph 仍用于下载与检索。
show_papers = st.session_state.papers_zh if zh_mode and st.session_state.papers_zh else papers
show_graph = st.session_state.graph_zh if zh_mode and st.session_state.graph_zh else graph
if zh_mode and st.session_state.translation_note:
    st.caption(f"🌐 结果翻译：{st.session_state.translation_note}")

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("论文数量", len(papers))
with c2:
    st.metric("文本块", len(chunks))
with c3:
    st.metric("图谱节点", graph["analysis"]["node_count"])
with c4:
    st.metric("跨论文共享实体", len(graph["analysis"]["shared_entities"]))

tab1, tab2, tab3, tab4 = st.tabs(["论文智能解析", "多论文对比", "科研知识图谱", "智能问答（带引用）"])

with tab1:
    st.subheader("论文结构化抽取结果")
    options = [p["title"] for p in show_papers]
    selected = st.selectbox("选择论文", options)
    paper = next(p for p in show_papers if p["title"] == selected)

    col_a, col_b = st.columns([1.2, 1])
    with col_a:
        st.markdown(f"**标题：** {paper.get('title', '')}")
        st.markdown(f"**作者：** {'、'.join(paper.get('authors', []))}")
        st.markdown(f"**年份 / 来源：** {paper.get('year', '')} / {paper.get('venue', '')}")
        st.markdown(f"**研究任务：** {paper.get('task', '')}")
        st.markdown(f"**核心方法：** {paper.get('method_name', '')}")
        st.markdown(f"**数据集：** {'、'.join(paper.get('datasets', []))}")
        st.markdown(f"**评价指标：** {'、'.join(paper.get('metrics', []))}")
        st.markdown("**摘要**")
        st.write(paper.get("abstract", ""))
        if zh_mode and "原文标题" in paper:
            st.caption(f"原文标题：{paper['原文标题']}")
    with col_b:
        st.markdown("**主要贡献**")
        st.write("\n".join(f"- {x}" for x in paper.get("contributions", [])))
        st.markdown("**实验结果**")
        st.write("\n".join(f"- {x}" for x in paper.get("main_results", [])))
        st.markdown("**局限与未来工作**")
        st.write("\n".join(f"- {x}" for x in paper.get("limitations", []) + paper.get("future_work", [])))

    doc = next((d for d in docs if d["doc_id"] == paper["doc_id"]), None)
    if doc:
        with st.expander("查看章节切分"):
            for name, body in split_sections(doc["text"]).items():
                st.markdown(f"**{translate_text(name) if zh_mode else name}**")
                st.write(translate_text(body[:1200]) if zh_mode else body[:1200])

    st.download_button(
        "下载结构化抽取 JSON" + ("（中文版）" if zh_mode else ""),
        data=json.dumps(show_papers if zh_mode else papers, ensure_ascii=False, indent=2),
        file_name="papermind_papers_zh.json" if zh_mode else "papermind_papers.json",
        mime="application/json",
    )

with tab2:
    st.subheader("多篇论文横向对比")

    def _brief(value: Any, limit: int = 42) -> str:
        text = "、".join(value) if isinstance(value, list) else str(value or "")
        text = text.replace("\n", " ").strip()
        return text if len(text) <= limit else text[:limit].rstrip("、，, ") + "…"

    full_rows = compare_papers(show_papers)
    brief_rows = [
        {
            "论文": _brief(r["论文"], 34),
            "年份": r["年份"],
            "研究任务": _brief(r["研究任务"]),
            "核心方法": _brief(r["核心方法"]),
            "数据集": _brief(r["数据集"], 28),
            "评价指标": _brief(r["评价指标"], 28),
        }
        for r in full_rows
    ]
    st.dataframe(brief_rows, use_container_width=True, hide_index=True)
    with st.expander("查看完整对比内容（未截断）"):
        for r in full_rows:
            st.markdown(f"**{r['论文']}**（{r['年份']}）")
            st.markdown(f"- 研究任务：{r['研究任务']}")
            st.markdown(f"- 核心方法：{r['核心方法']}")
            st.markdown(f"- 数据集：{r['数据集']}｜评价指标：{r['评价指标']}")
    report = st.session_state.report_zh if zh_mode and st.session_state.report_zh else generate_report(papers, graph)
    st.markdown("### 自动生成分析报告")
    st.markdown(report)
    st.download_button(
        "下载对比报告 Markdown" + ("（中文版）" if zh_mode else ""),
        data=report,
        file_name="papermind_report_zh.md" if zh_mode else "papermind_report.md",
        mime="text/markdown",
    )

with tab3:
    st.subheader("科研知识图谱")
    a1, a2, a3, a4 = st.columns(4)
    with a1:
        st.metric("节点总数", show_graph["analysis"]["node_count"])
    with a2:
        st.metric("关系总数", show_graph["analysis"]["edge_count"])
    with a3:
        st.metric("共享实体数", len(show_graph["analysis"]["shared_entities"]))
    with a4:
        st.metric("论文节点", show_graph["analysis"].get("type_counts", {}).get("paper", 0))
    if show_graph["analysis"]["shared_entities"]:
        st.markdown("**跨论文共享实体**")
        for item in show_graph["analysis"]["shared_entities"]:
            names = "、".join(translate_text(p) if zh_mode else p for p in item["papers"])
            st.markdown(f"- **{item['entity']}**：{item['paper_count']} 篇论文使用（{names}）")

    out_dir = os.path.join(ROOT, "outputs")
    os.makedirs(out_dir, exist_ok=True)
    html_path = os.path.join(out_dir, "graph.html")
    export_html(show_graph, html_path)
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    st.components.v1.html(html_content, height=720, scrolling=True)
    st.download_button("下载知识图谱 HTML", data=html_content, file_name="papermind_graph.html", mime="text/html")

with tab4:
    st.subheader("基于论文知识库的智能问答")
    question = st.text_input("输入问题", value="环肽结构预测和序列设计使用了哪些方法？")
    if st.button("提问", type="primary"):
        client = _get_client()
        result = answer_question(question, papers, chunks, llm_client=client)
        deep_answer = bool(translate_deep and client is not None)
        st.markdown(f"**回答（{result['mode']} 模式）**")
        st.write(translate_answer(result["answer"], client=client, deep=deep_answer) if zh_mode else result["answer"])
        st.markdown("**证据来源**")
        for i, ev in enumerate(result["evidence"][:6], start=1):
            with st.expander(f"[{i}] {translate_text(ev['citation']) if zh_mode else ev['citation']}｜相似度 {ev['score']}"):
                st.write(translate_text(ev["text"][:1000]) if zh_mode else ev["text"][:1000])
