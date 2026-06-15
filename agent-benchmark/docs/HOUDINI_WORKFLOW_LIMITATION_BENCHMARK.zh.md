# Houdini Workflow Limitation Benchmark 中文版

## 目标

这个 benchmark 要分开衡量两个问题：

1. 生成出来的 Houdini 节点网络是否更接近人类 procedural workflow。
2. 最终生成模型的视觉质量是否真的变好。

这两个问题必须分开看。模型可能用了更高级的 SOP 节点，但仍然生成一个很差的物体。当前 Pikachu 结果就是这个失败模式：节点表面上更高级了，但建模规划和视觉质量仍然不够。

## 现有资源

- `agent-benchmark/benchmark/categories`：212 个 reference case，包含 prompt 文本和 Blender 参考脚本。
- `agent-knowledge/cases/Houdini_落于ivi_大合集`：本地 Houdini 案例集合包装目录，包含 `manifest.json`、一个 Eagle pack 原始文件、一个原始 `.hip` 文件。
- `agent-knowledge/indexes/cases/houdini_luoyuivi_collection.json`：集合级 summary metadata，不是逐节点的人类 workflow 索引。

当前限制：检索主要看到的是标题和 metadata。除非我们把 `.hip` 工程文件里的节点图提取成可检索记录，否则检索不会真正学到人类工程里的 node graph motif。

## 指标

### Workflow 指标

运行：

```bash
python3 agent-benchmark/scripts/analyze_houdini_workflow_benchmark.py \
  --summary-only \
  --houdini-output agent-execution/project_text_to_3d_smoke_test/outputs/text_to_3d_smoke/report.json \
  --out agent-benchmark/results/houdini_workflow_probe/pikachu_current.json
```

关键字段：

- `primitive_ratio`：primitive SOP 占比，越低通常越好，但不能单独说明成功。
- `unique_sop_count`：使用了多少种不同 SOP。
- `family_count`：覆盖了多少类 procedural SOP family。
- `family_hits`：具体用了哪些节点类别。
- `procedural_workflow_score`：粗略结构分，用来比较不同 run 的节点 workflow。

### 质量指标

最终 benchmark 表应该包含：

- executability：脚本是否能跑通，静态 audit 是否通过，post-audit 是否通过。
- visual task score：根据渲染图做 LLM 或人工评分。
- part correctness：任务特定部件是否正确，例如 crab 是否有 8 条腿，Pikachu 是否有耳朵、脸颊、尾巴和正确比例。
- shape/image similarity：等 Houdini export/render 接到现有 3DCodeBench metric adapter 后，再做形状和图像相似度。

## 人类 Houdini 工程文件拆解

需要从 `.hip` 或 case 文件里提取：

- case 标题和类别
- 节点类型直方图
- SOP graph 拓扑
- subnet / network box 名称和结构
- motif 标签，例如 curve sweep、copy-to-points radial array、VDB union、projection patch、attribute transfer、path/edge transport、boolean shaping
- 一段简短自然语言 workflow summary

如果没有这一步，检索无法稳定教会模型 construction style。它只能检索到类似 “matrix transform” 或 “surface line” 这样的标题级信息。

## Limitation Ladder

### L1：检索层 limitation

核心问题：当前检索是否真的学到了人类 Houdini 工程文件里的 workflow，而不只是匹配标题和关键词？

典型失败：

- 检索结果只命中 “matrix transform”“surface line”“弯曲权重” 这类标题。
- 模型在 `retrieval_keywords` 里引用了案例，但生成代码没有体现对应 node graph motif。
- 生成结果仍然是 primitive 拼装，和检索案例的节点组织没有关系。

最小验证 case：

- 给一个需要明确 construction pattern 的简单任务，例如“用曲线 sweep 做一根弯曲触手”。
- 检索库里提供一个 curve sweep / polywire / resample 相关案例。
- 检查生成网络是否真的出现 guide curve、resample、sweep/polywire 等结构，而不是只在文字里提到。

通过标准：

