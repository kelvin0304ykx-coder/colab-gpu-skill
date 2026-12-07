# 在 Colab 上跑 MiniMax H3 满血版

一条命令：排卡（A100 80GB 和 G4 轮着排）→ 装固定版本的 ComfyUI 和 H3 节点 → 下 66GB 满血主模型和 51.5GB bf16 文本编码器 → 按任务包逐条出片 → 下载回本机 → 到单元上限就停 → 释放运行时并核对。不管中途出什么事，最后都会释放并核对。

## 1. 打任务包

在 ComfyUI 里搭好 H3 工作流，用“导出（API）”存成 JSON，再连同它要的首帧、音频打包：

```
python make_pack.py --workflow examples/h3_s09_api.json --name s09 --inputs examples/s09_first.png examples/silence_107.wav
```

多跑几次往同一个包（默认 `pack/`）里追加任务。`examples/h3_s09_api.json` 是一条真实跑过的请求：两个面人特写、107 帧、1344×768、20 步、锁静音，模型已经写成满血版文件名。

## 2. 先冒烟测试（几分钱）

用 T4 走一遍整条链路，不下模型、不查显存，只验证装环境、传包、出片、下载、释放：

```
python make_pack.py --workflow examples/smoke_api.json --name smoke --inputs examples/smoke.png --pack smoke_pack
python run.py --pack smoke_pack --out out_smoke --gpus T4 --cap 0.5 --dry-run
```

## 3. 正式跑

```
python run.py --pack pack --out out --gpus A100H,G4 --cap 10 --hours 3
```

- `--gpus A100H,G4`：每轮先试 A100 80GB 高内存，再试 G4（96GB），谁先开到用谁；`--every` 控制两轮之间隔几秒（默认 300）。
- `--cap 10`：这次最多花 10 个单元（含开机和下模型），超过就停下释放。
- 开到的卡显存不到 70GB（比如普通内存的 A100 40GB）会直接放掉，满血版放不下。
- 出片和日志在 `out/`，`run_log.txt` 里有每一步、每次花费和最后的释放核对。

预算参考（A100 80GB，13.1 单元/小时）：开机加下模型约 7 分钟 ≈ 1.5 单元；之后每条 107 帧约 340 秒 ≈ 1.2 单元。

## 远端脚本

| 文件 | 做什么 |
|---|---|
| `remote/setup_comfy.py` | 装 ComfyUI 0.46.2（commit 10cdd126）、H3 MultiRef 节点、TimelineDirector（锁音频节点），后台起服务，核对节点 |
| `remote/download_models.py` | 从 HuggingFace `Comfy-Org/MiniMax-H3` 下权重，已有的跳过 |
| `remote/start_runner.py` | 解开任务包，后台拉起 `remote_run.py` |
| `remote/remote_run.py` | 逐条提交给 Colab 上的 ComfyUI，出完复制到 `/content/out/` |
| `remote/status.py` | 给本机查进度 |

长任务放在远端后台进程里跑，本机只隔 90 秒查一次进度：`colab exec` 偶尔连上就不回，靠它等会卡住。本机这头每次调用都有超时，超时会连 WSL 子进程一起结束。
