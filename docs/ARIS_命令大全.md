# ARIS / Codex Skills 命令大全

适用位置：`/Users/fengruiding/Downloads/Thesis1`

本机已发现 ARIS 仓库：

```bash
/Users/fengruiding/Auto-claude-code-research-in-sleep
/Users/fengruiding/Downloads/Auto-claude-code-research-in-sleep
```

当前 Codex 全局 skills 已安装在：

```bash
/Users/fengruiding/.codex/skills
```

当前项目 `Thesis1` 暂未发现 project-local 安装痕迹：没有 `.aris/`、`.agents/`、`AGENTS.md`。

## 最常用

### 看本机 ARIS 仓库

```bash
ls -la ~/Auto-claude-code-research-in-sleep
ls -la ~/Downloads/Auto-claude-code-research-in-sleep
```

### 更新 ARIS 仓库

```bash
cd ~/Auto-claude-code-research-in-sleep
git pull
```

### 更新全局 Codex skills

```bash
bash ~/Auto-claude-code-research-in-sleep/tools/smart_update_codex.sh
bash ~/Auto-claude-code-research-in-sleep/tools/smart_update_codex.sh --apply
```

### 给当前项目安装 ARIS Codex skills

```bash
bash ~/Auto-claude-code-research-in-sleep/tools/install_aris_codex.sh /Users/fengruiding/Downloads/Thesis1
```

### 当前项目 reconcile

```bash
bash ~/Auto-claude-code-research-in-sleep/tools/install_aris_codex.sh /Users/fengruiding/Downloads/Thesis1 --reconcile
```

### 安装 Claude-review overlay

```bash
bash ~/Auto-claude-code-research-in-sleep/tools/install_aris_codex.sh /Users/fengruiding/Downloads/Thesis1 --reconcile --with-claude-review-overlay
```

### 安装 Gemini-review overlay

```bash
bash ~/Auto-claude-code-research-in-sleep/tools/install_aris_codex.sh /Users/fengruiding/Downloads/Thesis1 --reconcile --with-gemini-review-overlay
```

### 卸载当前项目 managed Codex entries

```bash
bash ~/Auto-claude-code-research-in-sleep/tools/install_aris_codex.sh /Users/fengruiding/Downloads/Thesis1 --uninstall
```

## 研究全流程

在 Codex 对话里直接使用这些 skill 名即可，例如：

```text
/research-pipeline "离散扩散语言模型的 factorized gap"
```

常用入口：

```text
/idea-discovery "方向：..."
/research-refine "已有想法：..."
/research-refine-pipeline "方向或粗想法：..."
/experiment-plan "方法想法：..."
/experiment-bridge "根据 EXPERIMENT_PLAN.md 实现实验"
/run-experiment "运行当前实验"
/monitor-experiment "检查实验进度和结果"
/result-to-claim "根据实验结果判断能支持什么 claim"
/research-pipeline "从方向到实验和论文的全流程"
```

## 文献和查新

```text
/research-lit "找相关工作：..."
/arxiv "search arxiv ..."
/semantic-scholar "search semantic scholar ..."
/alphaxiv "解释这篇 arXiv/AlphaXiv 论文：..."
/deepxiv "逐层阅读论文：..."
/exa-search "网页检索：..."
/novelty-check "查新这个 idea：..."
/comm-lit-review "通信/无线/网络方向综述：..."
```

## 实验和系统

```text
/experiment-audit "审计实验是否可信"
/analyze-results "分析结果文件"
/ablation-planner "设计 ablation"
/experiment-queue "批量提交多 seed/多 config 实验"
/training-check "监控训练曲线"
/system-profile "性能 profiling"
/dse-loop "设计空间探索"
/qzcli "启智平台任务"
/vast-gpu "租/管 vast.ai GPU"
/serverless-modal "用 Modal 跑 GPU workload"
```

## 写论文

