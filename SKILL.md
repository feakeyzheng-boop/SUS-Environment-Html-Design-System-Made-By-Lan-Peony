---
name: kangheng-html-apple-gradient
description: 按「康恒html-Apple-渐变」制作、改版、审阅或验收康恒品牌的本地 HTML 汇报。匹配「康恒HTML-Apple-渐变」「SUS HTML 汇报」「康恒蓝绿渐变投屏页」「SUS Environment Html Design System」，以及明确要求沿用康恒 Apple 逐页版、对比下钻或岗位交接设计的任务。配套 Impeccable、Diagram Design 和 Playwright 随此技能提供。
---

# 康恒html-Apple-渐变

## 开始

定位本 `SKILL.md` 所在目录。制作、改版或验收时先运行该目录内的 [配套技能检查](scripts/companions.py)，在当前项目目录运行即可。

```bash
python3 "<技能目录>/scripts/companions.py" ensure
```

Windows 可用 `python`。输出列出三个技能的 `skill` 路径和版本来源。联网时检查 Impeccable 官方最新发行包及其余两项的默认分支。网络受限时可用已验证缓存或随包快照。需要明确离线时加 `--offline`。由主技能自动走这个入口，同事安装这一个技能即可。

## 写作与设计

1. 从 [可运行 HTML 底版](assets/report.html) 另存工作稿。先读本期材料和现有工作稿，用当期标题、统计、状态与可访问底稿替换示例内容。按对象和汇报目的选页。
2. 用 [品牌与版式](references/layout.md) 决定逐页阅读顺序、渐变用途和数据结构。明确一页要讲清的问题。对比图显示分母和单位，流程节点列材料、AI 可辅助事项、人工判断及交付。返回保留原选中项和位置。
3. 按任务读取上一步返回的技能文件及其相关引用。
   - **Impeccable** 处理页面层级、诊断与打磨。用实际项目目录作为工作目录，从返回的技能目录调用其现行 launcher。方案服从本期事实和康恒设计约定。
   - **Diagram Design** 处理流程、泳道及岗位交接。使用本文档的康恒蓝绿、字体、留白和相关品牌标色，作为当前任务的样式来源。按上游当前版式指引绘制自包含图。
   - **Playwright** 验证交互。使用 [运行入口](scripts/playwright_cli.py) 代填上游文档示例中的 `playwright-cli`，保留命令和参数。运行入口按需取得官方 CLI 和浏览器组件。检查本地 HTML 时启动一个绑定 `127.0.0.1`、以报告目录为根的短时 HTTP 预览，从本机预览地址打开，验证完关闭。
4. 交付可离线打开的 HTML。核对桌面、手机和实际投屏尺寸。用本期数据走通用到的选页、数据下钻、节点返回和底稿入口。
