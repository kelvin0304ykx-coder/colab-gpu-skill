---
name: google-colab
description: 用 Google Colab 的计算单元（Colab Pro / Pro+ / Pay As You Go，或 Google AI Pro、Ultra 订阅附带的配额）租云端 GPU：用官方 colab 命令行开运行时（T4、L4、A100、G4）、跑脚本、传文件、查余额、释放并核对。用户提到 Colab、云端 GPU、租大卡、A100、G4、计算单元，或本机显存、内存装不下想挪到云上跑时使用。
---

# Google Colab 云端 GPU

让 AI 助手替你用 Colab 的付费算力。每开一分钟都在花你的计算单元，所以这份说明偏省：能用小卡测的不开大卡，用完马上释放，释放后要核对。

官方命令行自带完整说明，`colab skill` 能打印出来。这份只补实际用下来的做法和坑，冲突时以这份为准。

## 先问用户的事

| 动作 | 怎么做 |
|---|---|
| 查余额、看有没有运行时（`usage`、`sessions`、`status`） | 直接做，不花单元 |
| 开任何运行时 | 用户当次说了要用 Colab 才开 |
| 开 A100、G4、H100，或预计超过 1 小时、超过 15 单元 | 先报卡型、预计时长和单元数，用户点头再开 |
| 跑的中途发现会超预算 | 停下来问，不自己追加 |
| 换卡型（比如 A100 排不到想换 G4） | 先问 |
| 登录授权 | 授权码由用户自己贴进终端。用户把授权码发在对话里，也不要替他填 |
| 买单元（`colab pay`）、退出登录（`colab logout`） | 不做，要用户自己开口 |

## 素材边界

- Colab 所有等级都禁止深度伪造、文件托管和媒体分发、远程代理、挖矿。
- 真人照片和视频、克隆的真人声音留在本机，不上传。
- 不拿 Colab 当网盘：出完下载回本机，运行时一释放磁盘就清空。

## 安装

官方命令行只支持 Linux 和 macOS。

- **Linux / macOS**：`uv tool install google-colab-cli`（或 `pipx install google-colab-cli`），之后直接用 `colab`。
- **Windows**：装在 WSL（Ubuntu）里，用本目录的脚本：
  1. `wsl -d Ubuntu-24.04 -- bash <本目录>/scripts/install.sh`：装命令行和文件钥匙串（WSL 没有系统钥匙串，不装的话每次都要重新登录）。没有 `uv` 时脚本会提示安装命令，先问用户再装。
  2. 第一次登录：在终端里跑 `wsl -d Ubuntu-24.04 -- bash <本目录>/scripts/colab.sh usage`，浏览器里同意授权后，用户把授权码贴进终端。令牌明文存在 WSL 的 `~/.local/share/python_keyring/`。
  3. 之后从 PowerShell 一律通过 `scripts/colab.ps1` 调：`& <本目录>\scripts\colab.ps1 usage`。它带上钥匙串设置，把参数里的 Windows 路径换成 `/mnt/...`，参数原样传进 WSL（空格、中文、`$` 都不会被拆开或展开），去掉 WSL 每次都打印的两行提示，退出码照原样返回。

Windows 上别这么调：

- 从 Git Bash 调 wsl：它会把 `/mnt/c/...` 改成 `C:/Program Files/Git/mnt/c/...`，找不到文件。
- 从 PowerShell 写 `wsl ... bash -lc '...'`：Windows 的 PATH 会混进命令里，报语法错。
- `wsl --` 后面跟参数：会经过 WSL 的默认 shell，参数里的 `$HOME` 之类会被展开。要用 `wsl --exec`（`colab.ps1` 已经这么做）。

下文把调用简写成 `colab`。

## 一次完整的用法

