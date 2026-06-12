# 文献库 / Literature Library

**研究方向：** AI辅助程序化3D建模 + 图像引导参数调优 + Houdini节点图操控

**下载日期：** 2026-05-14

---

## 已下载论文 (6篇)

### 🔥 核心论文（高度相关）

#### 1. **DI-PCG: Diffusion-based Efficient Inverse Procedural Content Generation**
- **文件：** `DI-PCG_2412.15200.pdf` (24 MB)
- **arXiv ID：** 2412.15200
- **日期：** 2024年12月
- **作者：** Wang Zhao, Yan-Pei Cao, Jiale Xu, Yuejiang Dong, Ying Shan
- **核心贡献：** 轻量级扩散模型直接从图像恢复程序化参数（7.6M参数，30 GPU小时）
- **相关度：** ⭐⭐⭐⭐⭐ - 直接解决图像→参数问题，可泛化到真实图像
- **链接：** https://arxiv.org/abs/2412.15200

#### 2. **ProcGen3D: Learning Neural Procedural Graph Representations for Image-to-3D**
- **文件：** `ProcGen3D_2511.07142.pdf` (25 MB)
- **arXiv ID：** 2511.07142
- **日期：** 2025年11月
- **作者：** Xinyi Zhang, Daoyi Gao, Naiqi Li, Angela Dai
- **核心贡献：** 神经程序化图表示 + MCTS引导采样实现图像对齐
- **相关度：** ⭐⭐⭐⭐⭐ - 显式程序化图表示 + 图像引导优化
- **链接：** https://arxiv.org/abs/2511.07142

#### 3. **Proc3D: Procedural 3D Generation and Parametric Editing with LLMs**
- **文件：** `Proc3D_2601.12234.pdf` (8.0 MB)
- **arXiv ID：** 2601.12234
- **日期：** 2026年1月
- **作者：** Fadlullah Raji, Stefano Petrangeli, Matheus Gadelha, Yu Shen, Uttaran Bhattacharya, Gang Wu
- **核心贡献：** 程序化紧凑图(PCG)表示 + LLaMA-3微调实现文本→程序化图（400倍加速）
- **相关度：** ⭐⭐⭐⭐ - 展示LLM可生成/编辑程序化图，但输入是文本非图像
- **链接：** https://arxiv.org/abs/2601.12234

### 📚 相关论文

#### 4. **CityX: Controllable Procedural Content Generation for Unbounded 3D Cities**
- **文件：** `CityX_2407.17572.pdf` (4.8 MB)
- **arXiv ID：** 2407.17572
- **日期：** 2024年12月
- **核心贡献：** 多智能体框架处理多模态输入（OSM、语义地图、卫星图像）生成城市
- **相关度：** ⭐⭐⭐ - 展示图像条件PCG，但限定于城市领域
- **链接：** https://arxiv.org/abs/2407.17572

#### 5. **A Comprehensive Survey on 3D Content Generation**
- **文件：** `3D_Generation_Survey_2402.01166.pdf` (354 KB)
- **arXiv ID：** 2402.01166
- **日期：** 2024年2月
- **核心贡献：** 3D生成方法的全面综述
- **相关度：** ⭐⭐⭐ - 背景知识/综述，无具体方法
- **链接：** https://arxiv.org/abs/2402.01166

#### 6. **Procedural 3D Terrain Generation using Generative Adversarial Networks**
- **文件：** `Terrain_GAN_2010.06411.pdf` (14 MB)
- **arXiv ID：** 2010.06411
- **日期：** 2020年
- **核心贡献：** 基于GAN的地形程序化生成
- **相关度：** ⭐⭐ - 较老的工作；领域特定（地形）
- **链接：** https://arxiv.org/abs/2010.06411

---

## 待下载论文（ACM/IEEE付费论文）

以下论文需要机构访问权限或付费购买：

1. **An Inverse Procedural Modeling Pipeline for SVBRDF Maps** (ACM TOG 2022)
   - DOI: 10.1145/3502431
   - 可微分材质图优化（PyTorch + L-BFGS-B）

2. **A Novel Framework for Inverse Procedural Texture Modeling** (ACM TOG 2019)
   - DOI: 10.1145/3355089.3356516
   - CNN参数预测 + 混合算法优化

3. **Inverse Procedural Modeling of Branching Structures by Inferring L-Systems** (ACM TOG 2020)
   - DOI: 10.1145/3394105
   - L系统规则推断（植物/树木）

4. **Interactive Optimization of Scaffolded Procedural Patterns** (ACM SIGGRAPH 2024)
   - DOI: 10.1145/3721238.3730667
   - 交互式用户引导的程序化模式优化

5. **Approximating Procedural Models of 3D Shapes with Neural Networks** (CGF 2025)
   - DOI: 10.1111/cgf.70024
   - NNProc - 可逆程序化模型神经逼近

6. **Single-View 3D Reconstruction via Differentiable Rendering and Inverse PCG** (Symmetry 2024)
   - DOI: 10.3390/sym16020184
   - 可微渲染 + 逆向PCG结合

---

## 研究空白与机会

基于这些论文，以下是关键研究空白：

1. ✅ **Houdini专用逆向PCG** - 现有工作都是特定领域表示
2. ✅ **迭代式"vibe coding"** - 现有方法都是一次性预测
3. ✅ **多模态（视觉+语言）程序化编辑** - 无同时使用图像和文本的系统
4. ✅ **AI代理操控DCC工具** - 无针对Houdini/Blender等的代理
5. ✅ **不可微系统的优化** - Houdini节点图大多不可微

---

## 阅读优先级

**第一优先级（必读）：**
1. DI-PCG - 最直接相关的方法
2. ProcGen3D - 程序化图表示 + 图像对齐
3. Proc3D - LLM驱动的程序化生成

**第二优先级（深入理解）：**
4. NNProc（待下载）- 可逆神经逼近
5. 单视图3D重建论文（待下载）- 可微渲染 + 逆向PCG

**第三优先级（背景知识）：**
6. 3D生成综述 - 领域概览
7. 其他逆向PCG论文 - 方法论参考

---

## 使用说明

### 快速检索
```bash
# 搜索所有PDF中的关键词
grep -r "inverse procedural" *.pdf

# 按大小排序
ls -lhS *.pdf

# 按日期排序
ls -lht *.pdf
```

### 推荐阅读工具
- **Zotero** - 文献管理（可添加标签、笔记）
- **Okular / Preview** - PDF阅读器
- **PDF.js** - 浏览器内阅读

---

**文献综述完整版：** 参见 `../research/ideas/LITERATURE_REVIEW.md`

**下一步：** 进入创意生成阶段 → `/idea-creator`
