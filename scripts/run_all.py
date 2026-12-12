# items.json 그림을 3장씩 동시에 만든다. 이미 있는 파일은 건너뛴다.
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
items = json.load(open('scripts/items.json'))
args = sys.argv[1:]
J = '--jump' in args  # 옆모습 점프 자세 버전
cats = [a for a in args if a != '--jump']
todo = []
for r in items:
    if cats and r['cat'] not in cats: continue
    if J and r['cat'] not in ('outfit', 'hair', 'hat', 'shoes'): continue
    out = f"assets/gen/{'j_' if J else ''}{r['cat']}/{r['id']}.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out): continue
    ref = f"assets/raw/{'j' if J else ''}{'mannequin' if r['ref'] == 'mannequin' else 'base'}.png"
    todo.append((out, r['prompt'], ref))
def run(t):
    out, p, ref = t
    res = subprocess.run(['scripts/gen.sh', out, p, ref], capture_output=True, text=True)
    print(res.stdout.strip(), flush=True)
with ThreadPoolExecutor(3) as ex:
    list(ex.map(run, todo))
print('ALLDONE', flush=True)