1. **开工前看余额**：`colab usage`，输出 `Current balance`、`Usage rate`、`Active assignments` 三行。`Active assignments` 不是 0，说明有没关的运行时（网页里开的也算），先弄清楚是谁的。
2. **能一次跑完的用 `run`**：`colab run --gpu T4 job.py`。开机、跑脚本、自动释放，脚本出错也会释放。
3. **要分几步的用 `new` + `exec`**：
   - `colab new -s 名字 --gpu A100 --high-mem`。一定带 `-s`，不带会随机起名，后面不好找。
   - `colab exec -s 名字 -f step.py --timeout 0`。同一个运行时里，变量和 import 在多次 `exec` 之间都保留。
   - **`--timeout` 默认 30 秒**：连续 30 秒没有输出就判失败。下载模型、长时间渲染要加 `--timeout 0`，或者让脚本定时打印进度。
   - **超时只是本机不等了，远端照样跑完**。超时后别直接重跑（会跑两遍），先 `status` 看是不是还 BUSY，或者查它该写的文件在不在。
   - **`exec` 偶尔连上就不回**。长任务放到远端后台进程里跑，本机只隔一会儿查进度、下载（`h3-on-colab/` 就是这么做的）。
4. **传文件**：`colab upload -s 名字 本地文件 /content/文件`，下载是 `download -s 名字 /content/out.mp4 本地文件`。本机和 Colab 之间实测每秒 3 MB 左右，传首帧、脚本、成片没问题；模型权重别从本机传，在 Colab 上直接从 HuggingFace 下（实测 120–380 MB/s）。
5. **用完释放并核对**：`colab stop -s 名字`，然后 `colab sessions` 应该显示 `No active sessions found on server.`，`colab usage` 应该是 `Usage rate: 0.00/hr`、`Active assignments: 0`。两样都对上才算释放了。
6. **出问题时**：`colab status -s 名字` 看忙还是闲，`colab log -s 名字 -n 20` 看最近的事件；内核卡死就 `restart-kernel`；报 Session not found 说明运行时已被回收，`sessions` 确认一下。

想先摸清一台机器的情况：`colab exec -s 名字 -f scripts/gpu_probe.py --timeout 0`，报卡型、显存、CPU、内存、磁盘、Python 和 torch 版本、bf16 算力和 HuggingFace 下载速度。

## 卡和价格（2026 年 12 月实测，会变）

| 卡 | `--gpu` 写法 | 显存 | 每小时单元 |
|---|---|---|---|
| T4 | `T4` | 16 GB | 1.32 |
| A100 普通内存 | `A100` | **40 GB** | 9.59 |
| A100 高内存 | `A100 --high-mem` | 80 GB | 13.10 |
| G4（RTX PRO 6000 Blackwell） | `G4` | 96 GB | 没开到过，没测 |

- **普通内存的 A100 是 40GB 版**，要 80GB 必须带 `--high-mem`。开到卡先核显存再下模型。
- **`--gpu` 写错型号会悄悄变成 A100**，型号只写 `T4`、`L4`、`G4`、`H100`、`A100`。
- **大卡经常排不到**：返回 HTTP 503，每次要等三分多钟。一个白天连试 11 次 A100 都是 503，晚上换个时段第一次就排到。别连续死等，隔几分钟试一次，或者 A100 和 G4 轮着排（换卡型先问用户）。
- 订阅附带的单元：Google AI Plus 每月 50、Pro 200、Ultra 1000 或 2000（以 Google One 方案页为准）；单买 9.99 美元 100 单元。单元 90 天过期。
- 每次开机都是新机器，装的包、下的模型全要重来，写成开机脚本用 `exec -f` 跑，别手敲。

## 跑 MiniMax H3 满血版

见本仓库的 `h3-on-colab/`：一条命令排卡（A100 高内存和 G4 轮换）、装 ComfyUI 和 H3 节点、下 66 GB 满血版权重、按任务包逐条出片、下载回本机、到单元上限就停，最后释放并核对。实测 A100 80GB 上 1344×768、20 步约 3.2 秒一帧，开机到能出片约 7 分钟。

## 汇报

用中文报给用户：开了什么卡、跑了多久；开工前和收工后的余额（差就是这次花的单元）；结果下载到哪；释放核对的两条输出。没核对释放就不说“已经关了”。
