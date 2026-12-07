# 看 Colab 上的进度：哪些任务出完了（和输出文件名）、最近的日志、远端还在不在跑。第一行是给 run.py 读的 JSON。
import glob, json, os, subprocess
out = '/content/out'
done = {}
for f in sorted(glob.glob(f'{out}/*.json')):
    done[os.path.basename(f)[:-5]] = json.load(open(f))
log = [json.loads(l) for l in open(f'{out}/log.jsonl')] if os.path.exists(f'{out}/log.jsonl') else []
running = bool(subprocess.run(['pgrep', '-f', 'remote_run.py'], capture_output=True, text=True).stdout.strip())
print(json.dumps({'done': done, 'log': log[-30:], 'running': running, 'all_done': os.path.exists(f'{out}/DONE')}, ensure_ascii=True))
os.system("tail -n 3 /content/run.log 2>/dev/null; nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader 2>/dev/null")
