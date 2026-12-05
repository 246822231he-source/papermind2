# PaperMind 论文对比分析报告

## 1. 论文概况

- **基于图神经网络的环肽结构预测方法研究**（2024）：任务=结构预测、分子性质预测；方法=CycloGraph、ESM-2、图神经网络、图注意力网络；数据集=CYCLOPep-DB。
- **抗菌肽序列设计与活性预测的多任务学习框架**（2025）：任务=序列设计、活性预测、候选生成；方法=MultiTask-AMP、一维卷积、双向长短期记忆网络；数据集=AMPdb、PDB。
- **ProteinMPNN 与主动学习结合的环肽序列优化**（2025）：任务=序列设计、活性预测、序列优化；方法=ProteinMPNN、主动学习；数据集=PeptideBench。

## 2. 横向对比

| 论文 | 任务 | 方法 | 数据集 | 指标 |
|---|---|---|---|---|
| 基于图神经网络的环肽结构预测方法研究… | 结构预测、分子性质预测 | CycloGraph、ESM-2、图神经网络、图注意力网络 | CYCLOPep-DB | RMSD、TM-score |
| 抗菌肽序列设计与活性预测的多任务学习框架… | 序列设计、活性预测、候选生成 | MultiTask-AMP、一维卷积、双向长短期记忆网络 | AMPdb、PDB | AUC、敏感性、最小抑菌浓度 |
| ProteinMPNN 与主动学习结合的环肽序列… | 序列设计、活性预测、序列优化 | ProteinMPNN、主动学习 | PeptideBench | Hit rate、结合亲和力 |

## 3. 研究关联

- **环肽** 被 2 篇论文共享：paper1_paper1_cyclic_peptide_structure、paper3_paper3_proteinmpnn_active_learning
- **多肽设计** 被 2 篇论文共享：paper1_paper1_cyclic_peptide_structure、paper3_paper3_proteinmpnn_active_learning
- **深度学习** 被 2 篇论文共享：paper1_paper1_cyclic_peptide_structure、paper2_paper2_amp_design
- **主动学习** 被 2 篇论文共享：paper1_paper1_cyclic_peptide_structure、paper3_paper3_proteinmpnn_active_learning
- **序列设计** 被 2 篇论文共享：paper2_paper2_amp_design、paper3_paper3_proteinmpnn_active_learning
- **活性预测** 被 2 篇论文共享：paper2_paper2_amp_design、paper3_paper3_proteinmpnn_active_learning

## 4. 研究空白建议

- 可探索“结构预测—序列设计—活性验证”一体化闭环流程。
- 可增加真实湿实验数据与跨数据集泛化评估。