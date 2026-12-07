r"""在 Colab 运行时上跑的体检：卡型、显存、CPU/内存/磁盘、Python 和 torch 版本、bf16 矩阵乘速度、HuggingFace 下载速度。

用法（PowerShell）：
    & ...\colab.ps1 exec -s <名字> -f .\skills\google-colab\scripts\gpu_probe.py --timeout 0
或一次性开、跑、释放：
    & ...\colab.ps1 run --gpu T4 .\skills\google-colab\scripts\gpu_probe.py

CPU 运行时会跳过 GPU 部分。下载测速最多 20 秒，内容直接丢弃，不落盘。
"""
import shutil
import subprocess
import sys
import time

HF_TEST_URL = (
    "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/"
    "split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors"
)


def sh(cmd: str) -> None:
    print(f"$ {cmd}", flush=True)
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
    print((r.stdout + r.stderr).strip(), flush=True)
    print(flush=True)


has_gpu = shutil.which("nvidia-smi") is not None
if has_gpu:
    sh("nvidia-smi --query-gpu=name,memory.total,driver_version,power.limit --format=csv")
else:
    print("没有 nvidia-smi：这是 CPU 或 TPU 运行时，跳过 GPU 测试\n", flush=True)
sh("nproc; free -g | head -2; df -h /content | tail -1")
print(f"python {sys.version.split()[0]}", flush=True)

try:
    import torch

    print(f"torch {torch.__version__} cuda {torch.version.cuda}", flush=True)
    if has_gpu and torch.cuda.is_available():
        n, iters = 8192, 30
        a = torch.randn(n, n, device="cuda", dtype=torch.bfloat16)
        b = torch.randn(n, n, device="cuda", dtype=torch.bfloat16)
        for _ in range(3):
            a @ b
        torch.cuda.synchronize()
        t = time.time()
        for _ in range(iters):
            a @ b
        torch.cuda.synchronize()
        dt = time.time() - t
        print(f"bf16 matmul {n}x{n}: {2 * n**3 * iters / dt / 1e12:.1f} TFLOPS", flush=True)
        del a, b
        torch.cuda.empty_cache()
        free, total = torch.cuda.mem_get_info()
        print(f"cuda free/total: {free / 1e9:.1f} / {total / 1e9:.1f} GB", flush=True)
except ImportError:
    print("没装 torch", flush=True)
print(flush=True)

sh(
    "curl -sL -o /dev/null --max-time 20 "
    "-w 'HF download: %{speed_download} B/s, %{size_download} bytes in %{time_total} s' "
    f"'{HF_TEST_URL}'"
)
