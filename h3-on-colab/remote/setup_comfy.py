# Colab 开机脚本：装固定版本的 ComfyUI（0.46.2，commit 10cdd126）和 H3 节点（MultiRef 361624fb、TimelineDirector 050226d3），
# 后台起服务，核对 H3 工作流要用的节点都在。不下模型。用 colab exec -f 跑，可重复跑。
# 版本是 2026-12 实测能跑的组合；想换新版本就改下面三个 commit，改完先用 T4 冒烟测一遍（run.py --dry-run）。
import json, os, subprocess, sys, time, urllib.request

COMFY = '/content/ComfyUI'
COMFY_SHA = '10cdd12609eb17e8a90f2a2dd811b1c82f6107e7'
MULTIREF = ('https://github.com/seitanism/ComfyUI-H3-Motion-Context-MultiRef.git', '361624fb406b63eb6694442eac6c895fc1533a70')
# 锁音频节点 MiniMaxH3LockAudioLatent 来自它
TIMELINE = ('https://github.com/Songssx/ComfyUI-MiniMaxH3-TimelineDirector', '050226d37d25e20d878b47bdf92c8f912afccdaa')


def sh(cmd, cwd=None):
    print('$', cmd if isinstance(cmd, str) else ' '.join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True, shell=isinstance(cmd, str))


def checkout(url, sha, path):
    if not os.path.isdir(os.path.join(path, '.git')):
        os.makedirs(path, exist_ok=True)
        sh(['git', 'init', '-q'], cwd=path)
        sh(['git', 'remote', 'add', 'origin', url], cwd=path)
    sh(['git', 'fetch', '-q', '--depth', '1', 'origin', sha], cwd=path)
    sh(['git', 'checkout', '-q', 'FETCH_HEAD'], cwd=path)


t0 = time.time()
print('python', sys.version.split()[0], flush=True)
import torch  # noqa: E402
print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '-', flush=True)
checkout('https://github.com/comfyanonymous/ComfyUI.git', COMFY_SHA, COMFY)
checkout(MULTIREF[0], MULTIREF[1], f'{COMFY}/custom_nodes/ComfyUI-H3-Motion-Context-MultiRef')
checkout(TIMELINE[0], TIMELINE[1], f'{COMFY}/custom_nodes/ComfyUI-MiniMaxH3-TimelineDirector')
# torch 系列用镜像自带的，不让 pip 动
reqs = [l.strip() for l in open(f'{COMFY}/requirements.txt') if l.strip() and not l.startswith('#')]
reqs = [r for r in reqs if not r.split('=')[0].split('>')[0].split('<')[0].strip() in ('torch', 'torchvision', 'torchaudio')]
open('/content/req_nontorch.txt', 'w').write('\n'.join(reqs))
sh([sys.executable, '-m', 'pip', 'install', '-q', '-r', '/content/req_nontorch.txt'])
sh([sys.executable, '-m', 'pip', 'install', '-q', 'huggingface_hub[hf_xet]'])
print('装完', round(time.time() - t0), '秒', flush=True)


def api(path, timeout=10):
    with urllib.request.urlopen('http://127.0.0.1:8188' + path, timeout=timeout) as r:
        return json.loads(r.read())


try:
    api('/system_stats')
    print('服务已经在跑', flush=True)
except Exception:
    log = open('/content/comfy.log', 'ab')
    subprocess.Popen([sys.executable, 'main.py', '--listen', '127.0.0.1', '--port', '8188', '--disable-auto-launch'],
                     cwd=COMFY, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    for i in range(180):
        time.sleep(2)
        try:
            api('/system_stats'); break
        except Exception:
            if i % 10 == 0:
                print('等服务起来…', i * 2, '秒', flush=True)
    else:
        print(open('/content/comfy.log', errors='replace').read()[-3000:])
        raise SystemExit('ComfyUI 没起来')
stats = api('/system_stats')
print('ComfyUI', stats['system'].get('comfyui_version'), [(d['name'], round(d['vram_total'] / 2**30, 1)) for d in stats['devices']], flush=True)
need = ['UNETLoader', 'CLIPLoader', 'VAELoader', 'LoadImage', 'ImageScale', 'LoadAudio', 'VAEEncodeAudio', 'RandomNoise',
        'KSamplerSelect', 'BasicScheduler', 'BasicGuider', 'SamplerCustomAdvanced', 'VAEDecode', 'CreateVideo', 'SaveVideo',
        'MiniMaxH3ReferenceToVideo', 'MiniMaxH3LockAudioLatent', 'LTXVSeparateAVLatent', 'MiniMaxH3MotionContext']
missing = []
for k in need:
    info = api('/object_info/' + k)
    if k not in info:
        missing.append(k)
    elif k in ('MiniMaxH3MotionContext', 'MiniMaxH3LockAudioLatent'):
        print(k, '来自', info[k].get('python_module'), flush=True)
print('缺节点：', missing or '无', flush=True)
print('NODES_OK' if not missing else 'NODES_MISSING ' + ' '.join(missing), flush=True)
tail = open('/content/comfy.log', errors='replace').read()
bad = [l for l in tail.splitlines() if 'IMPORT FAILED' in l or 'Traceback' in l]
print('导入失败的行：', bad[:10] or '无', flush=True)
os.system('df -h /content | tail -1; free -g | head -2; nproc')
print('总用时', round(time.time() - t0), '秒', flush=True)
