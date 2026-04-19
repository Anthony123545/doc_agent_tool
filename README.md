# 文档 Agent — 纯辩论式质量文档分析系统

根据用户项目描述，参照质量管理体系文档，通过多Agent纯辩论式评审，自动确定所需文档清单并溯源到质量文档原文。

## 工作原理

```
用户输入项目描述
       ↓
  Step 1: 读取质量文档 + 模板 + 历史文档名称
       ↓
  Step 2: 三位专家各自独立提出文档清单
       ├─ 质量工程师 → 从质量标准覆盖度角度提案
       ├─ 项目经理   → 从项目管理和优先级角度提案
       └─ 合规审查员 → 从合规完整性角度提案
       ↓
  Step 3: 主持人合并三份提案 → 初始文档清单
       ↓
  Step 4: CitationAgent — 逐条查找原文引用（LLM + 程序化兜底）
       ↓
  Step 5: 辩论循环（直到全员共识）
       │
       │  每轮：
       │  ├─ 三位专家各自评审当前清单
       │  ├─ 检查：所有意见都是"同意"？
       │  │   ├─ 是 → 共识达成，结束
       │  │   └─ 否 → 主持人汇总分歧，决定修改
       │  │          → RevisionAgent 执行修改
       │  │          → 为新增文档补充引用
       │  │          → 下一轮
       │  └─ 安全上限 10 轮（防止无法收敛）
       ↓
  Step 6: 输出最终文档清单 + 评审辩论记录
```

## Agent 角色

| Agent | 职责 | LLM 调用 |
|-------|------|---------|
| **质量工程师** | 独立提案 + 评审引用准确性、标准覆盖度 | 1 次提案 + 1 次/轮 |
| **项目经理** | 独立提案 + 评审优先级合理性、项目适用性 | 1 次提案 + 1 次/轮 |
| **合规审查员** | 独立提案 + 评审文档完整性、合规风险 | 1 次提案 + 1 次/轮 |
| **主持人** | 合并三份提案 + 汇总评审分歧、决定修改 | 1 次合并 + 1 次/轮 |
| **CitationAgent** | 为每份文档查找质量文档中的原文引用 | ~13 次 |
| **RevisionAgent** | 根据主持人裁定执行文档清单修改 | 0-1 次/轮 |

典型运行：约 25-70 次 LLM 调用，取决于辩论轮数（通常 1-5 轮达成共识）。

## 环境要求

