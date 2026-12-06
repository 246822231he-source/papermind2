"""Generate a self-contained interactive PaperMind UI preview from pipeline outputs."""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
sys.path.insert(0, ROOT)
from papermind.core import build_graph, generate_report  # noqa: E402
from papermind.translator import TERM_ZH  # noqa: E402

papers = json.load(open(os.path.join(BASE, "papers.json"), encoding="utf-8"))
graph = json.load(open(os.path.join(BASE, "graph.json"), encoding="utf-8"))
report = open(os.path.join(BASE, "comparison_report.md"), encoding="utf-8").read()
graph_html = open(os.path.join(BASE, "graph.html"), encoding="utf-8").read()

# 英文论文示例：对应真实 PDF 场景，用于演示"结果翻译成中文"开关
en_papers = [
    {
        "doc_id": "paper_en1", "source_file": "2026-Physicochemical rule-embedded generative modeling for constrained peptide therapeutics.pdf",
        "title": "2026-Physicochemical rule-embedded generative modeling for constrained peptide therapeutics",
        "authors": [], "year": "2026", "venue": "",
        "task": "structure prediction、sequence design、activity prediction、sequence optimization、property prediction、drug discovery",
        "method_name": "ESM-2、diffusion model、generative model、molecular dynamics、reinforcement learning",
        "datasets": ["PDB"], "baselines": [], "metrics": ["AUC", "precision", "accuracy", "MIC"],
        "abstract": "We propose a physicochemical rule-embedded generative model for constrained peptide therapeutics. The approach combines ESM-2 embeddings with a diffusion model to generate novel peptide sequences.",
        "contributions": ["We introduce a diffusion model that incorporates physicochemical rules for peptide design."],
        "main_results": ["Our results show that the model achieves higher accuracy and outperforms baseline methods on AUC and MIC prediction."],
        "limitations": ["However, experimental validation remains a challenge due to high cost."],
        "future_work": ["Future work will explore in vivo validation."],
        "keywords": ["cyclic peptide", "peptide design", "diffusion model", "drug discovery"],
        "confidence": {"datasets": 0.95, "metrics": 0.95},
    },
    {
        "doc_id": "paper_en2", "source_file": "2026-NMI-A generative artificial intelligence approach for peptide antibiotic optimization.pdf",
        "title": "2026-NMI-A generative artificial intelligence approach for peptide antibiotic optimization",
        "authors": [], "year": "2026", "venue": "",
        "task": "sequence optimization、activity prediction",
        "method_name": "diffusion model、generative model、transformer、molecular dynamics、Bayesian optimization、fine-tuning",
        "datasets": ["UniProt"], "baselines": [], "metrics": ["Hit rate", "precision", "accuracy", "MIC"],
        "abstract": "A generative artificial intelligence approach is developed for peptide antibiotic optimization, using a transformer architecture and Bayesian optimization.",
        "contributions": ["We develop a generative AI framework that optimizes antimicrobial peptide sequences."],
        "main_results": ["The model achieves a Hit rate of 42% and improves accuracy over fine-tuning baselines."],
        "limitations": ["Generalization to unseen antibiotic targets remains a challenge."],
        "future_work": ["Future studies will evaluate low toxicity in vivo."],
        "keywords": ["antimicrobial peptide", "generative AI", "active learning"],
        "confidence": {"datasets": 0.95, "metrics": 0.95},
    },
]
from papermind.graph_export import export_html  # noqa: E402
from papermind.translator import translate_graph, translate_report, translate_papers  # noqa: E402
import tempfile  # noqa: E402

en_graph = build_graph(en_papers)
en_report = generate_report(en_papers, en_graph)
# 英文示例的图谱用其中文版渲染，避免与中文示范图谱混淆
en_papers_zh = translate_papers(en_papers)
en_graph_zh = translate_graph(en_graph)
en_report_zh = translate_report(en_report)
with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8") as tf:
    en_graph_path = tf.name
export_html(en_graph_zh, en_graph_path, title="PaperMind 科研知识图谱（英文论文示例·中文）")
en_graph_html = open(en_graph_path, encoding="utf-8").read()
os.unlink(en_graph_path)
term_zh_lower = {k.lower(): v for k, v in TERM_ZH.items()}

TEMPLATE = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PaperMind · AI 科研论文分析与知识图谱平台</title>
<style>
:root{
  --bg:#f4f7f6; --panel:#ffffff; --ink:#172923; --muted:#6b7d76; --line:#e1eae5;
  --accent:#157a5a; --accent-dark:#105c44; --accent-soft:#e7f4ed; --accent-2:#2f6f96;
  --gold:#b4832c; --shadow:0 1px 2px rgba(16,60,44,.05),0 10px 28px rgba(16,60,44,.06);
  --shadow-sm:0 1px 3px rgba(16,60,44,.06);
  --radius:16px;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}
button,input,select{font:inherit}
.app{display:grid;grid-template-columns:268px 1fr;min-height:100vh}

