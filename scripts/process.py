# 생성된 그림(assets/gen)에서 바뀐 부분만 오려 assets/layers/<cat>/<id>.webp 와 manifest.json 을 만든다.
import json, os, sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
S = 0.5  # 1024x1536 -> 512x768
items = json.load(open('scripts/items.json'))
def load(p): return np.asarray(Image.open(p).convert('RGB')).astype(int)
REF = {'mannequin': load('assets/raw/mannequin.png'), 'base': load('assets/raw/base.png')}
def greenish(B): return (B[..., 1] > 170) & (B[..., 0] < 150) & (B[..., 2] < 150)
def cut(A, B, cat):
    d = np.abs(A - B).sum(2)
    face = cat in ('makeup', 'eyes', 'lips')
    m = d > (45 if face else 70)
    m = nd.binary_opening(m, iterations=2 if face else 3)
    m = nd.binary_closing(m, iterations=6)
    m = nd.binary_fill_holes(m)
    lab, n = nd.label(m)
    if n:
        sizes = nd.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > (300 if face else 2500)])
    if face:  # 얼굴 범위 밖 잡음 제거
        z = np.zeros_like(m); z[330:800, 250:780] = True; m &= z
    m = nd.binary_dilation(m, iterations=4)
    m &= ~(B.min(2) > 246)          # 흰 배경
    m &= ~greenish(B)               # 초록 크로마
    a = nd.gaussian_filter(m.astype(float), .7)
    return a
man = {}
if os.path.exists('assets/layers/manifest.json'):
    man = json.load(open('assets/layers/manifest.json'))
only = sys.argv[1:]
for r in items:
    src = f"assets/gen/{r['cat']}/{r['id']}.png"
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
    out = f"assets/layers/{r['cat']}/{r['id']}.webp"; os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, quality=86, method=6)
    man.setdefault(r['cat'], {})[r['id']] = {'ko': r['ko'], 'x': round(x0 * S), 'y': round(y0 * S)}
    print('ok', out, im.size)
# 기본 몸: 초록 모자 -> 투명, 초록 옷 -> 피부색
M = REF['mannequin'].copy()
g = greenish(M) | (nd.binary_dilation(greenish(M), iterations=2) & (np.abs(M[...,1]-M[...,0]) > 40))
alpha = ~(M.min(2) > 246)
cap = g.copy(); cap[:620] = cap[:620]; cap[620:] = False   # 머리 쪽 초록 = 모자
clothes = g & ~cap
M[clothes] = [255, 226, 210]
alpha &= ~cap
alpha = nd.binary_fill_holes(alpha) & ~cap
base = np.dstack([M, alpha * 255]).astype('uint8')
im = Image.fromarray(base).resize((512, 768), Image.LANCZOS)
os.makedirs('assets/layers', exist_ok=True); im.save('assets/layers/body.webp', quality=88, method=6)
json.dump(man, open('assets/layers/manifest.json', 'w'), ensure_ascii=False, indent=0)
print('manifest', {k: len(v) for k, v in man.items()})