- Python >= 3.10
- [uv](https://docs.astral.sh/uv/) — Python 包管理器
- [officecli](https://github.com/iOfficeAI/OfficeCLI) — Office 文档读取（v1.0.52+）
- Ollama 服务 — LLM 推理（默认 `http://10.168.59.67:11434`）

## 安装

```bash
# 安装 officecli
curl -fsSL https://raw.githubusercontent.com/iOfficeAI/OfficeCLI/main/install.sh | bash

# 安装项目
cd doc_agent_tool
uv pip install -e .
```

## 使用方法

### 交互模式

```bash
uv run doc-agent
```

启动后输入项目描述，回车即可获取文档清单。输入 `q` 退出。

### 命令行参数模式

```bash
uv run doc-agent "基于FPGA的安全图形显示装置，用于核电站安全级仪控系统"
```

### 管道模式

```bash
echo "需要开发一套舰载雷达信号处理系统" | uv run doc-agent
```

## 配置

通过环境变量或直接编辑 `src/doc_agent/config.py`：

| 配置项 | 环境变量 | 默认值 | 说明 |
|--------|---------|--------|------|
| Ollama 地址 | `OLLAMA_URL` | `http://10.168.59.67:11434` | LLM 服务地址 |
| 模型 | `DOC_AGENT_MODEL` | `qwen2.5:32b` | Ollama 模型名称 |
| 温度 | — | `0.2` | LLM 温度 |
| 安全上限 | — | `10` 轮 | 辩论最大轮数（正常由全员共识终止） |
| 文档截断 | — | `3000` 字 | 每份文档送入 LLM 的最大字符数 |

可选模型（同一 Ollama 服务上可用）：

| 模型 | 参数量 | 中文能力 | 推荐场景 |
|------|--------|---------|---------|
| `qwen2.5:32b` | 32B | 强 | **默认**，中文分析质量最佳 |
| `deepseek-r1:32b` | 32B | 强 | 复杂推理 |
| `qwen2.5:14b` | 14B | 较强 | 速度与质量平衡 |

## 运行记录

每次运行自动保存完整记录到 `runs/` 目录，文件名格式 `run_YYYYMMDD_HHMMSS.json`。

记录内容包括：
- 项目描述、起止时间
- 最终文档清单（名称、理由、引用、优先级）
- 完整辩论过程（每轮评审意见、主持人汇总、修改操作）
- LLM 调用日志及 Token 用量统计

## 技术架构

### 纯辩论式决策

没有预设的提案 Agent。三位领域专家（质量工程师、项目经理、合规审查员）各自独立分析质量文档并提出文档清单，由主持人合并去重后进入辩论循环。辩论直到所有专家对每份文档都表示"同意"才终止（全员共识），而非由主持人单方面裁定通过。

### JSON Schema 约束解码

所有 LLM 输出通过 Ollama 的 `format` 参数传入 JSON Schema，利用约束解码保证输出严格符合预定义结构。无需后处理修复或字段名归一化。

### 引用查找机制

CitationAgent 采用 LLM + 程序化兜底的混合方案：

1. **LLM 精确查找**：为每份文档预过滤相关段落（关键词匹配），限制在 2000 字内发送给 LLM，让其找到最相关的原文引用
2. **程序化兜底**：若 LLM 未返回有效引用，通过关键词索引 + 打分排序从质量文档原文中匹配
   - 明确的编制要求（"应编制"、"需编制"）+20 分
   - 正式文件优先于模板，编写提示降权
   - 自然句边界截断

## 项目结构

```
doc_agent_tool/
├── pyproject.toml                     # 项目配置（hatchling + ruff）
├── README.md
├── src/
│   └── doc_agent/
│       ├── __init__.py
│       ├── config.py                  # 全局配置
│       ├── models.py                  # 数据模型
│       ├── pipeline.py                # 纯辩论式 Pipeline 编排
│       ├── cli.py                     # CLI 入口（交互/参数/管道）
│       ├── export.py                  # 运行记录导出（JSON）
│       ├── llm/
│       │   ├── client.py              # Ollama API 客户端（支持 JSON Schema）
│       │   └── parser.py              # JSON 解析工具
│       ├── document/
│       │   ├── reader.py              # officecli 文档读取
│       │   └── index.py               # 语句索引 + 关键词匹配
│       ├── agents/
│       │   ├── base.py                # BaseAgent 基类
│       │   ├── citation.py            # 引用 Agent
│       │   ├── reviewer.py            # 参数化评审 Agent（提案 + 评审）
│       │   ├── moderator.py           # 主持人（合并提案 + 汇总意见）
│       │   └── revision.py            # 修正 Agent
│       └── prompts/
│           ├── schemas.py             # 全部 JSON Schema 定义
│           ├── citation.py            # 引用 Prompt
│           ├── reviewer.py            # 评审 Prompt（三角色提案 + 评审）
│           ├── moderator.py           # 主持人 Prompt（合并 + 汇总）
│           └── revision.py            # 修正 Prompt
├── runs/                              # 运行记录（自动生成，已 gitignore）
├── docs/                              # 文档资料
│   └── 文档Agent工作流程.pptx
├── [公开]质量文档/                     # 质量管理体系程序文件
├── 输出文档模板/                       # 文档模板
└── 项目文档/                          # 历史项目文档（文件名作为参考）
```
