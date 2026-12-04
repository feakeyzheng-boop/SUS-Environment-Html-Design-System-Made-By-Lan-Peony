# SUS Environment Html Design System Made By Lan@Peony

**康恒html-Apple-渐变**是一个可复用的 Codex 技能包，用康恒品牌标识和蓝绿渐变制作本地 HTML 汇报。附 [可直接打开的 HTML 底版](assets/report.html)，可演示选页投屏、工时比较、逐项明细、岗位交接和底稿查找。底版里的内容是示例。

## 安装到 Codex

在 Codex 打开目标项目。对私有仓库有读取权限的同事，可以在项目终端执行一次。

```bash
git clone https://github.com/feakeyzheng-boop/SUS-Environment-Html-Design-System-Made-By-Lan-Peony.git .agents/skills/kangheng-html-apple-gradient
```

也可以从 GitHub 下载 ZIP，解压后将包含 `SKILL.md` 的完整文件夹放到项目的 `.agents/skills/kangheng-html-apple-gradient`。随后在同一个项目聊天里调用 $kangheng-html-apple-gradient。

**让 Codex 帮忙安装时，可直接发送这句话。**

> 请在当前项目的 .agents/skills/kangheng-html-apple-gradient 安装这个 GitHub 仓库，并确认 Codex 能识别康恒html-Apple-渐变。仓库是 https://github.com/feakeyzheng-boop/SUS-Environment-Html-Design-System-Made-By-Lan-Peony

安装使用 Git。配套检查使用 Python 3.10+，新版源码同步使用 Git 2.30+。更新 Impeccable 发行包和执行浏览器自动化时使用 Node.js 20+ 及其 `npx`。Playwright 运行入口按需取得官方组件。直接在浏览器查看 HTML 底版即可使用页面交互。让技能做自动化验收时，由 Codex 启动本机预览并用 Playwright 检查。

## 怎么用

以下说法都能匹配此技能。加上本期材料、受众和你想讨论的问题，Codex 会用同一套版式组织新稿。

| 场景 | 可以直接这样说 |
| --- | --- |
| 从本期材料出稿 | 用 $kangheng-html-apple-gradient 做一份康恒 HTML 汇报，给经营班子看。首页突出待决定事项，保留底稿链接。 |
| 调整已有页面 | 用康恒HTML-Apple-渐变逐页改版这份汇报，沿用康恒蓝绿渐变，保留统计口径和底稿。 |
| 准备流程讨论 | 用 SUS HTML 汇报把这份流程做成岗位交接图，点开每步可看到材料、AI 辅助、人工判断和交付。 |
| 核对现场投屏 | 用康恒蓝绿渐变投屏页的技能验收这份 HTML，检查手机、投屏、选页和返回定位。 |

也可用关键词 **康恒html-Apple-渐变**、**SUS Environment Html Design System** 或 **康恒 Apple 逐页版**。直接标记 $kangheng-html-apple-gradient 可以明确指定模板。

## 配套技能如何更新

一次安装就包含 Impeccable、Diagram Design 和 Playwright 的可用快照。使用主技能时，并行检查三个上游。Impeccable 跟随官方 npm 最新发行包，Diagram Design 和 Playwright 技能跟随官方仓库默认分支。发现更新时自动取得对应目录，现场直接从返回的路径调用。Playwright 运行入口也会取得官方 CLI 最新版。

当前的随包版本和校验值在 [快照索引](assets/companions/index.json) 中。仓库的 [自动更新任务](.github/workflows/sync-companions.yml) 每天检查两次，也可在 GitHub Actions 手动运行。已下载的旧包在联网使用时也可获取上游新版。离线使用时会标明采用的缓存或随包版本。

| 配套技能 | 用途 | 官方来源 |
| --- | --- | --- |
| Impeccable | 视觉层级、版面诊断及打磨 | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) |
| Diagram Design | 流程、泳道及岗位交接图 | [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) |
| Playwright | 浏览器、移动端及投屏交互验证 | [microsoft/playwright-cli](https://github.com/microsoft/playwright-cli) |

上游许可证和声明随相应快照保留。康恒品牌规范、当前数据入口与验证要点见 [版式与数据](references/layout.md)。
