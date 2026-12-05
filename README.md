# PaperMind · AI 科研论文分析与知识图谱平台

面向科研人员的课程大作业作品：把非结构化论文文本转换为结构化知识、多论文对比表和可交互科研知识图谱，并支持带来源引用的智能问答。

主题示范方向：**多肽智能设计**，包含环肽结构预测、抗菌肽序列设计、多肽活性预测三篇模拟论文文本。

---

## 一、作品定位

PaperMind 不是简单的 PDF 总结工具，而是一个小型科研辅助系统：

1. 上传论文 PDF / TXT / MD。
2. AI 自动抽取研究背景、方法、数据集、实验结果、局限与未来工作。
3. 提取关键技术术语、任务、数据集与评价指标。
4. 多篇论文横向对比。
5. 构建“论文—方法—任务—数据集—指标—概念”知识图谱。
6. 基于论文知识库智能问答，并标注信息来源。
7. 自动生成论文对比分析报告。
8. **结果一键翻译成中文**：英文论文的任务、方法、数据集、指标、术语即时译为中文；配置免费 Key 后可让大模型翻译摘要、贡献、结果与局限等整句。

## 二、借鉴的 GitHub 开源项目

本项目**不直接 Fork** 任何仓库，而是阅读其设计后自行组织模块与代码。

