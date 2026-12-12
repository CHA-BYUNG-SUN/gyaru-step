# items.json 그림을 3장씩 동시에 만든다. 이미 있는 파일은 건너뛴다.
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
items = json.load(open('scripts/items.json'))
cats = sys.argv[1:]
todo = []
for r in items:
    if cats and r['cat'] not in cats: continue
    out = f"assets/gen/{r['cat']}/{r['id']}.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out): continue
    ref = 'assets/raw/mannequin.png' if r['ref'] == 'mannequin' else 'assets/raw/base.png'
    todo.append((out, r['prompt'], ref))
def run(t):
    out, p, ref = t
    res = subprocess.run(['scripts/gen.sh', out, p, ref], capture_output=True, text=True)
    print(res.stdout.strip(), flush=True)
with ThreadPoolExecutor(3) as ex:
    list(ex.map(run, todo))
print('ALLDONE', flush=True)
