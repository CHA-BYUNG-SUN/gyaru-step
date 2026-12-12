#!/bin/zsh
# 사용법: scripts/gen.sh <출력파일(assets/raw/..png)> "<그림 설명>" [참고그림]
# Codex CLI(ChatGPT 로그인)의 그림 생성 기능으로 그림 1장을 만든다.
cd "$(dirname "$0")/.."
OUT="$1"; DESC="$2"; REF="$3"
PROMPT="Use your image generation tool to create exactly ONE image, then copy the resulting PNG file to ./$OUT and print its path. Do nothing else."
if [ -n "$REF" ]; then
  PROMPT="$PROMPT The attached image is the reference character. Edit it: keep the exact same character, same pose, same size, same position and framing, same art style and line weight, same pure white background. $DESC"
  codex exec --skip-git-repo-check -C "$PWD" --sandbox workspace-write "$PROMPT" -i "$REF" </dev/null >/dev/null 2>&1
else
  codex exec --skip-git-repo-check -C "$PWD" --sandbox workspace-write "$PROMPT $DESC" >/dev/null 2>&1
fi
[ -f "$OUT" ] && echo "ok $OUT" || echo "FAIL $OUT"