| 参考项目 | 借鉴内容 | 在本项目中的体现 |
|---|---|---|
| [AcademicRAG](https://github.com/AlessandroCaforio/AcademicRAG) | PDF→分块→元数据标注；概念图谱 JSON；PaperComparator；多 LLM 后端；无 LLM 的启发式 catalog | `core.chunk_text` 保留 section/citation；`build_graph` 输出 typed nodes/edges；`compare_papers`；规则模式可离线运行 |
| [PaperQA2](https://github.com/MrNeo01/paper-qa) | 解析→检索→证据摘要→重排→带引用回答；evidence_k 与 max_sources 思路 | `retrieve` + `answer_question`，回答附证据编号与论文/章节引用 |
| [LLM-Powered Academic Literature Analyzer & Knowledge Graph](https://github.com/kkkaa43/llm-literature-knowledge-graph/) | Schema-first 抽取字段；mock provider；NetworkX/PyVis 图谱；Streamlit 工作台；版本化产物 | `extract_paper` 输出结构字段；无密钥时进入 mock/规则模式；`outputs/papers.json` 与 `graph.json` 带版本字段 |
| [PaperTrail](https://github.com/)（思路参考） | 多篇论文关联与跨论文检索 | `shared_entities` 分析共享方法/数据集/概念 |
| [GraphScholar](https://github.com/)（思路参考） | 概念节点与图数据库建模 | 节点类型设计与关系类型命名 |

> 说明：PaperTrail、GraphScholar 等仅作为设计思路参考；当前课程版本未引入 Neo4j 与 React 前后端拆分，以控制部署复杂度。

## 三、技术架构

```text
论文上传 / 示范论文库
        │
        ▼
文档解析（pypdf 可选，TXT/MD 直接读取）
        │
        ▼
章节切分 + 分块（借鉴 AcademicRAG：带 section/citation）
        │
        ▼
Schema-first 结构化抽取（LLM 可选，规则模式兜底）
        │
        ├──► 多论文对比表 + 自动分析报告
        ├──► 实体关系抽取 → NetworkX/自研布局 → 交互式 SVG 图谱
        └──► TF-IDF 检索 → 证据选择 → 带引用问答（借鉴 PaperQA2）
```

技术栈：

- Python 3.10+
- Streamlit：交互界面
- pypdf：PDF 解析（可选依赖）
- 标准库 TF-IDF：轻量检索，无需向量数据库
- NetworkX：图谱统计（可选）
- 自研 SVG 导出：无需 CDN 即可打开交互式图谱
- OpenAI 兼容 API：可选增强，不配置密钥也能完整演示

## 四、文件结构

```text
papermind/
├── app.py                      # Streamlit 主界面
├── run_demo.py                 # 纯标准库离线演示入口
├── requirements.txt
├── .env.example
├── papermind/
│   ├── __init__.py
│   ├── core.py                 # 解析、分块、抽取、检索、问答、图谱、报告
│   ├── llm.py                  # 可选 OpenAI 兼容客户端
│   └── graph_export.py         # 自包含交互式 SVG 图谱导出
├── demo_data/                  # 三篇多肽主题模拟论文
├── docs/
│   └── AI交互记录.md
└── outputs/                    # 运行后生成
    ├── papers.json
    ├── graph.json
    ├── comparison_report.md
    └── graph.html
```

## 五、本地运行

### 方式 A：零依赖离线演示（推荐先跑）

```bash
python3 run_demo.py
```

运行后查看终端输出，并用浏览器打开 `outputs/graph.html`。

该模式不需要 Streamlit、OpenAI、NetworkX 或向量数据库。

### 方式 B：Streamlit 完整界面

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

浏览器访问 `http://localhost:8501`。

### 方式 C：启用真实 LLM（默认使用永久免费模型）

本项目已把**免费模型设为默认**：智谱 **GLM-4-Flash 永久免费**、128K 上下文、OpenAI 兼容接口，中文论文抽取效果好。不需要购买付费额度。

操作步骤：

1. 打开 <https://open.bigmodel.cn/> 注册账号，在控制台复制免费 API Key。
2. 复制 `.env.example` 为 `.env`，只填一行 Key：
   ```bash
   OPENAI_API_KEY=你的免费密钥
   ```
   其余 `OPENAI_BASE_URL` / `OPENAI_MODEL` 已预填为智谱免费端点，留用默认值即可。
3. 重新启动应用；或在 Streamlit 侧边栏直接粘贴 Key，选择预设后点击解析。

**其他免费预设**（侧边栏下拉框或 `.env` 的 `LLM_PRESET` 切换）：

| 预设 | 端点 | 模型 | 免费政策 |
|---|---|---|---|
| 智谱 GLM-4-Flash（默认） | `https://open.bigmodel.cn/api/paas/v4` | `glm-4-flash` | 永久免费，128K |
| 智谱 GLM-4.7-Flash | 同上 | `glm-4.7-flash` | 永久免费，200K |
| 硅基流动 Qwen2.5-7B | `https://api.siliconflow.cn/v1` | `Qwen/Qwen2.5-7B-Instruct` | 9B 以下永久免费 |
| 百度千帆 ERNIE-Speed | `https://qianfan.baidubce.com/v2` | `ernie-speed-128k` | Speed 系列长期免费 |
| OpenAI 官方 | `https://api.openai.com/v1` | `gpt-4o-mini` | 付费，仅预算充足时选 |

**领域覆盖说明**：内置规则模式的词表只覆盖多肽/环肽方向，换领域会大量显示"未识别"；配置上面的免费 Key 后，大模型能理解任意研究领域并按 Schema 抽取，不再受词表限制。

未填写任何 Key 时，程序自动回退到内置规则模式，作品仍可完整演示。

## 五·补充 · 结果翻译成中文

侧边栏「③ 运行与显示」中有两个开关：

- **结果翻译成中文**（默认开启）：把英文论文的任务、方法、数据集、指标、概念术语即时译为中文，例如 `diffusion model → 扩散模型`、`Hit rate → 命中率（Hit rate）`、`MIC → 最小抑菌浓度（MIC）`。不联网也能生效。
- **整句深度翻译（需 API Key）**（默认开启）：有 Key 时自动用大模型翻译**整句任务描述、方法名、标题、摘要、贡献、结果、报告以及图谱节点标签**——这是解决"中英混杂"的关键，因为任务/方法字段在真实英文论文里常是一整句话，词典逐词替换无法翻译。无 Key 时自动回退词典，界面会明确提示当前翻译模式。

图谱页不再显示原始 JSON 代码，改为"节点总数 / 关系总数 / 共享实体数"指标卡；对比表对过长文本做截断并保留完整内容展开区，避免中英长句撑破表格。

翻译只作用于展示层：图谱节点的 id 保持不变，边仍正确连接；下载的 JSON 可选择中文版，原始英文数据始终保留在 `papers.json`。问答答案与证据片段也会随开关同步中文化。

静态演示页 `outputs/ui.html` 也可用左侧「④ 结果翻译」开关切换，并可在「加载数据源」里选「英文论文示例（2 篇）」直接对比翻译前后效果。

## 六、部署到 Streamlit Community Cloud

本项目是 Python 代码类作品，GitHub Pages 无法运行 Python，因此采用 Streamlit Cloud 部署，并附运行说明。

1. 将本项目上传到 GitHub 公开仓库，例如 `papermind`。
2. 访问 [share.streamlit.io](https://share.streamlit.io)。
3. 使用 GitHub 登录并授权仓库。
4. 新建 App：
   - Repository：`你的用户名/papermind`
   - Branch：`main`
   - Main file path：`app.py`
   - Python version：3.11
5. 点击 Deploy，等待构建完成。
6. 如需免费 AI 抽取，在 App Settings → Secrets 中只配一行 Key：
   ```toml
   OPENAI_API_KEY = "你的智谱免费密钥"
   ```
   应用已默认使用智谱 GLM-4-Flash 免费端点；如需其他预设再加 `LLM_PRESET = "qwen"` 等。
   不要把密钥写进代码或提交到仓库。
7. 将生成的 `https://xxx.streamlit.app` 链接填入实验报告“成果链接”。

## 七、现场演示脚本

1. 打开应用，勾选“使用示范论文库”，点击“开始解析论文库”。
2. 在“论文智能解析”标签查看任意论文的抽取字段。
3. 在“多论文对比”标签查看三篇论文的对比表和分析报告。
4. 在“科研知识图谱”标签查看节点统计、共享实体和交互图谱。
5. 在“智能问答”标签输入：
   - “环肽结构预测和序列设计使用了哪些方法？”
   - “哪些数据集被用于评价活性预测？”
6. 展示回答下方的证据来源，说明系统不是凭空生成，而是带引用检索。

## 八、课程提交清单

| 作业要求 | 对应交付 |
|---|---|
| 实验报告 | 另附 PaperMind 实验报告 Word 文档 |
| 作品源代码 | 本仓库全部文件 |
| 代码类作品运行说明 | 本 README |
| 在线访问链接 | Streamlit Cloud 链接 |
| AI 交互记录 | `docs/AI交互记录.md` |
| 补充材料（可选） | 图谱截图、问答截图、演示视频 |

## 九、注意事项

- `demo_data/` 中的论文是课程模拟文本，不代表真实科研成果。
- 规则模式输出依赖关键词词典（仅覆盖多肽方向），换领域请配置免费 Key 启用大模型抽取；两种模式都不等于专业文献综述。
- 真实论文 PDF 的解析质量受排版、扫描件、公式和表格影响。
- 启用 LLM 后仍需人工核对抽取结果；AI 输出不应直接作为科研结论。