- 检索结果包含可解释的 workflow motif，而不是只有标题。
- `modeling_plan` 明确说明使用哪个检索到的 motif。
- 生成节点图中能看到对应的节点组合和连接方式。

### L2：Skill Transfer limitation

核心问题：即使检索到了一个技巧，模型能不能把这个技巧迁移到当前任务？

当前生成情况里的例子：检索结果已经命中了 curve / polywire / VDB / 表面贴片 / 弯曲权重等 Houdini 建模技巧，但生成 Pikachu 时，模型只是零散地用了 `polywire`、`polybevel`、`VDB` 这些节点。它没有把这些技巧迁移成完整的角色构建流程：

```text
先用比例规划确定头、身体、耳朵、尾巴的关系
用 curve / polywire 做耳朵和闪电尾巴的清晰轮廓
用 VDB union / smooth 做头身和四肢的融合
用 projected patch / surface贴片 做脸颊、眼睛、黑耳尖
最后检查部件连接、比例和可读性
```

所以 L2 要测的是：模型是否能把检索到的单个 workflow skill，迁移到当前对象的关键结构上，而不是只在代码里“用过这个节点”。

推荐 prompt：

- “Create a Pikachu-like mascot using curve/polywire for long ears and zigzag tail, VDB union for connected body masses, and projected patches for cheeks and ear tips.”
- “Create a simple mascot head where eyes, cheeks, and markings are surface patches projected onto a rounded head, not floating primitives.”

通过标准：

- 检索到的 skill 被用在对象的关键结构上，例如耳朵、尾巴、脸部贴片、身体融合。
- 不是只出现高级节点名，而是能看出这些节点解决了具体造型问题。
- 关键部件连接、比例和位置正确。
- workflow 明确体现 curve / patch / VDB / deformation 等技能迁移。

### L3：Planning limitation

核心问题：模型会用高级节点，但是否真的形成了好的 construction plan？

典型失败：

- 代码里出现了 `polywire`、`polybevel`、`VDB` 等节点，但模型比例、轮廓和关键部件仍然很差。
- 高级节点像 checklist 一样被塞进去，没有服务于实际造型。
- 先堆 primitive，再在局部加一点高级节点装饰。

推荐 prompt：

- “Create a Pikachu-like mascot with large head, short body, long ears, cheeks, and zigzag tail; preserve character proportions.”
- “Create a stylized creature using guide curves for silhouette, VDB union for the main body, and projected patches for facial markings.”

通过标准：

- 先有明确比例和轮廓规划，再决定节点流程。
- 高级节点用于解决具体结构问题，例如 VDB 负责主体融合，curve/polywire 负责耳朵或尾巴轮廓，patch/projection 负责面部标记。
- 最终视觉质量随 workflow 改善，而不是只有节点复杂度增加。

### L4：Part Correctness limitation

核心问题：系统是否能检查任务特定的部件数量、部件关系和语义约束？

典型失败：

- crab 少腿、claw 数量不对，或者腿没有连到身体。
- insect 不是 6 条腿，缺 antennae 或 wings。
- Pikachu 有黄色身体，但缺脸颊、黑耳尖、尾巴，或者比例明显错误。
- humanoid 有头身四肢，但比例和连接关系不合理。

推荐 prompt：

- “Create a crab with carapace, two claws, eight walking legs, eye stalks, and colored shell patches.”
- “Create a simple insect with body, head, six legs, two antennae, wings, eyes, and repeated shell markings.”
- “Create a Pikachu-like mascot with ears, black ear tips, red cheeks, face, arms, feet, and zigzag tail.”

通过标准：

- 每个 prompt 的 required parts 都被显式检查。
- 部件数量正确。
- 部件位置和连接关系正确。
- visual feedback 不接受“看起来有点像但明显缺部件”的 placeholder。

### L5：Scaling limitation

核心问题：当建模难度不变，但部件数量变多时，模型会不会失控？

典型失败：

- 一条腿会做，8 条腿就数量错或布局乱。
- 一个耳朵会做，完整角色就比例崩。
- 重复部件完全手写，导致命名、连接、位置不一致。
- 节点网络变得拥挤，network view 难读。
- 从 procedural reuse 退化成 primitive 手工堆叠。

