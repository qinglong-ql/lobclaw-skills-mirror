# Claude Opus 5.5 Style

一个用于制作动画视频与视频演示的 Codex Skill。收录 **9 种风格的提示词、样片制作说明和源码**，根据用户内容选择风格，再创作新的演示。

用户指定风格时按指定风格制作；没有指定时，根据内容和使用场景选择。制作前完整阅读对应风格的提示词、制作说明和样片源码。入口提示词保持简洁，详见 [SKILL.md](SKILL.md)。

风格资料来自 **[LemoLab / Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar)**。本仓库将其中九种风格整理成可安装的 Skill，不是 Anthropic 官方项目；名称沿用本地 Skill，不要求使用某个特定模型。

## 安装

将本仓库克隆到 Codex 的技能目录。若设置了 `CODEX_HOME`，请使用其下的 `skills` 目录。

**Windows PowerShell：**

```powershell
git clone https://github.com/GODGOD126/claude-opus-5-5-style.git "$HOME/.codex/skills/claude-opus-5-5-style"
```

**macOS / Linux：**

```bash
git clone https://github.com/GODGOD126/claude-opus-5-5-style.git "${CODEX_HOME:-$HOME/.codex}/skills/claude-opus-5-5-style"
```

也可以下载仓库 ZIP，解压后将包含 `SKILL.md` 的目录命名为 `claude-opus-5-5-style`，放入技能目录。已有同名安装时先保留本地修改。安装后在新的 Codex 对话中调用。

## 使用

```text
$claude-opus-5-5-style
根据这份文案和配音制作演示视频，请自动选择合适的风格。
```

```text
$claude-opus-5-5-style
使用白板讲解风格，把这段内容做成 16:9 演示，保留原始配音。
```

```text
$claude-opus-5-5-style
使用蜡笔儿童绘本风格，制作一个新的睡前故事动画。
```

## 九种风格

| 风格 | 适用场景 | 风格提示词 | 原版样片 |
|---|---|---|---|
| 数据叙事 | 数据、趋势、对比 | [STYLE.md](assets/lemo-opuscar/styles/dataviz/STYLE.md) | [观看 / 下载](https://github.com/lemomo-ai/lemo-opuscar/releases/download/films/dataviz.mp4) |
| 等距信息图 | 系统结构、工作流、科普 | [STYLE.md](assets/lemo-opuscar/styles/iso-infographic/STYLE.md) | [观看 / 下载](https://github.com/lemomo-ai/lemo-opuscar/releases/download/films/iso-infographic.mp4) |
| 暗色科技发布 | 软件发布、产品演示 | [STYLE.md](assets/lemo-opuscar/styles/dark-keynote/STYLE.md) | [观看 / 下载](https://github.com/lemomo-ai/lemo-opuscar/releases/download/films/dark-keynote.mp4) |
| 活体实机录屏 | 软件操作、功能讲解 | [STYLE.md](assets/lemo-opuscar/styles/living-screencast/STYLE.md) | [观看 / 下载](https://github.com/lemomo-ai/lemo-opuscar/releases/download/films/living-screencast.mp4) |
| 瑞士动态排版 | 观点、重点信息、发布总结 | [STYLE.md](assets/lemo-opuscar/styles/swiss-motion/STYLE.md) | [观看 / 下载](https://github.com/lemomo-ai/lemo-opuscar/releases/download/films/swiss-motion.mp4) |
| 象形运动图形 | 清单、分类、步骤盘点 | [STYLE.md](assets/lemo-opuscar/styles/pictogram-motion/STYLE.md) | [观看 / 下载](https://github.com/lemomo-ai/lemo-opuscar/releases/download/films/pictogram-motion.mp4) |
| 蓝图 / 工程制图 | 技术原理、工程结构 | [STYLE.md](assets/lemo-opuscar/styles/blueprint/STYLE.md) | [观看 / 下载](https://github.com/lemomo-ai/lemo-opuscar/releases/download/films/blueprint.mp4) |
| 白板讲解 | 科普、概念与因果解释 | [STYLE.md](assets/lemo-opuscar/styles/whiteboard/STYLE.md) | [观看 / 下载](https://github.com/lemomo-ai/lemo-opuscar/releases/download/films/whiteboard.mp4) |
| 蜡笔儿童绘本 | 儿童科普、故事、温情表达 | [STYLE.md](assets/lemo-opuscar/styles/crayon-book/STYLE.md) | [《The Moon Can't Sleep》](https://github.com/lemomo-ai/lemo-opuscar/releases/download/films/crayon-book.mp4) |

每个风格目录包含 `STYLE.md`、`DEMO.md` 和 `demo/` 源码。更多展示可查看[原作者风格图鉴](https://lemomo-ai.github.io/lemo-opuscar/)。样片 MP4 链接指向原作者的 Release，视频文件未打包进本仓库。

## 运行边界

安装 Skill 不需要安装渲染环境。实际制作或重建样片时，按 [TECHNIQUE.md](assets/lemo-opuscar/TECHNIQUE.md) 及各风格 `DEMO.md` 准备 Node.js、Python、FFmpeg 和所需依赖。原始构建脚本主要面向 macOS / Linux；Windows 可按上游说明使用 WSL，或自行适配。

本仓库包含所选风格的现有源文件与共享代码；字体文件、语音模型、乐器采样和部分运行时资源需按上游说明另行获取。安装完成不等于所有样片都能立即一键渲染。

## 来源与许可

- 本仓库的 Skill 入口、界面元数据及新增文档使用 [MIT](LICENSE)。
- `assets/lemo-opuscar/` 为本地已安装资料的副本，保留原文件内容和 [LemoLab 原始许可证](assets/lemo-opuscar/LICENSE)。这是一份九风格资料快照，不是上游完整仓库，也不自动同步上游变更。
- 字体、采样、数据、品牌标识等第三方内容遵循各自许可，详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 和每个样片的 `CREDITS`。
- 学习样片的视觉语言与技术，按自己的需求创作；第三方品牌和商标的权利不因源码采用 MIT 而转让。
