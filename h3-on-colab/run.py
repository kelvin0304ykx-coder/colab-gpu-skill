"""一条命令在 Colab 上跑 MiniMax H3 满血版：排卡 → 装 ComfyUI 和 H3 节点 → 下满血权重 → 传任务包 →
远端逐条出片 → 下载回本机 → 到单元上限就停 → 释放运行时并核对。不管中途出什么事，最后都会释放并核对。

用法：
  python run.py --pack pack --out out --gpus A100H,G4 --cap 10
  python run.py --pack examples/smoke_pack --out out_smoke --gpus T4 --cap 0.5 --dry-run   # 冒烟测试：不下模型、不查显存

参数：
  --pack DIR       任务包（make_pack.py 生成）：DIR/jobs/*.json、DIR/jobs/_order.json、DIR/input/pack/*
  --out DIR        出片和日志放哪（默认 out）
  --gpus LIST      轮流排的卡，逗号分隔：A100H（A100 80GB 高内存）、A100（40GB）、G4、L4、T4。默认 A100H
  --hours H        最多排几小时卡（默认 2）
  --every SEC      每轮排卡之间隔几秒（默认 300；每次 503 本身还要等三分多钟）
  --cap UNITS      这次最多花几个单元（含开机、下模型），超过就停下释放。必填
  --unet full|pruned    主模型：full=66GB 满血 bf16（默认），pruned=40GB 剪枝 bf16
  --te bf16|int8        文本编码器：bf16=51.5GB（默认），int8=27GB
  --min-vram GB    开到卡后显存低于这个数就放掉（默认 70，满血版要 80GB 卡）
  --session NAME   运行时名字（默认 h3run）
  --dry-run        冒烟测试：跳过显存检查和下模型，只验证装环境、传包、出片、下载、释放这条链路
花钱的事先跟用户说清卡型、时长和上限再跑；换卡型也先问。
"""
import json, os, re, signal, subprocess, sys, tarfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REMOTE = HERE / 'remote'
WRAPPER = HERE.parent / 'skills' / 'google-colab' / 'scripts' / 'colab.ps1'
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
if '--cap' not in sys.argv or '--pack' not in sys.argv:
    sys.exit(__doc__)
PACK, OUT = Path(arg('--pack')).resolve(), Path(arg('--out', 'out')).resolve()
GPUS = arg('--gpus', 'A100H').split(',')
HOURS, EVERY, CAP = float(arg('--hours', '2')), int(arg('--every', '300')), float(arg('--cap'))
UNET, TE, MIN_VRAM = arg('--unet', 'full'), arg('--te', 'bf16'), float(arg('--min-vram', '70'))
S, DRY = arg('--session', 'h3run'), '--dry-run' in sys.argv
OUT.mkdir(parents=True, exist_ok=True)
LOG = OUT / 'run_log.txt'


