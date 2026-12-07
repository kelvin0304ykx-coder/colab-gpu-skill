# Colab 上下 H3 原版权重（HuggingFace Comfy-Org/MiniMax-H3）到 ComfyUI 的 models 目录。可重复跑，已下好的跳过。
# 用法：colab exec -f download_models.py --env H3_UNET=full|pruned --env H3_TE=bf16|int8 --timeout 0
# full = 66GB 满血 bf16 主模型；pruned = 40GB 剪枝 bf16。文本编码器默认 bf16（51.5GB），int8 是 27GB。全套满血约 124GB，Colab 盘够。
import os, shutil, sys, threading, time
os.environ.setdefault('HF_XET_HIGH_PERFORMANCE', '1')
from huggingface_hub import hf_hub_download  # noqa: E402

REPO = 'Comfy-Org/MiniMax-H3'
M = '/content/ComfyUI/models'
unet = {'full': 'minimax_h3_ref2va_bf16.safetensors', 'pruned': 'minimax_h3_ref2va_pruned_bf16.safetensors'}[os.environ.get('H3_UNET', 'full')]
FILES = [('vae/minimax_h3_audio_vae_fp32.safetensors', 'vae'), ('vae/minimax_h3_video_vae_fp16.safetensors', 'vae'),
         ('text_encoders/qwen3vl_32b_minimax_h3_' + ('int8_convrot' if os.environ.get('H3_TE') == 'int8' else 'bf16') + '.safetensors', 'text_encoders'),
         (f'diffusion_models/{unet}', 'diffusion_models')]
os.system('df -h /content | tail -1')
t0 = time.time()
for path, sub in FILES:
    dst = f'{M}/{sub}/{os.path.basename(path)}'
    if os.path.exists(dst) and os.path.getsize(dst) > 1e8:
        print('已有', dst, round(os.path.getsize(dst) / 1e9, 1), 'GB', flush=True)
        continue
    os.makedirs(f'{M}/{sub}', exist_ok=True)
    done = threading.Event()

    def tick(t1=time.time(), name=os.path.basename(path)):
        while not done.wait(30):
            print(f'  下载中 {name} {round(time.time() - t1)} 秒', flush=True)
    threading.Thread(target=tick, daemon=True).start()
    t1 = time.time()
    got = hf_hub_download(REPO, path, local_dir='/content/hf')
    done.set()
    shutil.move(got, dst)
    gb = os.path.getsize(dst) / 1e9
    print(f'好了 {dst} {gb:.1f} GB {time.time() - t1:.0f} 秒 {gb * 1000 / max(1, time.time() - t1):.0f} MB/s', flush=True)
print('全部下完', round(time.time() - t0), '秒', flush=True)
print('DOWNLOAD_DONE', round(time.time() - t0), flush=True)
os.system('df -h /content | tail -1')
