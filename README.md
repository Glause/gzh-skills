# gzh-skills

我的 Codex 技能合集。每个技能放在独立的 [`skills/`](./skills/) 子目录中，点击名称可查看使用说明。

## 技能目录

| 技能 | 用途 | 输入 | 输出 |
| --- | --- | --- | --- |
| [飞书论文精读与分享](./skills/feishu-paper-share/SKILL.md) · `feishu-paper-share` | 沿论文原有章节逐段带读，左栏放原文截图，右栏放中文译文，下方讲解作者的思路、公式和实验。综述会展开重点文献，方法论文会拆解算法流程与推导。 | 论文 PDF、arXiv、DOI 或论文链接 | 飞书「我的文档库」中的一份分享文档及其链接 |

## 使用示例

将 [`feishu-paper-share`](./skills/feishu-paper-share/) 整个文件夹放到 `~/.codex/skills/` 下。首次使用前，按[飞书配置说明](./skills/feishu-paper-share/references/feishu.md#检查环境)安装并授权飞书 CLI。

在 Codex 中附上论文 PDF 或粘贴论文链接，再发送下面这句话。

> 请用 $feishu-paper-share 把这篇论文做成飞书组会分享文档，重点讲清作者为什么提出这个方法、关键公式怎么推导，以及实验结果能支持哪些结论。
