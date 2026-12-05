# AI 助手工作说明

本文件给在本仓库工作的 AI 助手（Claude Code、Codex、Cursor 等）读；Claude Code 通过 `CLAUDE.md` 引用本文件。回复用中文。

整理、导入、导出素材或修改 `tools/` 前，先读并遵守 `conventions.html`（新增素材包的步骤见其中 §8）。

## 查找素材

- 搜索 `catalog/*.json`：按 `display_name`（中文名）、`keywords`（中文关键词）、`category` 和技术属性（如模型的 `dimensions`、`triangles`，特效的 `emission`、`blend`、`components`、`notes`，光照的 `time_of_day`、`lighting`、`sky`、`atmosphere`、`effects`）筛选。
- 需要给 Roblox 场景配置环境光、天空盒或后期氛围时，优先搜索 `catalog/*.json` 中 `kind == "lighting"` 的条目：每件都记录了完整的 `Lighting` 属性、`Sky` 六面贴图 ID、`Atmosphere` 与 `PostEffect` 参数，并提供纯数据 `.rbxm` 可直接导入或脚本套用。
- 不要读 `browse.html`：它是由 catalog 生成的文件，体积大，内容与 catalog 相同。
- 浏览页隐藏的素材记在 `tools/browse_hidden.json`，找素材时也应跳过它们。

## 整理素材

- 每个素材包有自己完整的导出脚本 `tools/<类型>/parsers/<包名>.py`，不写给所有包共用的导出库（特效的录制流程除外，见 `conventions.html` §3）。
- 每个包先导出几件、看过预览再全部导出；导出结果先建在 `tools/work/<包名>/stage/`，检查通过后才发布。
- 给模型生成背包、商店等物品图标时，选择、渲染、描边、stage 验证、发布和清理流程见 `conventions.html` §4.2.1、§8.6；完整实现参考 `tools/model/parsers/barbells.py`。
- 用 Roblox Studio 时另开一个窗口，打开复制到 `tools/work/<包名>/` 的副本；不在打开游戏工程的窗口里操作，不保存 `source/` 里的源文件。
- `source/` 里的原始素材不改动；在浏览页删除单件素材只是隐藏（`tools/browse_hidden.json`），“删除整包”才真正删除该包的全部文件（移到回收站，见 `tools/serve_browse.py`）。

## 范围

- 资源库只负责整理和查找，不上传。游戏从资源库挑出素材后复制到游戏工程的 `core/res/assets/`，用 Asphalt 上传，ID 记在游戏工程里；资源库不记录 Roblox ID。
- `roblox/` 只放素材，不放脚本；生成的文档用 HTML（`AGENTS.md`、`CLAUDE.md` 除外）。
