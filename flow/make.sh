#!/bin/zsh
set -eu
cd "$(dirname "$0")"
node build.cjs
node test.cjs
out=build
staging=$(mktemp -d "$out/.build.XXXXXXXX")
trap 'rm -rf "$staging"' EXIT
meterTest="$staging/beat"
nativeTest="$staging/sequence"
xcrun clang -fobjc-arc -mmacosx-version-min=13 -Wall -Wextra -Wno-unused-parameter -framework Foundation test_native.m -o "$nativeTest"
"$nativeTest"
if [[ -f test_auto_lyrics.m ]]; then
  xcrun clang -fobjc-arc -mmacosx-version-min=13 -Wall -Wextra -Wno-unused-parameter -framework Foundation test_auto_lyrics.m -o "$staging/auto"
  "$staging/auto"
fi
xcrun clang -fobjc-arc -mmacosx-version-min=13 -Wall -Wextra -Wno-unused-parameter -framework Foundation test_lrclib.m -o "$staging/lyrics"
"$staging/lyrics"
xcrun clang test_bass.c -o "$meterTest"
"$meterTest"
dst="$staging/Flow.app"
mkdir -p "$dst/Contents/MacOS" "$dst/Contents/Resources"
cp Info.plist "$dst/Contents/"
cp native.html "$dst/Contents/Resources/index.html"
xcrun clang -fobjc-arc -mmacosx-version-min=13 -Wall -Wextra -Wno-unused-parameter -Os -framework CoreText -framework AppKit -framework WebKit -framework ScriptingBridge -framework ImageIO -framework CoreGraphics -framework CoreAudio -framework UniformTypeIdentifiers Flow.m Pulse.m -o "$dst/Contents/MacOS/Flow"
codesign --force --sign - "$dst"
codesign --verify --strict --verbose=2 "$dst"

cmp native.html "$dst/Contents/Resources/index.html"
if [[ "${1:-}" == "--check" ]]; then exit 0; fi
if pgrep -x -u "$(id -u)" Flow >/dev/null; then
  print -u2 'Flow 正在运行，本次只检查构建，未替换应用。'
  exit 2
elif [[ $? -ne 1 && "${1:-}" != "--verified-idle" ]]; then
  print -u2 '无法自动判断 Flow 是否在运行。请在确认窗口和进程均已退出后使用 --verified-idle。'
  exit 2
fi
# Swap complete signed bundles instead of editing the existing executable.
if [[ -e "$out/Flow.app" ]]; then
  cat > "$staging/swap.c" <<'C'
#include <stdio.h>
#include <sys/attr.h>
int main(int argc,char **argv) {
    if(argc!=3)return 2;
    if(renamex_np(argv[1],argv[2],RENAME_SWAP)==0)return 0;
    perror("swap");return 1;
}
C
  xcrun clang "$staging/swap.c" -o "$staging/swap"
  "$staging/swap" "$dst" "$out/Flow.app"
else
  mv "$dst" "$out/Flow.app"
fi
