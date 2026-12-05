"""PaperMind 纯标准库演示入口。

运行：
    python3 run_demo.py

不依赖 Streamlit / OpenAI / NetworkX；演示数据位于 demo_data/。
"""

from __future__ import annotations

import glob
import json
import os
import sys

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
)
from papermind.graph_export import export_html  # noqa: E402
from papermind.llm import get_llm_client  # noqa: E402


def main() -> None:
    demo_files = sorted(glob.glob(os.path.join(ROOT, "demo_data", "*.txt")))
    if not demo_files:
        raise SystemExit("demo_data 中没有找到示范论文文本。")

    print("=" * 64)
    print("PaperMind · AI 科研论文分析与知识图谱平台")
    print("=" * 64)
    print(f"载入示范论文：{len(demo_files)} 篇")

    docs = load_documents(demo_files)
    llm_client = get_llm_client()
    print(f"抽取模式：{'LLM API' if llm_client else '内置规则（无需 API Key）'}")

    papers = extract_all(docs, llm_client=llm_client)
    chunks = []
    for doc in docs:
        chunks.extend(chunk_text(doc))
    graph = build_graph(papers)

    out_dir = os.path.join(ROOT, "outputs")
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, "papers.json"), "w", encoding="utf-8") as f:
        json.dump(papers, f, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "graph.json"), "w", encoding="utf-8") as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)

    report = generate_report(papers, graph)
    with open(os.path.join(out_dir, "comparison_report.md"), "w", encoding="utf-8") as f:
        f.write(report)

    graph_html = os.path.join(out_dir, "graph.html")
    export_html(graph, graph_html)

    print("\n[1] 结构化抽取结果")
    for p in papers:
        print(f" - {p['title']}")
        print(f"   任务：{p.get('task')}｜方法：{p.get('method_name')}")
        print(f"   数据集：{'、'.join(p.get('datasets', []))}｜指标：{'、'.join(p.get('metrics', []))}")

    print("\n[2] 多论文对比")
    for row in compare_papers(papers):
        print(f" - {row['论文'][:30]}…｜{row['研究任务']}｜{row['评价指标']}")

    print("\n[3] 知识图谱统计")
    a = graph["analysis"]
    print(f" - 节点数：{a['node_count']}｜边数：{a['edge_count']}")
    print(f" - 类型分布：{a['type_counts']}")
    for item in a["shared_entities"][:5]:
        print(f"   共享实体：{item['entity']}（{item['paper_count']} 篇）")

    question = "环肽结构预测和序列设计使用了哪些方法？"
    result = answer_question(question, papers, chunks, llm_client=llm_client)
    print("\n[4] 智能问答（带引用）")
    print(f" 问题：{question}")
    print(f" 回答：{result['answer']}")
    print(f" 证据数：{len(result['evidence'])}｜模式：{result['mode']}")

    print("\n[5] 输出文件")
    for name in ["papers.json", "graph.json", "comparison_report.md", "graph.html"]:
        path = os.path.join(out_dir, name)
        print(f" - {path}（{os.path.getsize(path)} bytes）")
    print("\n演示完成。用浏览器打开 outputs/graph.html 查看交互式知识图谱。")


if __name__ == "__main__":
    main()