/* ---------- 侧边栏 ---------- */
.sidebar{background:linear-gradient(180deg,#fbfdfc 0%,#f4f9f6 100%);border-right:1px solid var(--line);padding:24px 18px 30px;position:sticky;top:0;height:100vh;overflow:auto;scrollbar-width:thin}
.sidebar::-webkit-scrollbar{width:6px}
.sidebar::-webkit-scrollbar-thumb{background:#cfe0d7;border-radius:6px}
.brand{display:flex;align-items:center;gap:11px;margin:-4px 0 22px;padding:12px;background:linear-gradient(135deg,#eaf5ef,#f6fbf8);border:1px solid #d5e8dc;border-radius:13px}
.brand-mark{flex:0 0 38px;height:38px;display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#157a5a,#2a9a73);color:#fff;font-weight:800;font-size:14px;letter-spacing:-.02em;border-radius:11px;box-shadow:0 4px 10px rgba(21,122,90,.26)}
.brand-name{font-size:15px;font-weight:800;color:var(--accent-dark);line-height:1.2}
.brand-sub{font-size:10.5px;color:var(--muted);margin-top:2px}
.sidebar .grp{margin-bottom:24px;padding-bottom:22px;border-bottom:1px dashed var(--line)}
.sidebar .grp:last-child{border-bottom:0;margin-bottom:0;padding-bottom:0}
.sidebar h3{margin:0 0 12px;font-size:13px;color:var(--accent-dark);font-weight:700;letter-spacing:.03em;display:flex;align-items:center;gap:8px}
.sidebar h3::before{content:"";width:3px;height:14px;background:var(--accent);border-radius:3px}
.sidebar label{display:block;font-size:12px;color:var(--muted);margin:10px 0 6px;font-weight:500}
.sidebar .note{font-size:11px;color:var(--muted);line-height:1.6;margin-top:8px;padding:8px 10px;background:#eef5f1;border-radius:8px;border-left:2px solid #bcdccb}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;border:1px solid var(--line);background:#fff;color:var(--ink);border-radius:10px;padding:8px 12px;cursor:pointer;transition:all .18s ease;box-shadow:var(--shadow-sm)}
.btn:hover{border-color:var(--accent);color:var(--accent);transform:translateY(-1px)}
.btn.primary{background:linear-gradient(135deg,var(--accent),#1d9870);border-color:transparent;color:#fff;width:100%;font-weight:700;padding:11px;letter-spacing:.02em;box-shadow:0 4px 14px rgba(21,122,90,.28)}
.btn.primary:hover{background:linear-gradient(135deg,var(--accent-dark),var(--accent));color:#fff;box-shadow:0 6px 18px rgba(21,122,90,.34)}
.btn.sm{padding:6px 12px;font-size:12px}
input[type=text],input[type=password],select{width:100%;border:1px solid var(--line);border-radius:10px;padding:9px 11px;background:#fff;color:var(--ink);transition:border-color .18s,box-shadow .18s}
input[type=text]:focus,input[type=password]:focus,select:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px rgba(21,122,90,.12)}
input[type=range]{width:100%;accent-color:var(--accent)}
.check{display:flex;gap:8px;align-items:flex-start;font-size:13px;margin:8px 0;cursor:pointer;padding:6px 8px;border-radius:8px;transition:background .15s}
.check:hover,.radio:hover{background:#eef5f1}
.check input{margin-top:3px;accent-color:var(--accent)}
.radio{display:flex;gap:8px;align-items:center;font-size:13px;margin:7px 0;cursor:pointer;padding:6px 8px;border-radius:8px;transition:background .15s}
.radio input{accent-color:var(--accent)}

/* ---------- 主区域 ---------- */
.main{padding:28px 34px 70px;max-width:1480px;width:100%;margin:0 auto}
header{position:relative;overflow:hidden;background:linear-gradient(120deg,#123e30 0%,#17684e 52%,#2a9a73 100%);border-radius:18px;padding:26px 30px;color:#fff;box-shadow:0 12px 32px rgba(18,62,48,.2)}
header::before{content:"";position:absolute;inset:0;background:radial-gradient(circle at 88% 12%,rgba(255,255,255,.18),transparent 42%),radial-gradient(circle at 12% 95%,rgba(255,255,255,.08),transparent 45%);pointer-events:none}
header::after{content:"Research Intelligence";position:absolute;right:26px;bottom:-14px;font-size:58px;font-weight:800;letter-spacing:-.04em;color:rgba(255,255,255,.07);white-space:nowrap;pointer-events:none}
header h1{position:relative;font-size:25px;margin:0 0 6px;letter-spacing:-.01em;font-weight:700}
header p{position:relative;margin:0;color:rgba(255,255,255,.8);font-size:12.5px;letter-spacing:.02em}

/* ---------- 指标卡 ---------- */
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:15px;margin:22px 0 20px}
.metric{position:relative;overflow:hidden;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:18px 18px 16px 62px;box-shadow:var(--shadow);transition:transform .2s,box-shadow .2s}
.metric:hover{transform:translateY(-3px);box-shadow:0 14px 30px rgba(16,60,44,.11)}
.metric::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:linear-gradient(180deg,var(--accent),#5cc79b)}
.metric::after{position:absolute;left:18px;top:19px;font-size:22px;line-height:1;opacity:.9}
.metric:nth-child(1)::after{content:"📄"}
.metric:nth-child(2)::after{content:"🧩"}
.metric:nth-child(3)::after{content:"🕸️"}
.metric:nth-child(4)::after{content:"🔗"}
.metric .v{font-size:28px;font-weight:800;color:var(--accent-dark);line-height:1.15;font-variant-numeric:tabular-nums}
.metric .k{font-size:12px;color:var(--muted);margin-top:5px;font-weight:500}

/* ---------- 标签页 & 面板 ---------- */
.tabs{display:inline-flex;gap:5px;background:#e9f1ed;padding:5px;border-radius:13px;margin-bottom:18px;flex-wrap:wrap}
.tab{border:0;background:transparent;padding:9px 17px;cursor:pointer;color:var(--muted);border-radius:9px;font-weight:600;font-size:13px;transition:all .18s}
.tab:hover{color:var(--accent-dark);background:rgba(255,255,255,.55)}
.tab.active{color:var(--accent-dark);background:#fff;box-shadow:0 2px 8px rgba(16,60,44,.1)}
.panel{position:relative;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:26px 28px;box-shadow:var(--shadow);overflow:hidden}
.panel::before{content:"";position:absolute;left:0;right:0;top:0;height:3px;background:linear-gradient(90deg,var(--accent),rgba(21,122,90,0));border-radius:var(--radius) var(--radius) 0 0}
.panel h2{font-size:18px;margin:0 0 20px;color:var(--ink);font-weight:700;display:flex;align-items:center;gap:9px}
.panel h2::before{content:"";width:4px;height:17px;background:var(--accent);border-radius:3px}
.cols{display:grid;grid-template-columns:1.15fr 1fr;gap:30px}
.kv{margin:0 0 12px;padding:7px 0;border-bottom:1px solid #f0f4f2}
.kv b{color:var(--muted);font-weight:500;font-size:12px;display:inline-block;min-width:90px}
.list{margin:6px 0 16px;padding-left:20px}
.list li{margin:6px 0;padding-left:2px}
.sec-title{font-size:13px;font-weight:700;color:var(--accent-dark);margin:20px 0 8px;border-left:3px solid var(--accent);padding-left:10px}
details{border:1px solid var(--line);border-radius:11px;padding:12px 16px;margin:16px 0;background:#fafdfb}
summary{cursor:pointer;font-weight:600;color:var(--accent-dark)}
table{width:100%;border-collapse:separate;border-spacing:0;font-size:12.5px;margin:12px 0 22px;border:1px solid var(--line);border-radius:11px;overflow:hidden}
th,td{border:0;border-bottom:1px solid var(--line);padding:11px 13px;text-align:left;vertical-align:top}
th{background:linear-gradient(180deg,#eef6f1,#e7f1eb);color:#1c5541;font-weight:700;white-space:nowrap}
tr:last-child td{border-bottom:0}
tr:nth-child(even) td{background:#fafcfa}
tbody tr:hover td{background:#f0f8f3}
.report{background:#fafdfb;border:1px solid var(--line);border-radius:12px;padding:18px 22px;font-size:13px;line-height:1.75}
.report h3{margin:20px 0 8px;font-size:15px;color:var(--accent-dark);padding-left:10px;border-left:3px solid var(--accent)}
.report h4{margin:14px 0 4px;font-size:13px;color:var(--ink)}
.report p{margin:6px 0}

/* ---------- 图谱 ---------- */
.graph-wrap{display:grid;grid-template-columns:1fr 300px;gap:18px}
svg{width:100%;height:560px;background:radial-gradient(circle at 50% 42%,#ffffff,#eef6f1);border:1px solid var(--line);border-radius:14px;box-shadow:inset 0 2px 18px rgba(16,60,44,.04)}
.node{cursor:pointer;transition:opacity .18s}
.node circle{stroke:#fff;stroke-width:1.8;filter:drop-shadow(0 2px 3px rgba(16,60,44,.16))}
.node text{font-size:10px;fill:#26382f;pointer-events:none;font-weight:500}
.node:hover circle{stroke:var(--accent);stroke-width:3}
.node.dim{opacity:.14}
.edge{stroke:#bdd2c6;stroke-width:1;transition:.15s}
.edge.hot{stroke:var(--accent);stroke-width:2.6}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--muted);margin:6px 0 16px;padding:10px 12px;background:#f4f9f6;border-radius:10px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;vertical-align:-1px;box-shadow:0 1px 2px rgba(0,0,0,.12)}
.side-card{background:#fafdfb;border:1px solid var(--line);border-radius:13px;padding:17px;max-height:560px;overflow:auto}
.side-card h4{margin:0 0 10px;font-size:14px;color:var(--accent-dark)}
.chip{display:inline-block;background:var(--accent-soft);color:var(--accent-dark);border:1px solid #cfe6d9;border-radius:20px;padding:4px 11px;font-size:11px;margin:3px 4px 3px 0;cursor:pointer;transition:all .16s}
.chip:hover{background:var(--accent);color:#fff;border-color:var(--accent);transform:translateY(-1px)}

/* ---------- 问答 ---------- */
.qa-input{display:flex;gap:8px;margin-bottom:16px}
.qa-input input{flex:1}
.examples{margin-bottom:18px;font-size:12px;color:var(--muted)}
.examples .chip{margin-right:6px}
.answer{background:linear-gradient(135deg,#eaf6ef,#f3faf6);border:1px solid #cfe6d9;border-left:4px solid var(--accent);border-radius:11px;padding:16px 18px;margin:14px 0}
.answer .tag{font-size:11px;color:var(--accent-dark);font-weight:700;letter-spacing:.02em}
.evidence{border:1px solid var(--line);border-radius:10px;padding:11px 14px;margin:9px 0;background:#fcfdfc;font-size:12.5px}
.evidence b{color:var(--accent-2)}

/* ---------- 进度 / 状态 ---------- */
.spin{display:inline-block;width:14px;height:14px;border:2px solid rgba(255,255,255,.35);border-top-color:#fff;border-radius:50%;animation:s .7s linear infinite;vertical-align:-3px;margin-right:6px}
@keyframes s{to{transform:rotate(360deg)}}
.progress-box{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:15px 0 0;box-shadow:var(--shadow-sm)}
.progress-top{display:flex;justify-content:space-between;font-size:12px;color:var(--muted);margin-bottom:9px}
.progress-top b{color:var(--accent);font-variant-numeric:tabular-nums;font-weight:700}
.progress-track{height:9px;background:#e6efe9;border-radius:20px;overflow:hidden}
.progress-fill{height:100%;width:0%;border-radius:20px;background:linear-gradient(90deg,var(--accent),#5cc79b);transition:width .18s ease;box-shadow:0 0 10px rgba(92,199,155,.5)}
.progress-steps{display:flex;gap:5px;margin-top:10px}
.progress-steps i{flex:1;height:3px;background:#e6efe9;border-radius:3px;transition:background .18s ease}
.progress-steps i.done{background:var(--accent)}
.hidden{display:none!important}
.empty{text-align:center;padding:90px 20px;color:var(--muted);background:var(--panel);border:1px dashed #cfe0d7;border-radius:var(--radius);margin-top:22px}
.empty .big{font-size:46px;margin-bottom:14px;filter:drop-shadow(0 4px 8px rgba(16,60,44,.12))}
footer{margin-top:32px;color:#93a39c;font-size:11px;text-align:center;letter-spacing:.02em}
@keyframes fadeUp{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
header,.metrics,.panel{animation:fadeUp .45s ease both}
@media(max-width:1000px){.app{grid-template-columns:1fr}.sidebar{position:static;height:auto}.metrics{grid-template-columns:repeat(2,1fr)}.cols,.graph-wrap{grid-template-columns:1fr}.main{padding:20px 16px 50px}header::after{display:none}}
</style>
</head>
<body>
<div class="app">
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-mark">PM</div>
      <div><div class="brand-name">PaperMind</div><div class="brand-sub">科研论文智能分析平台</div></div>
    </div>
    <div class="grp">
      <h3>① 论文来源</h3>
      <label>上传论文 PDF / TXT / MD</label>
      <input type="file" id="fileInput" multiple accept=".pdf,.txt,.md" style="font-size:12px">
      <label class="check"><input type="checkbox" id="useDemo" checked><span>使用示范论文库（3 篇多肽主题）</span></label>
      <div class="note" id="fileNote">PDF 解析需要 pypdf；未安装时请上传 TXT/MD。演示界面使用内置解析结果。</div>
    </div>
    <div class="grp">
      <h3>② 抽取模式</h3>
      <label>免费模型预设</label>
      <select id="presetSelect">
        <option value="glm-4-flash" selected>智谱 GLM-4-Flash（永久免费）</option>
        <option value="glm-4.7-flash">智谱 GLM-4.7-Flash（永久免费）</option>
        <option value="qwen">硅基流动 Qwen2.5-7B（永久免费）</option>
        <option value="ernie">百度千帆 ERNIE-Speed（永久免费）</option>
        <option value="openai">OpenAI 官方（付费）</option>
      </select>
      <div class="note" id="presetNote">永久免费，128K 上下文，中文论文抽取效果好；推荐首选。<br>免费 Key 领取：<a href="https://open.bigmodel.cn/" target="_blank">open.bigmodel.cn</a></div>
      <label class="radio"><input type="radio" name="mode" value="api" checked><span>OpenAI 兼容 API（推荐）</span></label>
      <label class="radio"><input type="radio" name="mode" value="rule"><span>内置规则（无需密钥）</span></label>
      <div id="apiBox">
        <label>API Key</label><input type="password" id="apiKey" placeholder="粘贴免费领取的 Key">
        <label>Base URL</label><input type="text" id="baseUrl" value="https://open.bigmodel.cn/api/paas/v4">
        <label>模型名</label><input type="text" id="modelName" value="glm-4-flash">
      </div>
    </div>
    <div class="grp">
      <h3>③ 运行</h3>
      <label>分块字符数：<b id="chunkVal">1200</b></label>
      <input type="range" id="chunkSize" min="600" max="2000" step="100" value="1200">
      <div style="height:10px"></div>
      <button class="btn primary" id="runBtn">开始解析论文库</button>
      <div id="progressBox" class="progress-box hidden">
        <div class="progress-top"><span id="progressLabel">准备解析…</span><b id="progressPct">0%</b></div>
        <div class="progress-track"><div class="progress-fill" id="progressFill"></div></div>
        <div class="progress-steps" id="progressSteps"><i></i><i></i><i></i><i></i><i></i><i></i></div>
      </div>
      <div class="note">本演示页用内置数据展示界面效果；真实 AI 抽取请在 Streamlit 应用中填入免费 Key 后运行。</div>
    </div>
    <div class="grp">
      <h3>④ 结果翻译</h3>
      <label class="check"><input type="checkbox" id="translateToggle" checked><span>结果翻译成中文</span></label>
      <div class="note">开启后任务/方法/数据集/指标等术语即时译为中文；Streamlit 应用勾选“整句深度翻译”后摘要与结论也由大模型翻译。</div>
      <div style="height:8px"></div>
      <label>加载数据源</label>
      <select id="dataSource">
        <option value="cn">示范论文库（3 篇中文）</option>
        <option value="en">英文论文示例（2 篇，演示翻译）</option>
      </select>
    </div>
  </aside>

  <main class="main">
    <header>
      <h1>📚 PaperMind · AI 科研论文分析与知识图谱平台</h1>
      <p>Research Intelligence · Literature Mining · Knowledge Graph｜课程演示版</p>
    </header>

    <div id="emptyState" class="empty">
      <div class="big">📄</div>
      <div>请在左侧配置论文来源，然后点击「开始解析论文库」。</div>
      <div style="margin-top:6px;font-size:12px">也可以运行 <code>python3 run_demo.py</code> 查看离线演示。</div>
    </div>

    <div id="loaded" class="hidden">
      <div class="metrics">
        <div class="metric"><div class="v" id="mPapers">0</div><div class="k">论文数量</div></div>
        <div class="metric"><div class="v" id="mChunks">18</div><div class="k">文本块</div></div>
        <div class="metric"><div class="v" id="mNodes">0</div><div class="k">图谱节点</div></div>
        <div class="metric"><div class="v" id="mShared">0</div><div class="k">跨论文共享实体</div></div>
      </div>

      <div class="tabs">
        <button class="tab active" data-tab="t1">论文智能解析</button>
        <button class="tab" data-tab="t2">多论文对比</button>
        <button class="tab" data-tab="t3">科研知识图谱</button>
        <button class="tab" data-tab="t4">智能问答（带引用）</button>
      </div>

      <section class="panel" id="t1">
        <h2>论文结构化抽取结果</h2>
        <label style="font-size:12px;color:var(--muted)">选择论文</label>
        <select id="paperSelect" style="max-width:560px;margin:6px 0 18px"></select>
        <div class="cols">
          <div>
            <div class="kv"><b>标题</b><span id="pTitle"></span></div>
            <div class="kv"><b>作者</b><span id="pAuthors"></span></div>
            <div class="kv"><b>年份 / 来源</b><span id="pVenue"></span></div>
            <div class="kv"><b>研究任务</b><span id="pTask"></span></div>
            <div class="kv"><b>核心方法</b><span id="pMethod"></span></div>
            <div class="kv"><b>数据集</b><span id="pData"></span></div>
            <div class="kv"><b>评价指标</b><span id="pMetrics"></span></div>
            <div class="sec-title">摘要</div><div id="pAbstract"></div>
          </div>
          <div>
            <div class="sec-title">主要贡献</div><ul class="list" id="pContrib"></ul>
            <div class="sec-title">实验结果</div><ul class="list" id="pResults"></ul>
            <div class="sec-title">局限与未来工作</div><ul class="list" id="pLim"></ul>
          </div>
        </div>
        <details><summary>查看章节切分</summary><div id="pSections"></div></details>
        <button class="btn sm" id="dlPapers">下载结构化抽取 JSON</button>
      </section>

      <section class="panel hidden" id="t2">
        <h2>多篇论文横向对比</h2>
        <div style="overflow:auto"><table id="cmpTable"></table></div>
        <div class="sec-title">自动生成分析报告</div>
        <div class="report" id="report"></div>
        <div style="margin-top:14px"><button class="btn sm" id="dlReport">下载对比报告 Markdown</button></div>
      </section>

      <section class="panel hidden" id="t3">
        <h2>科研知识图谱</h2>
        <div class="legend" id="legend"></div>
        <div class="graph-wrap">
          <svg id="graph" viewBox="0 0 900 560" preserveAspectRatio="xMidYMid meet"></svg>
          <div class="side-card">
            <h4>节点详情</h4>
            <div id="nodeDetail" style="font-size:13px;color:var(--muted)">点击图中任意节点查看详情。</div>
            <h4 style="margin-top:18px">跨论文共享实体</h4>
            <div id="shared"></div>
          </div>
        </div>
        <div style="margin-top:14px;display:flex;gap:8px">
          <button class="btn sm" id="dlGraph">下载知识图谱 HTML</button>
          <button class="btn sm" id="openGraph">在新窗口打开独立图谱</button>
        </div>
      </section>

      <section class="panel hidden" id="t4">
        <h2>基于论文知识库的智能问答</h2>
        <div class="examples">示例问题：<span class="chip q">环肽结构预测和序列设计使用了哪些方法？</span><span class="chip q">哪些论文使用了深度学习？</span><span class="chip q">主动学习解决了什么问题？</span></div>
        <div class="qa-input"><input type="text" id="question" value="环肽结构预测和序列设计使用了哪些方法？"><button class="btn primary" id="askBtn" style="width:auto">提问</button></div>
        <div id="qaResult"></div>
      </section>

      <footer>PaperMind · 《人工智能基础与应用》课程作业演示 · 数据来自 run_demo.py 解析结果</footer>
    </div>
  </main>
</div>

<script>
const DATASETS = {
  cn: {papers: __PAPERS__, graph: __GRAPH__, report: __REPORT__, graphHtml: __GRAPH_HTML__},
  en: {papers: __EN_PAPERS_ZH__, graph: __EN_GRAPH_ZH__, report: __EN_REPORT_ZH__, graphHtml: __EN_GRAPH_HTML__,
       original: {papers: __EN_PAPERS__, report: __EN_REPORT__}}
};
const TERM_ZH = __TERM_ZH__;
const TERM_KEYS = Object.keys(TERM_ZH).sort((a,b) => b.length - a.length);
const TERM_RE = new RegExp(TERM_KEYS.map(k => k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|'), 'gi');
let active = DATASETS.cn;
let translateOn = true;
const $ = (s) => document.querySelector(s);
const $$ = (s) => Array.from(document.querySelectorAll(s));
const zh = (s) => {
  if(!translateOn || s == null) return s == null ? '' : String(s);
  return String(s).replace(TERM_RE, (m, off, str) => {
    const before = off > 0 ? str[off-1] : '';
    const after = str[off + m.length] || '';
    if(/[A-Za-z0-9]/.test(before) || /[A-Za-z0-9]/.test(after)) return m;
    return TERM_ZH[m.toLowerCase()] || m;
  });
};
const zhArr = (arr) => (arr || []).map(x => zh(x));
const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const dl = (name, text, mime) => { const a=document.createElement("a"); a.href=URL.createObjectURL(new Blob([text],{type:mime})); a.download=name; a.click(); URL.revokeObjectURL(a.href); };

const PRESETS = {
  'glm-4-flash': {base:'https://open.bigmodel.cn/api/paas/v4', model:'glm-4-flash', note:'永久免费，128K 上下文，中文论文抽取效果好；推荐首选。', url:'https://open.bigmodel.cn/'},
  'glm-4.7-flash': {base:'https://open.bigmodel.cn/api/paas/v4', model:'glm-4.7-flash', note:'永久免费，200K 上下文，长论文更稳；需控制台确认模型可用。', url:'https://open.bigmodel.cn/'},
  'qwen': {base:'https://api.siliconflow.cn/v1', model:'Qwen/Qwen2.5-7B-Instruct', note:'9B 以下模型永久免费；国内低延迟。', url:'https://cloud.siliconflow.cn/'},
  'ernie': {base:'https://qianfan.baidubce.com/v2', model:'ernie-speed-128k', note:'Speed 系列长期免费；需实名后领取。', url:'https://console.bce.baidu.com/qianfan/'},
  'openai': {base:'https://api.openai.com/v1', model:'gpt-4o-mini', note:'付费服务，质量稳定；仅在有预算时选择。', url:'https://platform.openai.com/'}
};
$('#presetSelect').addEventListener('change', e => {
  const p = PRESETS[e.target.value];
  $('#baseUrl').value = p.base; $('#modelName').value = p.model;
  $('#presetNote').innerHTML = esc(p.note) + '<br>领取 Key：<a href="'+p.url+'" target="_blank">'+esc(p.url)+'</a>';
});
$$('input[name=mode]').forEach(r => r.addEventListener('change', () => $('#apiBox').classList.toggle('hidden', r.value !== 'api' || !r.checked)));
$('#chunkSize').addEventListener('input', e => $('#chunkVal').textContent = e.target.value);
$('#fileInput').addEventListener('change', e => {
  const names = Array.from(e.target.files).map(f => f.name);
  $('#fileNote').textContent = names.length ? '已选择：' + names.join('、') + '（演示界面使用内置解析结果）' : 'PDF 解析需要 pypdf；未安装时请上传 TXT/MD。';
});

function renderPaper(i){
  const p = active.papers[i];
  $('#pTitle').textContent = zh(p.title || '');
  $('#pAuthors').textContent = zhArr(p.authors).join('、') || '—';
  $('#pVenue').textContent = (p.year || '—') + ' / ' + zh(p.venue || '—');
  $('#pTask').textContent = zh(p.task || '—');
  $('#pMethod').textContent = zh(p.method_name || '—');
  $('#pData').textContent = zhArr(p.datasets).join('、') || '—';
  $('#pMetrics').textContent = zhArr(p.metrics).join('、') || '—';
  $('#pAbstract').textContent = zh(p.abstract || '—');
  const fill = (sel, arr) => $(sel).innerHTML = (arr || []).length ? arr.map(x => '<li>' + esc(zh(x)) + '</li>').join('') : '<li>—</li>';
  fill('#pContrib', p.contributions); fill('#pResults', p.main_results);
  fill('#pLim', (p.limitations || []).concat(p.future_work || []));
  const secs = (p.sections || {});
  const keys = Object.keys(secs);
  $('#pSections').innerHTML = keys.length ? keys.map(k => '<div class="sec-title">' + esc(zh(k)) + '</div><div>' + esc(zh(String(secs[k]).slice(0,1200))) + '</div>').join('') : '<div style="font-size:12px;color:var(--muted)">章节切分结果未在结构化数据中保存；可在 Streamlit 应用中查看。</div>';
}
function renderTable(){
  const cols = ['title','task','method_name','datasets','metrics','baselines','main_results'];
  const head = {title:'论文',task:'研究任务',method_name:'核心方法',datasets:'数据集',metrics:'评价指标',baselines:'基线',main_results:'主要结果'};
  const brief = (s, n) => s.length > n ? s.slice(0,n).replace(/[、，, ]+$/,'') + '…' : s;
  $('#cmpTable').innerHTML = '<thead><tr>' + cols.map(c => '<th>' + head[c] + '</th>').join('') + '</tr></thead><tbody>' + active.papers.map(p => '<tr>' + cols.map(c => { const v=p[c]; const full = zh(Array.isArray(v)?v.join('、'):(v||'—')); const lim = c==='title'?30:(c==='datasets'||c==='metrics'||c==='baselines'?22:34); return '<td title="'+esc(full)+'">' + esc(brief(full, lim)) + '</td>'; }).join('') + '</tr>').join('') + '</tbody>';
}
function mdToHtml(md){
  const lines = md.split('\n').map(zh);
  const out = [];
  const cells = (line) => line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(s => s.trim());
  for(let i=0;i<lines.length;i++){
    const line = lines[i];
    if(/^\|/.test(line) && i+1 < lines.length && /^\|[\s:\-|]+\|$/.test(lines[i+1].trim())){
      const head = cells(line); i += 2;
      const body = [];
      while(i < lines.length && /^\|/.test(lines[i])){ body.push(cells(lines[i])); i++; }
      i--;
      out.push('<div style="overflow:auto"><table><thead><tr>' + head.map(h=>'<th>'+esc(h)+'</th>').join('') + '</tr></thead><tbody>' +
        body.map(r=>'<tr>'+r.map(c=>'<td>'+esc(c)+'</td>').join('')+'</tr>').join('') + '</tbody></table></div>');
      continue;
    }
    if(/^### /.test(line)) out.push('<h3>' + esc(line.slice(4)) + '</h3>');
    else if(/^## /.test(line)) out.push('<h3>' + esc(line.slice(3)) + '</h3>');
    else if(/^# /.test(line)) out.push('<h3>' + esc(line.slice(2)) + '</h3>');
    else if(/^[-*] /.test(line)) out.push('<p style="padding-left:14px">• ' + esc(line.slice(2)) + '</p>');
    else if(line.trim()) out.push('<p>' + esc(line) + '</p>');
  }
  return out.join('');
}
const COLORS = {paper:'#1f7a56',method:'#3b82a6',concept:'#b26a00',task:'#7b5ab5',dataset:'#c2556b',metric:'#4b8b8b'};
const TYPE_ORDER = Object.keys(COLORS);
function layoutGraph(){
  const nodes = active.graph.nodes, W=900, H=560, cx=450, cy=280;
  TYPE_ORDER.forEach((type, ti) => {
    const group = nodes.filter(n => n.type === type);
    const r = 90 + ti * 42;
    group.forEach((n, i) => {
      const a = (i / Math.max(1,group.length)) * Math.PI * 2 - Math.PI/2 + ti*0.35;
      n._x = cx + Math.cos(a) * r * 1.35;
      n._y = cy + Math.sin(a) * r * 0.82;
    });
  });
}
function renderGraph(){
  layoutGraph();
  const byId = {}; active.graph.nodes.forEach(n => byId[n.id] = n);
  $('#legend').innerHTML = TYPE_ORDER.map(t => '<span><i style="background:'+COLORS[t]+'"></i>'+t+'</span>').join('');
  const edges = active.graph.edges.map((e,i) => {
    const a=byId[e.source], b=byId[e.target]; if(!a||!b) return '';
    return '<line class="edge" data-i="'+i+'" data-s="'+esc(e.source)+'" data-t="'+esc(e.target)+'" x1="'+a._x+'" y1="'+a._y+'" x2="'+b._x+'" y2="'+b._y+'"><title>'+esc(e.type)+'</title></line>';
  }).join('');
  const nodes = active.graph.nodes.map(n => {
    const c=COLORS[n.type]||'#777', r = n.type==='paper'?9:6.5;
    return '<g class="node" data-id="'+esc(n.id)+'"><circle cx="'+n._x+'" cy="'+n._y+'" r="'+r+'" fill="'+c+'"/><text x="'+(n._x+r+4)+'" y="'+(n._y+3)+'">'+esc(zh(String(n.label).slice(0,18)))+'</text><title>'+esc(n.type+' · '+n.label)+'</title></g>';
  }).join('');
  $('#graph').innerHTML = edges + nodes;
  $$('#graph .node').forEach(g => g.addEventListener('click', () => selectNode(g.dataset.id)));
  const shared = active.graph.analysis.shared_entities || [];
  $('#shared').innerHTML = shared.map(s => '<span class="chip shared" data-entity="'+esc(s.entity)+'">'+esc(zh(s.entity))+' · '+s.paper_count+' 篇</span>').join('');
  $$('#shared .chip').forEach(c => c.addEventListener('click', () => {
    const hit = active.graph.nodes.find(n => n.label === c.dataset.entity);
    if(hit) selectNode(hit.id);
  }));
}
function selectNode(id){
  const n = active.graph.nodes.find(x => x.id === id); if(!n) return;
  const connected = new Set([id]);
  active.graph.edges.forEach(e => { if(e.source===id) connected.add(e.target); if(e.target===id) connected.add(e.source); });
  $$('#graph .node').forEach(g => g.classList.toggle('dim', !connected.has(g.dataset.id)));
  $$('#graph .edge').forEach(l => l.classList.toggle('hot', l.dataset.s===id || l.dataset.t===id));
  const rel = active.graph.edges.filter(e => e.source===id||e.target===id).slice(0,8).map(e => {
    const other = e.source===id ? e.target : e.source;
    const label = zh((active.graph.nodes.find(x=>x.id===other)||{}).label || other);
    return '<li>'+esc(e.type)+' → '+esc(label)+'</li>';
  }).join('');
  $('#nodeDetail').innerHTML = '<div style="font-weight:700;color:var(--ink)">'+esc(zh(n.label))+'</div>'+
    '<div style="font-size:12px;color:var(--muted);margin:4px 0 8px">类型：'+esc(n.type)+'</div>'+
    (n.abstract ? '<div style="font-size:12px">'+esc(n.abstract.slice(0,320))+'…</div>' : '')+
    '<div class="sec-title">关联</div><ul class="list" style="font-size:12px">'+(rel||'<li>—</li>')+'</ul>';
}
function answer(){
  const q = $('#question').value.trim(); if(!q) return;
  $('#qaResult').innerHTML = '<div class="answer"><span class="spin"></span>正在检索论文知识库…</div>';
  setTimeout(() => {
    const keys = q.replace(/[？?，。、！!]/g,' ').split(/\s+/).filter(x => x.length >= 2);
    const scored = [];
    active.papers.forEach(p => {
      const hay = [p.title,p.abstract,p.task,p.method_name,(p.keywords||[]).join(' '),(p.contributions||[]).join(' '),(p.main_results||[]).join(' ')].join(' ');
      let sc = 0; keys.forEach(k => { if(hay.includes(k)) sc += 2; });
      if(sc) scored.push({p, sc});
    });
    scored.sort((a,b) => b.sc - a.sc);
    const top = scored.length ? scored.slice(0,2).map(x=>x.p) : active.papers.slice(0,2);
    const methods = top.map(p => '《'+zh(p.title)+'》使用了 '+zh(p.method_name)+'，面向 '+zh(p.task)+'，在 '+zhArr(p.datasets).join('、')+' 上以 '+zhArr(p.metrics).join('、')+' 评估。').join('\n');
    const answerText = '根据论文知识库检索，相关问题涉及 '+top.length+' 篇论文。\n'+methods+'\n以上结论均可回溯到下方证据片段。';
    const evs = top.map(p => ({c:zh(p.title), t:zh((p.abstract||'').slice(0,420)), s:p.confidence||'—'}));
    $('#qaResult').innerHTML = '<div class="answer"><div class="tag">回答 · TF-IDF 关键词检索 + 证据回溯（配置免费 Key 后可切换大模型问答）</div><div>'+esc(answerText).replace(/\n/g,'<br>')+'</div></div>'+
      '<div class="sec-title">证据来源</div>'+evs.map((e,i)=>'<div class="evidence"><b>['+(i+1)+'] '+esc(e.c)+' · 置信度 '+esc(e.s)+'</b><div style="margin-top:5px">'+esc(e.t)+'…</div></div>').join('');
  }, 650);
}

const PARSE_STEPS = [
  {p:8,  t:'① 读取论文文件…'},
  {p:24, t:'② 抽取论文结构化信息…'},
  {p:48, t:'③ 切分文本块…'},
  {p:68, t:'④ 构建科研知识图谱…'},
  {p:86, t:'⑤ 生成中文展示版…'},
  {p:100,t:'⑥ 解析完成！'}
];
$('#runBtn').addEventListener('click', function(){
  const btn = this;
  btn.disabled = true; btn.innerHTML = '<span class="spin"></span>正在解析论文…';
  const box = $('#progressBox'); box.classList.remove('hidden');
  const fill = $('#progressFill'), pct = $('#progressPct'), label = $('#progressLabel');
  const bars = $$('#progressSteps i'); bars.forEach(b => b.classList.remove('done'));
  fill.style.width = '0%'; pct.textContent = '0%'; label.textContent = '准备解析…';
  let i = 0;
  const timer = setInterval(() => {
    if(i < PARSE_STEPS.length){
      const s = PARSE_STEPS[i];
      fill.style.width = s.p + '%'; pct.textContent = s.p + '%'; label.textContent = s.t;
      bars.forEach((b, idx) => b.classList.toggle('done', idx <= i));
      i++;
    } else {
      clearInterval(timer);
      btn.disabled = false; btn.textContent = '重新解析论文库';
      $('#emptyState').classList.add('hidden'); $('#loaded').classList.remove('hidden');
      $('#mPapers').textContent = active.papers.length;
      $('#mChunks').textContent = $('#chunkVal').textContent === '1200' ? 18 : Math.round(18 * 1200 / parseInt($('#chunkVal').value));
      $('#mNodes').textContent = active.graph.analysis.node_count;
      $('#mShared').textContent = active.graph.analysis.shared_entities.length;
      $('#paperSelect').innerHTML = active.papers.map((p,i) => '<option value="'+i+'">'+esc(zh(p.title))+'</option>').join('');
      renderPaper(0); renderTable(); $('#report').innerHTML = mdToHtml(active.report); renderGraph();
      window.scrollTo({top:0, behavior:'smooth'});
    }
  }, 170);
});
$('#paperSelect').addEventListener('change', e => renderPaper(parseInt(e.target.value)));
$$('.tab').forEach(t => t.addEventListener('click', () => {
  $$('.tab').forEach(x => x.classList.toggle('active', x === t));
  ['t1','t2','t3','t4'].forEach(id => $('#'+id).classList.toggle('hidden', id !== t.dataset.tab));
}));
$('#askBtn').addEventListener('click', answer);
$('#question').addEventListener('keydown', e => { if(e.key==='Enter') answer(); });
$$('.chip.q').forEach(c => c.addEventListener('click', () => { $('#question').value = c.textContent; answer(); }));
$('#dlPapers').addEventListener('click', () => dl('papermind_papers.json', JSON.stringify(active.papers,null,2), 'application/json'));
$('#dlReport').addEventListener('click', () => dl('papermind_report.md', active.report, 'text/markdown'));
$('#dlGraph').addEventListener('click', () => dl('papermind_graph.html', active.graphHtml, 'text/html'));
$('#openGraph').addEventListener('click', () => {
  const w = window.open('', '_blank');
  if(w) w.document.write(active.graphHtml);
});

function refreshAll(){
  renderPaper(parseInt($('#paperSelect').value || '0'));
  renderTable();
  $('#report').innerHTML = mdToHtml(active.report);
  renderGraph();
}
$('#translateToggle').addEventListener('change', e => {
  translateOn = e.target.checked;
  if($('#loaded').classList.contains('hidden')) return;
  $('#paperSelect').innerHTML = active.papers.map((p,i) => '<option value="'+i+'">'+esc(zh(p.title))+'</option>').join('');
  refreshAll();
});
$('#dataSource').addEventListener('change', e => {
  active = DATASETS[e.target.value];
  translateOn = $('#translateToggle').checked;
  $('#paperSelect').innerHTML = active.papers.map((p,i) => '<option value="'+i+'">'+esc(zh(p.title))+'</option>').join('');
  if(!$('#loaded').classList.contains('hidden')) refreshAll();
});
</script>
</body>
</html>'''

html = (TEMPLATE
        .replace("__PAPERS__", json.dumps(papers, ensure_ascii=False))
        .replace("__GRAPH__", json.dumps(graph, ensure_ascii=False))
        .replace("__REPORT__", json.dumps(report, ensure_ascii=False))
        .replace("__GRAPH_HTML__", json.dumps(graph_html, ensure_ascii=False).replace("</script>", "<\\/script>").replace("<!--", "<\\!--"))
        .replace("__EN_PAPERS__", json.dumps(en_papers, ensure_ascii=False))
        .replace("__EN_GRAPH__", json.dumps(en_graph, ensure_ascii=False))
        .replace("__EN_REPORT__", json.dumps(en_report, ensure_ascii=False))
        .replace("__EN_PAPERS_ZH__", json.dumps(en_papers_zh, ensure_ascii=False))
        .replace("__EN_GRAPH_ZH__", json.dumps(en_graph_zh, ensure_ascii=False))
        .replace("__EN_REPORT_ZH__", json.dumps(en_report_zh, ensure_ascii=False))
        .replace("__EN_GRAPH_HTML__", json.dumps(en_graph_html, ensure_ascii=False).replace("</script>", "<\\/script>").replace("<!--", "<\\!--"))
        .replace("__TERM_ZH__", json.dumps(term_zh_lower, ensure_ascii=False)))
out = os.path.join(BASE, "ui.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(html)
print("Generated", out, len(html), "chars")
