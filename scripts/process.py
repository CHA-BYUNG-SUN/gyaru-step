# 생성된 그림(assets/gen)에서 바뀐 부분만 오려 assets/layers/<cat>/<id>.webp 와 manifest.json 을 만든다.
import json, os, sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
S = 0.5  # 1024x1536 -> 512x768
items = json.load(open('scripts/items.json'))
def load(p): return np.asarray(Image.open(p).convert('RGB')).astype(int)
J = '--jump' in sys.argv  # 옆모습 점프 자세
P = 'j' if J else ''
REF = {'mannequin': load(f'assets/raw/{P}mannequin.png'), 'base': load(f'assets/raw/{P}base.png')}
def greenish(B): return (B[..., 1] > 170) & (B[..., 0] < 150) & (B[..., 2] < 150)
def cut(A, B, cat):
    d = np.abs(A - B).sum(2)
    face = cat in ('makeup', 'eyes', 'lips')
    acc = cat == 'acc'; soft = cat in ('shoes', 'hat')
    m = d > (45 if face else 55 if acc else 32 if soft else 70)
    if cat == 'shoes': m[:(1080 if J else 1050)] = False
    if cat == 'hat':
        if J: m[620:] = False; m[300:600, 560:830] = False
        else: m[720:] = False; m[360:720, 290:735] = False
    m = nd.binary_opening(m, iterations=(3 if cat == 'hat' else 1) if soft else 2 if face else 3)
    m = nd.binary_closing(m, iterations=10 if soft else 6)
    m = nd.binary_fill_holes(m)
    lab, n = nd.label(m)
    if n:
        sizes = nd.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > (300 if face else 500 if acc else 900 if soft else 2500)])
    if face:  # 얼굴 범위 밖 잡음 제거
        z = np.zeros_like(m); z[330:800, 250:780] = True; m &= z
    m = nd.binary_dilation(m, iterations=4)
    wb = B.min(2) > 246; lab2, _ = nd.label(wb)   # 테두리에 닿은 흰색만 배경
    edge = np.unique(np.concatenate([lab2[0], lab2[-1], lab2[:, 0], lab2[:, -1]])); edge = edge[edge > 0]
    m &= ~np.isin(lab2, edge)
    m &= ~greenish(B)               # 초록 크로마
    a = nd.gaussian_filter(m.astype(float), .7)
    return a
man = {}
if os.path.exists('assets/layers/manifest.json'):
    man = json.load(open('assets/layers/manifest.json'))
only = [a for a in sys.argv[1:] if a != '--jump']
for r in items:
    if J and r['cat'] not in ('outfit', 'hair', 'hat', 'shoes'): continue
    src = f"assets/gen/{P and 'j_'}{r['cat']}/{r['id']}.png"
    if not os.path.exists(src) or (only and r['cat'] not in only): continue
    if r['cat'] == 'pose':
        im = Image.open(src).convert('RGB'); im = im.resize((int(im.width*S), int(im.height*S)), Image.LANCZOS)
        os.makedirs('assets/poses', exist_ok=True); im.save(f"assets/poses/{r['id']}.webp", quality=82)
        continue
    B = load(src); A = REF[r['ref']]
    a = cut(A, B, r['cat'])
    ys, xs = np.where(a > .02)
    if len(xs) == 0: print('EMPTY', src); continue
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    rgba = np.dstack([B, (a * 255).round()]).astype('uint8')[y0:y1, x0:x1]
    im = Image.fromarray(rgba)
    im = im.resize((max(1, int(im.width * S)), max(1, int(im.height * S))), Image.LANCZOS)
    out = f"assets/layers/{P and 'j_'}{r['cat']}/{r['id']}.webp"; os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, quality=86, method=6)
    man.setdefault((P and 'j_') + r['cat'], {})[r['id']] = {'ko': r['ko'], 'x': round(x0 * S), 'y': round(y0 * S)}
    print('ok', out, im.size)
# 기본 몸: 초록 모자 -> 투명, 초록 옷 -> 피부색
M = REF['mannequin'].copy()
g = greenish(M) | (nd.binary_dilation(greenish(M), iterations=2) & (np.abs(M[...,1]-M[...,0]) > 40))
alpha = ~(M.min(2) > 246)
cap = g.copy(); cap[(590 if J else 620):] = False   # 머리 쪽 초록 = 모자
clothes = g & ~cap
M[clothes] = [255, 226, 210]
alpha &= ~cap
# 모자 테두리 선 지우기: 모자 주변 띠 안의 어두운 선/초록 기운 픽셀 제거 (피부는 남김)
band = nd.binary_dilation(cap, iterations=10) & ~cap
dark = (M.min(2) < 200) | (np.abs(M[..., 1].astype(int) - M[..., 0]) > 30)
skinish = (M[..., 0] > 215) & (M[..., 1] > 165) & (M[..., 2] > 140) & (M[..., 0].astype(int) - M[..., 2] > 22) & (M.min(2) < 236)
alpha = nd.binary_fill_holes(alpha) & ~cap
alpha &= ~(band & ~skinish)
base = np.dstack([M, alpha * 255]).astype('uint8')
im = Image.fromarray(base).resize((512, 768), Image.LANCZOS)
os.makedirs('assets/layers', exist_ok=True); im.save(f'assets/layers/{P and "j_"}body.webp', quality=88, method=6)
json.dump(man, open('assets/layers/manifest.json', 'w'), ensure_ascii=False, indent=0)
print('manifest', {k: len(v) for k, v in man.items()})
