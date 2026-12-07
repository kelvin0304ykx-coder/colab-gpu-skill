# colab-gpu-skill

让 AI 助手（Claude Code、Codex 等支持 skill 的工具）替你用 Google Colab 的付费算力：排卡、开机、跑脚本、下载结果、用完释放并核对。附带一套在 Colab A100 80GB 上跑 **MiniMax H3 满血版**（66GB bf16）的脚本。

算力可以来自 Colab Pro / Pro+ / Pay As You Go，也可以来自 Google AI Plus / Pro / Ultra 订阅附带的 Colab 计算单元（以 Google One 方案页为准，2026 年 12 月是每月 50 / 200 / 1000–2000 个）。

## 里面有什么

| 目录 | 是什么 |
|---|---|
| `skills/google-colab/` | skill 本体：`SKILL.md`（规矩、用法、实测价格和坑）和脚本（Windows 走 WSL 的包装、安装脚本、开机体检） |
| `h3-on-colab/` | 一条命令跑 H3 满血版：`run.py`（排卡→装环境→下权重→出片→下载→到上限就停→释放核对）、`make_pack.py`（把 ComfyUI API 工作流打成任务包）、`remote/`（在 Colab 上跑的脚本）、`examples/`（H3 示例工作流和冒烟测试） |

## 这套 skill 守的规矩

- **花钱前先问**：开 A100、G4 这类大卡，或预计超过 1 小时、超过 15 单元，先报卡型、时长、单元数，等你点头。换卡型也先问。
- **到上限就停**：`run.py --cap` 设这次最多花几个单元，超过就停下释放，不自己追加。
- **用完必核对**：释放后看 `colab sessions` 没有运行时、`colab usage` 是 `0.00/hr`，两样都对上才算关了。
- **走官方命令行，照常排队**：用的是官方 `google-colab-cli`，排不到卡就隔几分钟再试，不绕过任何限制。
- **登录和付钱都由你自己来**：授权码你自己贴进终端；不会替你 `colab pay`、`colab logout`。
- **素材边界**：真人照片、视频、克隆的真人声音不上传；Colab 禁止深度伪造、文件托管和分发、远程代理、挖矿。

## 快速开始

1. 装命令行：Linux / macOS 直接 `uv tool install google-colab-cli`；Windows 在 WSL（Ubuntu）里跑 `skills/google-colab/scripts/install.sh`。
2. 登录一次：`colab usage`（Windows：`wsl -d Ubuntu-24.04 -- bash <仓库>/skills/google-colab/scripts/colab.sh usage`），按提示在浏览器里授权，把授权码贴回终端。
3. 把 `skills/google-colab/` 放进你的 AI 工具的 skill 目录（如 Claude Code 的 `~/.claude/skills/`、Codex 的 `~/.codex/skills/`），之后直接跟它说“用 Colab 跑……”。
4. 跑 H3：见 `h3-on-colab/README.md`。

## 实测（2026 年 12 月）

| 项 | 结果 |
|---|---|
| 每小时单元 | T4 1.32；A100 40GB（普通内存）9.59；A100 80GB（`--high-mem`）13.10 |
| 排卡 | A100 80GB 经常 503：一个白天连试 11 次、晚上 9 次没排到，换个时段第一次就排到 |
| 开机到能出片 | 装环境约 70 秒，下全套 124GB 满血权重约 5.5 分钟 |
| H3 满血版速度 | A100 80GB、1344×768、20 步，107 帧（4.5 秒）约 340 秒 |
| 一次跑三条（含一条 209 帧） | 40 分钟、7.87 单元 |

价格、卡型和供应都会变，以你自己 `colab usage` 和官方页面为准。

## 许可

MIT。脚本会在 Colab 上从 GitHub 拉 ComfyUI（GPL-3.0）和 H3 节点、从 HuggingFace 下 MiniMax H3 权重，它们各有自己的许可（H3 用 MiniMax H3 Community License：公开传播要标明机器生成，商用和地域有限制），用之前自己读一遍。
