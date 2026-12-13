# LobClaw Skills Mirror

虾丞相（LobClaw）内置技能/模板的上游镜像（install source）。

规则：
- 本仓库只作为**安装来源**（离线兜底）；上游仓库仍是各技能卡片的**展示链接**（前往 GitHub 查看时跳原作者）。
- 每个镜像目录内 \UPSTREAM.md\ 记录出处与镜像时的 commit。
- 仅镜像打包时仍存活的仓库；上游已删除的（eternityspring/drama-skills、eternityspring/manju-laoli-skill）无本地副本，未收录。

## 镜像清单

| 镜像目录 | 上游 | 镜像 commit |
|---|---|---|
| [mattpocock-skills](mirrors/mattpocock-skills/) | mattpocock/skills | 8497ce4 |
| [emil-skills](mirrors/emil-skills/) | emilkowalski/skills | 8191efe |
| [everything-claude-code](mirrors/everything-claude-code/) | affaan-m/everything-claude-code | 4adeee6 |
| [scientific-agent-skills](mirrors/scientific-agent-skills/) | K-Dense-AI/scientific-agent-skills | 06ce43d |
| [skillcenter](mirrors/skillcenter/) | LabRAI/SkillCenter | 055e29e |
| [shuohao-skills](mirrors/shuohao-skills/) | eternityspring/shuohao-skills | 53a3cc9 |
| [agency-agents](mirrors/agency-agents/) | msitarzewski/agency-agents | dca2ec4 |
| [openopc](mirrors/openopc/) | HKUDS/OpenOPC | f8f0352 |
| [gamedev-skills](mirrors/gamedev-skills/) | gamedev-skills/awesome-gamedev-agent-skills | 38c4a02 |
| [screen-creative-skills](mirrors/screen-creative-skills/) | GongLingRui/screen-creative-skills | 2af6492e |
| [human-writing](mirrors/human-writing/) | KKKKhazix/human-writing | 288297b6 |

## 替代收录（2026-12-13 追加）

上游已删除的 eternityspring/drama-skills（短剧专项包）由以下两个替代技能补位：
- **screen-creative-skills**（31 技能：drama-creator / drama-planner / drama-evaluator 等创作-策划-评估全链路）
- **human-writing**（活人感写作：剧本/对白/口播去 AI 味）

eternityspring/manju-laoli-skill（漫剧 AIGC 提示词套装）暂无开源平替，客户端内标记「源已失效」。

## 插件镜像（2026-12-13 追加，mirrors/plugins/）

虾丞相插件中心 28 个 git clone 型预置工具的镜像收录（探活多轮确认，18 活 10 死）。安装时从本仓 `mirrors/plugins/<name>/` 拉取；插件卡片「前往 GitHub」仍指原作者。

| 镜像目录 | 上游 |
|---|---|
| [autoresearch](mirrors/plugins/autoresearch/) | karpathy/autoresearch |
| [agent-scan](mirrors/plugins/agent-scan/) | snyk/agent-scan |
| [agentic_security](mirrors/plugins/agentic_security/) | msoedov/agentic_security |
| [AI-Infra-Guard](mirrors/plugins/AI-Infra-Guard/) | Tencent/AI-Infra-Guard |
| [Dark-Moon](mirrors/plugins/Dark-Moon/) | ASCIT31/Dark-Moon |
| [Decepticon](mirrors/plugins/Decepticon/) | PurpleAILAB/Decepticon |
| [funNLP](mirrors/plugins/funNLP/) | fighting41love/funNLP |
| [pentest-ai-agents](mirrors/plugins/pentest-ai-agents/) | 0xSteph/pentest-ai-agents |
| [pentestagent](mirrors/plugins/pentestagent/) | GH05TCREW/pentestagent |
| [raptor](mirrors/plugins/raptor/) | gadievron/raptor |
| [Viper](mirrors/plugins/Viper/) | FunnyWolf/Viper |
| [canvas-ui](mirrors/plugins/canvas-ui/) | DavidHDev/canvas-ui |
| [open-code-review](mirrors/plugins/open-code-review/) | alibaba/open-code-review |
| [img2threejs](mirrors/plugins/img2threejs/) | img2threejs/img2threejs |
| [ClawSkills](mirrors/plugins/ClawSkills/) | LabRAI/ClawSkills |
| [facefusion](mirrors/plugins/facefusion/) | facefusion/facefusion |
| [Toonflow-app](mirrors/plugins/Toonflow-app/) | HBAI-Ltd/Toonflow-app |
| [OpenMontage](mirrors/plugins/OpenMontage/) | calesthio/OpenMontage |

上游已删除（未收录，客户端标「源已失效」）：open-researcher/open-researcher、open-scouts/open-scouts、PyRIT-Ship/PyRIT-Ship、fire-enrich/fire-enrich、fireplexity/fireplexity、firesearch/firesearch、open-lovable/open-lovable、libtv-labs/LibTV-CLI-Manual、Anima/Anima、pomber/graphify

其余 9 个预置走 pip / npm / curl 安装（不经 GitHub git clone），无需镜像。

## 精选技能镜像（2026-12-13 追加，mirrors/curated/）

技能市场「精选」里安装路径依赖 GitHub 的条目。安装从本镜像拉取；卡片「前往 GitHub」仍指原作者仓库。

| 镜像目录 | 上游 | 用途 |
|---|---|---|
| [libtv-skills](mirrors/curated/libtv-skills/) | libtv-labs/libtv-skills | 技能目录安装 |
| [flyelep](mirrors/curated/flyelep/) | FlyelepAI/agent-skills | generate-poster 等技能 |
| [superpowers](mirrors/curated/superpowers/) | obra/superpowers | 15 个开发工作流技能 |
| [reverse-skill](mirrors/curated/reverse-skill/) | zhaoxuya520/reverse-skill | 安全/逆向技能集 |
| [archify](mirrors/curated/archify/) | tt-a1i/archify | 架构分析技能（仅技能目录） |
| [agent-reach](mirrors/curated/agent-reach/) | Panniantong/Agent-Reach | 全网搜索技能 |
| [strix](mirrors/curated/strix/) | usestrix/strix | 渗透测试技能 |
| [strix-hmb](mirrors/curated/strix-hmb/) | HMB-research/strix | 代码项目（整仓拷贝安装） |
| [skill-recorder](mirrors/curated/skill-recorder/) | microsoft/skill-recorder | 代码项目（整仓拷贝安装） |
| [firecrawl-web-agent](mirrors/curated/firecrawl-web-agent/) | firecrawl/web-agent | 代码项目（整仓拷贝安装） |

> MCP 预置（58 条）安装走 npx / uvx / docker（npm、PyPI、Docker Hub），不依赖 GitHub git clone，故不需镜像；其 GitHub 链接仅作展示。

