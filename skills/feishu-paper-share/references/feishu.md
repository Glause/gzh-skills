# 从 PDF 到飞书

## 检查环境

先运行 `command -v lark-cli`（Windows 用 Get-Command），有 CLI 时查看 `lark-cli profile list` 及对应 `lark-cli auth status --json`，只提取必要的身份和可用性。优先用户指定或当前任务明确的账号，多个同名账号且目标不明才询问。后续命令统一传 `--profile 配置名`，不要改变全局默认账号。needs_refresh 且 available 为真可先让正常请求自动刷新。

缺少 CLI 时先提示安装 Node.js/npm 和[官方飞书 CLI](https://github.com/larksuite/cli)。按缺少的步骤引导执行，已有配置不要重置。

```sh
npm install -g @larksuite/cli
lark-cli config init
lark-cli auth login --domain docs
```

由用户在正确租户完成应用配置和登录授权。权限不足按具体 missing_scopes 补充最小权限，包括文档读写、图片上传及需要的文档库权限。授权前可继续独立的论文准备。不要索取密钥或回显凭据。安装版本的帮助优先。若提供 lark-shared、lark-doc 技能，遵循有关身份、创作流程和 XML 规范。

## 本地加工

在新建的临时工作目录运行，变量 TOOL 指向本技能的 scripts/paper.py 绝对路径。需要 Python 3，inspect 和 crop 依赖新版 PyMuPDF，缺少时用临时虚拟环境或 pip --target 在工作目录内安装。脚本不调用飞书。路径含空格时加引号。

```sh
python3 "$TOOL" inspect source.pdf 1 2
python3 "$TOOL" crop source.pdf crops.json\npython3 "$TOOL" inspect source.pdf --coverage crops.json
python3 "$TOOL" check draft.xml
```

inspect 省略页码即列出所有页面。每行是旋转后页面内以点为单位的左上、右下坐标及文字，原点在左上。另用整页渲染确认图片、列序与公式。按实际位置创建 crops.json，每个区域一行，页码从 1 开始，文件名用字母、数字、横线或下划线，后缀 .png。以下仅示意结构。

```json
[["abstract.png",1,48,120,300,245],["section-a.png",2,48,55,300,202]]
```

crop 输出到当前目录，可调 --zoom，默认 3.5。不会覆盖同名图。用 inspect --coverage 对照最终实际使用的裁图清单，列出文本行中心未覆盖或多次覆盖的位置。逐条判断是否为标题、页码、书目或有意重复，补齐遗漏正文。此检查无法识别扫描页、图片内部文字和边缘截断。预览裁图，检验首尾及汉字字体。复杂图可复用论文原图，补充图用 Mermaid 渲染成 PNG 或矢量绘图后导出 PNG，线条、箭头、变量和图例必须清楚。不要在文档中留下源文件路径。

## DocxXML

草稿使用相邻的顶层块，不包文档根节点。示例展示语法，替换内容。文本中的 &、<、> 要 XML 转义。不要把 Markdown 语法当富文本。公式不带美元符号。长公式分行，注意 Python 字符串的反斜线转义。

```xml
<title>中文译名分享｜Original Title</title>
<callout emoji="💡" background-color="light-blue" border-color="blue"><p>作者利用短时雷达回波与条件扩散模型，尝试分开速度接近的目标。</p></callout>
<h1 seq="auto">引言 Introduction</h1>
<grid><column width-ratio="0.5"><img path="@./section-a.png" width="390"/></column><column width-ratio="0.5"><p><b>原文翻译</b></p><p>补零会增加频率采样点数，但仍可能无法分开相邻目标。</p></column></grid>
<p><b><span text-color="blue">频率点多了，两个峰为什么还挤在一起？</span></b></p>
<p>原文里的“增加”指画谱时取的点。把 32 次回波补零到 128 点，频率网格加密了四倍，观测时长却没变。令采样间隔为 <latex>\Delta t</latex>，补零后的点数为 <latex>M</latex>，相邻频率点的间隔就是</p>
<p align="center"><latex>\Delta f=\frac{1}{M\Delta t}</latex></p>
<p>因此同一个宽峰可以画得更细，能否辨认出两个目标还要看实际观测中留下了多少区分它们的线索。</p>
```

## 创建、核对与修复

从工作目录运行。有 lark-doc 创作流程时，用 init-draft 返回的实际草稿路径替换 draft.xml，同一份草稿完成检查与发布。所有命令按前述约定补上同一个 profile。先检查 CLI 帮助，确认支持 my_library。旧版本不支持时提示升级，不静默降级到云盘根目录。

```sh
lark-cli docs +script --command parse --content @./draft.xml --format json
lark-cli docs +create --as user --parent-position my_library --doc-format xml --content @./draft.xml --dry-run
lark-cli docs +create --as user --parent-position my_library --doc-format xml --content @./draft.xml > created.json
lark-cli docs +fetch --as user --doc "$DOC" --detail with-ids > fetched.json
python3 "$TOOL" check draft.xml fetched.json
```

- 确认解析结果 data.assessment.status 为 passed，核对 dry-run 的身份与 parent_position。实际创建只做一次，核对 ok、identity、warnings 及 data.document，保存返回的真实 URL 和 ID，DOC 用此 URL 或 ID。若返回 wiki 链接，保留原地址。不要更改分享权限。若有空间读取权限，可对照个人文档库空间 ID 和 wiki +node-get 返回的位置。缺少额外读取权限时，依据创建请求和返回结果核对，不能把只做了 dry-run 当成已创建。
- 长文分批时第一批含标题，后续用 docs +update --command append 追加无标题片段到同一文档。保存各批首尾标记，按顺序拼成完整 draft.xml 再检查。超时先查创建结果或回读末尾，未确认前不重发创建或追加。部分失败只修受影响块，保留并发编辑。
- check 使用标准库比较草稿与实际返回的正文、标题、分栏、图片上传、链接、表格和公式。确认标题下面的第一个块为 callout，概括文字保留且未重复，作者和链接在框外。自动检查不验证翻译、叙述衔接和屏幕布局。遇到平台规范化差异先辨认真实问题。图片若有疑问用 docs +media-preview 或可用界面检查。别把本地解析通过当成线上验收。
