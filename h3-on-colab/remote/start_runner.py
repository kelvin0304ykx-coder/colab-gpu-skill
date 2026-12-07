# 解开本机传上来的任务包，把输入放进 ComfyUI/input/pack，后台拉起 remote_run.py（已在跑就不重复拉）。
import os, shutil, subprocess, sys, tarfile

if os.path.exists('/content/pack.tar'):
    if os.path.exists('/content/pack'):
        shutil.rmtree('/content/pack')
    with tarfile.open('/content/pack.tar') as t:
        t.extractall('/content', filter='data')
    os.remove('/content/pack.tar')
src, dst = '/content/pack/input/pack', '/content/ComfyUI/input/pack'
os.makedirs(dst, exist_ok=True)
if os.path.isdir(src):
    for f in os.listdir(src):
        shutil.copy2(f'{src}/{f}', f'{dst}/{f}')
print('输入', len(os.listdir(dst)), '个；任务', len(os.listdir('/content/pack/jobs')) - 1, '条', flush=True)
busy = subprocess.run(['pgrep', '-f', 'remote_run.py'], capture_output=True, text=True).stdout.strip()
if busy:
    print('remote_run 已经在跑', busy, flush=True)
else:
    if os.path.exists('/content/out/DONE'):
        os.remove('/content/out/DONE')
    subprocess.Popen([sys.executable, '/content/remote_run.py'], stdout=open('/content/run.log', 'ab'),
                     stderr=subprocess.STDOUT, start_new_session=True)
    print('已在后台拉起 remote_run.py', flush=True)
