# Colab 上逐条跑任务包：读 /content/pack/jobs/_order.json，依次提交给 Colab 上的 ComfyUI，
# 出完把输出文件复制到 /content/out/，文件名记在 /content/out/<任务>.json，用时记在 /content/out/log.jsonl。
# 已经出完的跳过。由 start_runner.py 在后台拉起，不占 exec（colab exec 偶尔连上就不回，长任务不能靠它等）。
import json, os, shutil, time, urllib.request

API = 'http://127.0.0.1:8188'
OUT = '/content/out'
os.makedirs(OUT, exist_ok=True)


def api(path, data=None, timeout=60):
    req = urllib.request.Request(API + path, data=None if data is None else json.dumps(data).encode(),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        return json.loads(raw) if raw.strip() else {}


def note(rec):
    with open(f'{OUT}/log.jsonl', 'a') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')


for clip in json.load(open('/content/pack/jobs/_order.json')):
    if os.path.exists(f'{OUT}/{clip}.json'):
        continue
    job = json.load(open(f'/content/pack/jobs/{clip}.json'))
    t0 = time.time()
    res = api('/prompt', {'prompt': job['prompt'], 'client_id': 'colab-h3'})
    if res.get('node_errors'):
        print('节点错误', clip, json.dumps(res['node_errors'])[:2000], flush=True)
        note({'clip': clip, 'error': 'node_errors', 'detail': json.dumps(res['node_errors'])[:1500]}); continue
    pid = res['prompt_id']
    while True:
        time.sleep(5)
        h = api('/history/' + pid).get(pid)
        if not h:
            continue
        st = h.get('status', {})
        if st.get('status_str') == 'error':
            note({'clip': clip, 'error': json.dumps(st.get('messages', st))[-2000:]})
            print('出错', clip, flush=True); break
        if st.get('completed'):
            files = []
            for o in h.get('outputs', {}).values():
                for key in ('videos', 'gifs', 'images', 'audio'):
                    for item in o.get(key, []):
                        if item.get('type') != 'output':
                            continue
                        src = os.path.join('/content/ComfyUI/output', item.get('subfolder', ''), item['filename'])
                        name = f'{clip}_{len(files)}{os.path.splitext(item["filename"])[1]}' if files else f'{clip}{os.path.splitext(item["filename"])[1]}'
                        shutil.copy2(src, f'{OUT}/{name}'); files.append(name)
            json.dump(files, open(f'{OUT}/{clip}.json', 'w'))
            sec = round(time.time() - t0, 1)
            note({'clip': clip, 'seconds': sec, 'files': files})
            print('好了', clip, sec, '秒', files, flush=True); break
print('全部跑完', flush=True)
open(f'{OUT}/DONE', 'w').write(str(time.time()))
