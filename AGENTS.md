# AI 助手工作说明

本文件给在本仓库工作的 AI 助手（Claude Code、Codex、Cursor 等）读；Claude Code 通过 `CLAUDE.md` 引用本文件。回复用中文。

整理、导入、导出素材或修改 `tools/` 前，先读并遵守 `conventions.html`（新增素材包的步骤见其中 §8）。

## 查找素材

- 搜索 `catalog/*.json`：按 `display_name`（中文名）、`keywords`（中文关键词）、`category` 和技术属性（如模型的 `dimensions`、`triangles`，特效的 `emission`、`blend`、`components`、`notes`，光照的 `time_of_day`、`lighting`、`sky`、`atmosphere`、`effects`）筛选。
- 需要给 Roblox 场景配置环境光、天空盒或后期氛围时，优先搜索 `catalog/*.json` 中 `kind == "lighting"` 的条目：每件都记录了完整的 `Lighting` 属性、`Sky` 六面贴图 ID、`Atmosphere` 与 `PostEffect` 参数，并提供纯数据 `.rbxm` 可直接导入或脚本套用。
- 不要读 `browse.html`：它是由 catalog 生成的文件，体积大，内容与 catalog 相同。
- 浏览页隐藏的素材记在 `tools/browse_hidden.json`，找素材时也应跳过它们。

## Blender 建模

- 从零构思生物、扩充图鉴或先看不同造型时，先用 [creature-concept-designer](blender-skills/.claude/skills/creature-concept-designer/SKILL.md)。可先交付标准姿势的斜前选稿，逐件检查小图辨识度、细节丰富度和构造难度，其余视图记待补证。选定造型后保留斜前原稿，补正侧背，按下文复审。给定造型直接还原时跳过创意选型。

