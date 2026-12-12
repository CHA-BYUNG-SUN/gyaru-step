# 사용법: python3 scripts/cut.py base.png edited.png out.png [region]
# 기본 몸과 바뀐 그림을 비교해서 바뀐 부분(옷/머리/모자)만 투명 PNG로 오려낸다.
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
base, ed, out = sys.argv[1:4]
A = np.asarray(Image.open(base).convert('RGB')).astype(int)
B = np.asarray(Image.open(ed).convert('RGB')).astype(int)
d = np.abs(A - B).sum(2)
m = d > 70
m = nd.binary_opening(m, iterations=3)          # 선 흔들림(가는 줄) 제거
m = nd.binary_closing(m, iterations=6)          # 구멍 메우기
m = nd.binary_fill_holes(m)
lab, n = nd.label(m)
sizes = nd.sum(m, lab, range(1, n + 1))
keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > 2500])
keep = nd.binary_dilation(keep, iterations=4)   # 외곽선까지 포함
white = (B.min(2) > 245)                         # 흰 배경은 투명
alpha = (keep & ~white).astype(float)
alpha = nd.gaussian_filter(alpha, 0.8)
rgba = np.dstack([B, (alpha * 255).astype(int)]).astype('uint8')
Image.fromarray(rgba, 'RGBA').save(out)
print(out, 'pixels', int(keep.sum()))