```text
/paper-plan "根据结果生成论文大纲"
/paper-figure "从结果生成图表"
/figure-spec "生成架构图/流程图 SVG"
/mermaid-diagram "生成 Mermaid 图"
/paper-illustration "生成论文插图"
/paper-write "写 LaTeX 论文"
/paper-compile "编译论文 PDF"
/paper-writing "完整论文写作 pipeline"
/auto-paper-improvement-loop "自动 review -> 修改 -> 编译 多轮"
/writing-systems-papers "系统论文结构规划"
```

## 投稿前审计

```text
/proof-checker "paper/"
/paper-claim-audit "paper/"
/citation-audit "paper/"
/auto-review-loop "多轮外部审稿和修改"
/research-review "对研究做深度批判审稿"
```

提交前 verifier：

```bash
bash ~/Auto-claude-code-research-in-sleep/tools/verify_paper_audits.sh paper/ --assurance submission
```

## Rebuttal / Resubmit

```text
/rebuttal "paper/ + reviews" -- venue: ICML, character limit: 5000
/resubmit-pipeline "把已完成论文转投另一个 venue"
```

## Slides / Poster

```text
/paper-slides "paper/"
/paper-poster "paper/"
```

## 专利流程

```text
/patent-pipeline "完整专利撰写流程"
/invention-structuring "整理发明披露"
/prior-art-search "现有技术检索"
/patent-novelty-check "可专利性评估"
/claims-drafting "撰写权利要求"
/specification-writing "撰写说明书"
/figure-description "附图说明"
/embodiment-description "实施例"
/jurisdiction-format "CN/US/EP 格式转换"
/patent-review "外部审查意见"
```

## 其他实用 skills

```text
/formula-derivation "推导公式"
/proof-writer "写证明"
/grant-proposal "写基金申请"
/research-wiki "维护研究知识库"
/overleaf-sync "同步 Overleaf"
/jupyter-notebook "创建/编辑 notebook"
/pdf "处理 PDF"
/doc "处理 docx"
/pixel-art "生成像素风 SVG"
/feishu-notify "发送飞书通知"
```

## Mini Benchmark 相关命令

当前项目的 mini benchmark：

```bash
python3 experiments/week1/mini_benchmark/scripts/prepare_route_a_manifest.py
python3 experiments/week1/mini_benchmark/scripts/run_route_a_api.py --dry-run --limit-models 1
```

只跑某个 VLM：

```bash
python3 experiments/week1/mini_benchmark/scripts/run_route_a_api.py --only-vlm claude_primary --limit-models 1
python3 experiments/week1/mini_benchmark/scripts/run_route_a_api.py --only-vlm openai_secondary_or_codex --limit-models 1
python3 experiments/week1/mini_benchmark/scripts/run_route_a_api.py --only-vlm gemini_primary --limit-models 1
```

当前已测通：

```text
claude_primary: claude-opus-4-7
openai_secondary_or_codex: gpt-5.5, reasoning_effort=medium
gemini_primary: gemini-3.5-flash
```

## 常用检查

### 列出全局 skills

```bash
find ~/.codex/skills -maxdepth 2 -name SKILL.md -print
```

### 搜索某个 skill

```bash
rg -n "research-pipeline|paper-writing|auto-review-loop" ~/.codex/skills
```

### 看 ARIS Codex 安装说明

```bash
sed -n '1,120p' ~/.codex/skills/README.md
```

### 看当前项目是否 project-local 安装

```bash
find . -maxdepth 3 \( -path './.aris/*' -o -path './.agents/*' -o -name 'AGENTS.md' \) -print
```

## 建议用法

有明确研究方向时：

```text
/research-pipeline "你的研究方向"
```

已有 idea 但不确定是否好：

```text
/research-refine-pipeline "你的粗想法"
```

已有实验结果，想知道能不能写论文：

```text
/result-to-claim "results/"
/paper-writing "paper project"
```

已有论文，要投稿前压测：

```text
/proof-checker "paper/"
/paper-claim-audit "paper/"
/citation-audit "paper/"
/auto-review-loop "paper/"
```