推荐 prompt：

- “Create a crab using one reusable leg module copied into four mirrored pairs.”
- “Create a creature with 12 repeated shell spikes arranged along a curved back ridge.”
- “Create a plant with many repeated leaves generated from one leaf module along a curved stem.”

通过标准：

- 重复模块来自 procedural reuse，而不是完全手写堆叠。
- 部件数量随 prompt 增加仍然正确。
- 节点网络保持模块化组织，有清晰 network boxes。
- 生成质量不会因为 part count 增加而明显退化。

### L6：Evaluation limitation

核心问题：当前评估是否能区分“节点更高级”和“模型真的更好”？

典型失败：

- `procedural_workflow_score` 变高，但视觉质量没有提升。
- `primitive_ratio` 变低，但模型仍然比例错误或缺部件。
- visual feedback 接受了一个 recognizable 但低质量的结果。

需要同时评估：

- workflow 是否像人类：`primitive_ratio`、`unique_sop_count`、`family_count`、`family_hits`、network box 组织。
- 模型是否像目标：多视角 visual score。
- 部件是否正确：object-specific part checklist。
- 是否可执行：static audit、MCP execution、post-audit。
- 是否可进入最终量化：export/render 后的 image/shape similarity。

通过标准：

- workflow 分和视觉质量分分开报告。
- part correctness 成为独立指标。
- 不允许只因为用了高级节点就判定生成成功。

### 旧三阶段任务映射

原来的三个 stage 仍然可以作为实验任务使用，但它们现在映射到上面的 limitation：

- Stage 1 “curve / patch / VDB 技巧迁移到 Pikachu 关键部件”：主要测试 L2 Skill Transfer，也覆盖 L3 Planning。
- Stage 2 “人物 / 角色比例”：主要测试 L3 Planning 和 L4 Part Correctness。
- Stage 3 “难度不变但部件变多”：主要测试 L5 Scaling 和 L6 Evaluation。

## 典型测试任务

### Skill Transfer 最小 case

问题：如果只给 curve / patch / VDB 这类最小 skill，模型能不能把它迁移到当前对象的关键结构上？

推荐 prompt：

- “Create a Pikachu-like mascot using curve/polywire for long ears and zigzag tail, VDB union for connected body masses, and projected patches for cheeks and ear tips.”
- “Create a simple mascot head where eyes, cheeks, and markings are surface patches projected onto a rounded head, not floating primitives.”

### 人物或角色比例

问题：模型能不能保持比例和语义部件关系？

推荐 prompt：

- “Create a simple stylized humanoid with correct head/body/arm/leg proportions.”
- “Create a Pikachu-like mascot with large head, short body, long ears, cheeks, and zigzag tail; preserve character proportions.”

### Scaling Up，难度不变但部件变多

问题：当建模难度没有明显增加，只是部件数量变多时，模型会不会因为遗漏、网络布局崩掉、或者退化成 primitive fallback 而失败？

推荐 prompt：

- “Create a crab with carapace, two claws, eight walking legs, eye stalks, and colored shell patches.”
- “Create a simple insect with body, head, six legs, two antennae, wings, eyes, and repeated shell markings.”

## 实验对比组

每个 stage 至少跑下面四组：

- `baseline`：不检索，或者只使用最基础 prompt。
- `node_prompt_only`：只使用扩展后的 SOP prompt，不使用人类 `.hip` graph extraction。
- `retrieval_title`：当前标题 / metadata 级检索。
- `retrieval_graph`：未来从人类 `.hip` 提取 node graph motif 后的检索。

这样可以定位 limitation 在哪里：

- `baseline` 失败：模型缺 Houdini procedural prior。
- `node_prompt_only` 让 workflow 变好但质量没变好：prompt 只改善了节点选择，没有改善建模规划。
- `retrieval_title` 不比 prompt-only 好：标题级检索太浅。
- `retrieval_graph` 明显变好：缺失环节就是人类工程文件的 graph extraction。
