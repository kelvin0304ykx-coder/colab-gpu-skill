"""把 ComfyUI 的 API 格式工作流（界面里“导出（API）”存下来的 JSON）和它要的输入文件，打成 run.py 用的任务包。
可以多次运行往同一个包里追加任务，出片顺序按追加顺序。

用法：
  python make_pack.py --workflow examples/h3_s09_api.json --name s09 --inputs examples/s09_first.png examples/silence_107.wav
  python make_pack.py --workflow examples/smoke_api.json --name smoke --inputs examples/smoke.png --pack examples/smoke_pack
参数：
  --pack DIR      包目录（默认 pack）
  --name NAME     任务名，也是输出文件名
  --inputs ...    工作流里 LoadImage / LoadAudio 用到的文件；按文件名对上，改成包里的路径
  --unet NAME     可选：把 UNETLoader 的模型换成这个文件名（如 minimax_h3_ref2va_pruned_bf16.safetensors）
  --te NAME       可选：把 CLIPLoader 的文本编码器换成这个文件名
"""
import json, shutil, sys
from pathlib import Path

arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
if '--workflow' not in sys.argv or '--name' not in sys.argv:
    sys.exit(__doc__)
pack, name = Path(arg('--pack', 'pack')), arg('--name')
inputs = []
if '--inputs' in sys.argv:
    for a in sys.argv[sys.argv.index('--inputs') + 1:]:
        if a.startswith('--'):
            break
        inputs.append(Path(a))
g = json.loads(Path(arg('--workflow')).read_text(encoding='utf-8'))
g = g.get('prompt', g)
(pack / 'jobs').mkdir(parents=True, exist_ok=True)
(pack / 'input' / 'pack').mkdir(parents=True, exist_ok=True)
by_name = {p.name: p for p in inputs}
used = set()
for nid, node in g.items():
    ct, i = node.get('class_type'), node.get('inputs', {})
    for key in ('image', 'audio', 'video'):
        if ct in ('LoadImage', 'LoadAudio', 'LoadVideo') and isinstance(i.get(key), str):
            base = Path(i[key]).name
            if base not in by_name:
                sys.exit(f'节点 {nid}（{ct}）要 {i[key]}，--inputs 里没有同名文件')
            shutil.copy2(by_name[base], pack / 'input' / 'pack' / base)
            i[key] = f'pack/{base}'; used.add(base)
    if ct in ('SaveVideo', 'SaveImage', 'SaveAudio', 'SaveAnimatedWEBP', 'VHS_VideoCombine') and 'filename_prefix' in i:
        i['filename_prefix'] = f'pack/{name}'
    if ct == 'UNETLoader' and arg('--unet'):
        i['unet_name'] = arg('--unet')
    if ct == 'CLIPLoader' and arg('--te'):
        i['clip_name'] = arg('--te')
unused = set(by_name) - used
if unused:
    print('提醒：这些输入工作流里没用到', sorted(unused))
(pack / 'jobs' / f'{name}.json').write_text(json.dumps({'clip': name, 'prompt': g}, ensure_ascii=False, indent=1), encoding='utf-8')
order_f = pack / 'jobs' / '_order.json'
order = json.loads(order_f.read_text()) if order_f.exists() else []
if name not in order:
    order.append(name)
order_f.write_text(json.dumps(order))
print('写好', pack / 'jobs' / f'{name}.json', '包里现在', len(order), '条：', order)