def log(*a):
    line = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a)
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def colab(*args, timeout=300):
    """调官方 colab 命令行。Windows 走 WSL 包装脚本。超时就连子进程一起杀掉（只杀外层的话，底下的 wsl 会把管道卡住）。"""
    if os.name == 'nt':
        cmd = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(WRAPPER), *map(str, args)]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    else:
        p = subprocess.Popen(['colab', *map(str, args)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
        return p.returncode, out or ''
    except subprocess.TimeoutExpired:
        if os.name == 'nt':
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        return 124, f'colab {args[0]} 超过 {timeout} 秒没回，已结束这次调用（远端可能还在跑）'


def balance():
    m = re.search(r'Current balance:\s*([\d.]+)', colab('usage')[1])
    return float(m.group(1)) if m else None


def exec_file(path, timeout, *extra):
    return colab('exec', '-s', S, '-f', path, '--timeout', '0', *extra, timeout=timeout)


start = balance()
if start is None:
    sys.exit('读不到余额：先确认 colab 命令行能用、已经登录（colab usage）')
order = json.loads((PACK / 'jobs' / '_order.json').read_text(encoding='utf-8'))
log('开始', '卡', GPUS, '余额', start, '上限', CAP, '单元', '任务', len(order), '条', '模型', UNET, TE, '冒烟测试' if DRY else '')

# 1. 排卡
tries = [('A100', ['--high-mem']) if g == 'A100H' else (g, []) for g in GPUS]
t0, n, opened = time.time(), 0, None
while time.time() - t0 < HOURS * 3600 and not opened:
    for gpu, extra in tries:
        n += 1
        code, out = colab('new', '-s', S, '--gpu', gpu, *extra, timeout=600)
        if code == 0 and 'READY' in out:
            opened = (gpu, extra); log('开到', gpu, *extra, f'第 {n} 次'); break
        last = out.strip().splitlines()[-1][:160] if out.strip() else code
        log(f'第 {n} 次没开到', gpu, *extra, last)
    if not opened:
        time.sleep(EVERY)
if not opened:
    log('排不到，退出（没开机，不花单元）'); sys.exit(2)

got = set()
try:
    # 2. 装环境
    code, out = exec_file(REMOTE / 'setup_comfy.py', 1800)
    log('装环境', code, out.strip()[-600:].replace('\n', ' | '))
    if 'NODES_OK' not in out:
        raise SystemExit('装环境没过')
    vram = [float(x) for x in re.findall(r"cudaMallocAsync', ([\d.]+)\)", out)]
    if not DRY and (not vram or vram[0] < MIN_VRAM):
        raise SystemExit(f'显存 {vram} GB 不够 {MIN_VRAM} GB，放掉')
    # 3. 下权重
    if not DRY:
        code, out = exec_file(REMOTE / 'download_models.py', 3600, '--env', f'H3_UNET={UNET}', '--env', f'H3_TE={TE}')
        log('下模型', code, out.strip()[-600:].replace('\n', ' | '))
        if 'DOWNLOAD_DONE' not in out:
            raise SystemExit('下模型没成功')
    # 4. 传包、拉起远端逐条跑
    tar = OUT / 'pack.tar'
    with tarfile.open(tar, 'w') as t:
        t.add(PACK, arcname='pack')
    for f, dst in ((tar, '/content/pack.tar'), (REMOTE / 'remote_run.py', '/content/remote_run.py')):
        code, out = colab('upload', '-s', S, f, dst, timeout=1800)
        if code:
            raise SystemExit(f'上传失败 {f.name}: {out[-300:]}')
    code, out = exec_file(REMOTE / 'start_runner.py', 300)
    log('拉起', out.strip()[-300:].replace('\n', ' | '))
    # 5. 查进度、下载、看花费
    while True:
        time.sleep(90)
        code, out = exec_file(REMOTE / 'status.py', 300)
        line = next((l for l in out.splitlines() if l.startswith('{')), None)
        if not line:
            log('没读到进度', out[-200:].replace('\n', ' | ')); continue
        st = json.loads(line)
        for clip, files in st['done'].items():
            if clip in got:
                continue
            for f in files:
                colab('download', '-s', S, f'/content/out/{f}', OUT / f, timeout=1800)
            got.add(clip)
            sec = next((x.get('seconds') for x in st['log'] if x.get('clip') == clip), None)
            log('下载', clip, files, f'{sec} 秒' if sec else '', f'{len(got)}/{len(order)}')
        for e in [x for x in st['log'] if x.get('error')][-1:]:
            log('远端报错', json.dumps(e, ensure_ascii=False)[:500])
        b = balance()
        spent = start - (b if b is not None else start)
        log(f'进度 {len(got)}/{len(order)}，已花 {spent:.2f} 单元，远端在跑={st["running"]}')
        if spent > CAP:
            log('超过上限，停'); break
        if st['all_done'] or (not st['running'] and len(got) >= len(order)):
            log('全部出完'); break
        if not st['running']:
            log('远端没在跑、也没出完，停下等人看'); break
finally:
    # 6. 释放并核对
    log('释放', colab('stop', '-s', S)[1].strip()[-200:])
    log('核对 sessions', colab('sessions')[1].strip()[-200:])
    log('核对 usage', colab('usage')[1].strip().replace('\n', ' | ')[-200:])
    end = balance()
    log('结束，余额', end, '这次花', round(start - (end if end is not None else start), 2), '单元，出了', len(got), '条')