- 角色原画只采用 [§4.1.2 建模难度](conventions.html#concept-difficulty) 中的「低」或「较低」两档。新画、重设计和修订时，`concept-artist` 出图前逐件拆成基本体，按最难的必要部件筛选；`concept-analysis` 和 `concept-review` 按实际成图复核小图辨识度、部件间隙与难度。中等及以上先简化或换题，不能靠增加视图放行。单独记录难度依据与四视图结论，批量制作也逐件执行。单张概念图、旧稿衍生和补画同样先筛选。按[绿洲巨蝎复盘](conventions.html#concept-shape-risk)避开双指内扣、依赖狭缝或精确遮挡的造型，把替代形状写入出图说明。
- 今后生成或修订角色原画一律按 [§4.1.1 标准姿势](conventions.html#concept-pose) 出图。人形默认 A 姿，四足自然站立，特殊体型先定静止姿势和支撑基准。单张设定图、四视图和补图共用同一姿势，动作示意另列。审核时逐件核对标准姿势、正背镜像轮廓和正交三面共同高度，局部修订后也要复核整套图。
- 新角色或重设计按 [concept-artist](blender-skills/.claude/skills/concept-artist/SKILL.md) 准备[四视图](conventions.html#concept-views)。沿用选定的斜前稿（新画约 45°）定神态、体积和配色，正面、严格侧面、背面用同尺度平视正交图定尺寸与连接。视频先取多角度和细节帧。前后布局不明时补俯视，非对称且被遮挡时补另一侧。已有图先核对，只补缺项。
- 按 [concept-review](blender-skills/.claude/skills/concept-review/SKILL.md) 逐件对照斜前原稿和正交三面，查五官、层次、遮挡与结构。视图有矛盾先修订复审，整套通过且用户确认该版本后再建模。仅选稿、审核或指定局部出图时按请求交付，标明缺失视图。仅改动作或导出已有模型时不重走原画流程。
- 新设计或重做可动角色时，按 [§4.1.3 动作可行性](conventions.html#concept-motion) 和 [动作规划](blender-skills/.claude/skills/roblox-toy-style/references/motion-planning.md) 先定体型、移动和攻击方式，分清后续预留与本次交付。四视图确认后，用未绑定的灰模副本试摆跑步收展、攻击等关键姿势，检查过渡和复位后再细化。只制作用户指定的动作。
- 建模使用本仓库的 Git 子模块 `blender-skills/`，以主仓库记录的版本为准。若尚未初始化，在仓库根目录运行 `git submodule update --init --recursive -- blender-skills`。若已有本地修改，先保护这些修改，不强制切换版本。
- 新建或修改模型时，先读 [技能库工作流程](blender-skills/CLAUDE.md) 和 [blender-director](blender-skills/.claude/skills/blender-director/SKILL.md)，明确用途、尺度、面数预算和交付内容，再按任务选用专业技能。Roblox 玩具风角色同时使用 [roblox-toy-style](blender-skills/.claude/skills/roblox-toy-style/SKILL.md)。本节的技能名和 `references/` 路径均相对于 `blender-skills/.claude/skills/`，即使全局安装了同名技能，也读取这里的版本。资源库的单位、命名、调色板和导出约定以 `conventions.html` 及已有资产接口为准。
- 有原画时，在操作 Blender 前按 `references/reference-image-match.md` 分析机位、轮廓、比例、配色与关键特征。先匹配相机和大体块，再细化结构、材质和灯光。分阶段通过 MCP 截图与原图同角度对照，修正后复查正面、两侧、背面和反向斜视。批量制作也要逐件检查。
- 新建或重配色的模型以原画或设计目标为准，按单件或系列自定义调色板，随素材包保存。缺色时直接另建或扩展一份调色板，保留原文件。游戏版和预览使用同一套配色，按 `conventions.html` §4.2、§8.3 核对贴图版与顶点色版。
- 建模前必须连通 Blender MCP。先用 `get_addon_status` 和 `get_scene_info` 检查插件与当前场景。未运行时启动带界面的 Blender，等插件自动启动并重试。已运行但未连通时，排查插件服务和本机端口（默认 `localhost:9876`），按 [Blender MCP 连接指南](blender-skills/docs/BLENDER_MCP_SETUP.md) 恢复连接。多窗口时先确认接入的文件和场景，保护未保存的工作，不清空或覆盖无关工程。
- 按 `references/mcp-integration.md` 和当前 MCP 工具说明，在已连接的 Blender 中逐步建模、调整、绑定、检查和导出。优先用专用工具，需要 Python 时通过 `execute_blender_code` 运行，使用 `look` 或等效截图工具查看结果。断线时先重连并核对现场，确实无法恢复就说明阻塞，未经用户同意不改用后台 `blender -b` 代替 MCP 建模。
- 导出前按 `asset-optimization`、`qa-review` 和 `references/validation-checklist.md` 检查。有原画时加查 `references/visual-match-checklist.md`，有动作时检查连续播放、循环和接地。交付时说明实际验证范围及剩余差异。

## 整理素材

- 每个素材包有自己完整的导出脚本 `tools/<类型>/parsers/<包名>.py`，不写给所有包共用的导出库（特效的录制流程除外，见 `conventions.html` §3）。
- 每个包先导出几件、看过预览再全部导出；导出结果先建在 `tools/work/<包名>/stage/`，检查通过后才发布。
- 给模型生成背包、商店等物品图标时，选择、渲染、描边、stage 验证、发布和清理流程见 `conventions.html` §4.2.1、§8.6；完整实现参考 `tools/model/parsers/barbells.py`。
- 用 Roblox Studio 时另开一个窗口，打开复制到 `tools/work/<包名>/` 的副本；不在打开游戏工程的窗口里操作，不保存 `source/` 里的源文件。
- `source/` 里的原始素材不改动；在浏览页删除单件素材只是隐藏（`tools/browse_hidden.json`），“删除整包”才真正删除该包的全部文件（移到回收站，见 `tools/serve_browse.py`）。

## 范围

- 资源库只负责整理和查找，不上传。游戏从资源库挑出素材后复制到游戏工程的 `core/res/assets/`，用 Asphalt 上传，ID 记在游戏工程里；资源库不记录 Roblox ID。
- `roblox/` 只放素材，不放脚本；生成的文档用 HTML（`AGENTS.md`、`CLAUDE.md` 除外）。
