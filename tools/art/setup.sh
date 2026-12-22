#!/usr/bin/env bash
# 《烛城》美术工具链一键安装（云端临时环境 / Linux x86_64，可重复执行）
#
#   bash tools/art/setup.sh          # 安装 + 冒烟测试
#   bash tools/art/setup.sh --no-test
#
# 装什么（版本都钉死，改版本只改这里）：
#   - Blender：PyPI 上的官方 bpy 模块（无界面 Blender，Cycles CPU 渲染）
#       → tools/art/.venv/bin/python 脚本.py
#   - Godot：官方 Linux 版，SHA-512 校验；渲染走 xvfb + OpenGL 软件光栅（llvmpipe）
#       → tools/art/bin/godot（已包好 xvfb-run，直接当 godot 用）
#   - Sculta（原名 Forma）：npm 包，WASM 版，含 MCP 服务器
#       → tools/art/bin/sculta
#   - Tripo3D：tools/art/tripo/tripo.py（只用标准库，不用安装）
#
# 下载源只用 PyPI / github.com / npm，云端默认网络放行这些域名。
set -euo pipefail

BPY_VERSION="5.3.1"
GODOT_VERSION="4.6.3"          # docs/08 第 7.3 节约定 Godot 4.6
SCULTA_VERSION="0.4.7"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CACHE="${TAPER_TOOLS_CACHE:-$HOME/.cache/taper-tools}"
VENV="$HERE/.venv"
BIN="$HERE/bin"
mkdir -p "$CACHE" "$BIN"

log() { printf '\n\033[1;33m[taper-tools]\033[0m %s\n' "$*"; }

# ---------- 系统依赖：xvfb + Mesa（Godot 无显卡渲染用） ----------
need_apt=()
command -v xvfb-run >/dev/null || need_apt+=(xvfb xauth)
[ -e /usr/lib/x86_64-linux-gnu/dri/swrast_dri.so ] || ls /usr/lib/x86_64-linux-gnu/libgallium* >/dev/null 2>&1 || need_apt+=(libgl1-mesa-dri)
command -v unzip >/dev/null || need_apt+=(unzip)
if [ ${#need_apt[@]} -gt 0 ]; then
  log "apt 安装：${need_apt[*]}"
  SUDO=""; [ "$(id -u)" = 0 ] || SUDO="sudo"
  $SUDO apt-get update -qq && $SUDO apt-get install -y -qq "${need_apt[@]}"
fi

# ---------- Blender (bpy) ----------
if ! "$VENV/bin/python" -c "import bpy,sys; sys.exit(bpy.app.version_string!='$BPY_VERSION')" 2>/dev/null; then
  log "安装 bpy $BPY_VERSION（约 400MB）"
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install -q --upgrade pip
  "$VENV/bin/pip" install -q "bpy==$BPY_VERSION"
fi
# 手工建模和出成品用的 Python 包（tools/art/blender/boss2）
"$VENV/bin/python" -c "import scipy,skimage,PIL,fast_simplification,xatlas,numba" 2>/dev/null || "$VENV/bin/pip" install -q scipy scikit-image pillow "fast-simplification==0.2.0" "xatlas==0.0.11" numba
cat > "$BIN/blender-py" <<EOF
#!/usr/bin/env bash
# 用无界面 Blender 跑 Python 脚本：blender-py 脚本.py [参数...]
exec "$VENV/bin/python" "\$@"
EOF
chmod +x "$BIN/blender-py"

# ---------- Godot ----------
GODOT_NAME="Godot_v${GODOT_VERSION}-stable_linux.x86_64"
GODOT_DIR="$CACHE/godot-$GODOT_VERSION"
if [ ! -x "$GODOT_DIR/$GODOT_NAME" ]; then
  log "下载 Godot $GODOT_VERSION"
  url="https://github.com/godotengine/godot/releases/download/${GODOT_VERSION}-stable"
  tmp="$(mktemp -d)"
  curl -fsSL -o "$tmp/$GODOT_NAME.zip" "$url/$GODOT_NAME.zip"
  curl -fsSL -o "$tmp/SHA512-SUMS.txt" "$url/SHA512-SUMS.txt"
  (cd "$tmp" && grep " $GODOT_NAME.zip\$" SHA512-SUMS.txt | sha512sum -c -)
  mkdir -p "$GODOT_DIR"
  unzip -oq "$tmp/$GODOT_NAME.zip" -d "$GODOT_DIR"
  rm -rf "$tmp"
fi
cat > "$BIN/godot" <<EOF
#!/usr/bin/env bash
# 无显卡也能真渲染的 Godot：xvfb 虚拟屏 + OpenGL（Mesa llvmpipe）。
# 纯脚本/导入/导出不需要渲染时，可直接加 --headless。
export ALSA_CONFIG_PATH=/dev/null
if [[ " \$* " == *" --headless "* ]]; then
  exec "$GODOT_DIR/$GODOT_NAME" "\$@"
fi
exec xvfb-run -a -s "-screen 0 1280x720x24" "$GODOT_DIR/$GODOT_NAME" --rendering-driver opengl3 "\$@"
EOF
chmod +x "$BIN/godot"

# ---------- Sculta（原 Forma） ----------
if command -v npm >/dev/null; then
  if [ ! -x "$CACHE/sculta-$SCULTA_VERSION/node_modules/.bin/sculta" ]; then
    log "安装 sculta-3d $SCULTA_VERSION"
    npm install -s --prefix "$CACHE/sculta-$SCULTA_VERSION" "sculta-3d@$SCULTA_VERSION" >/dev/null
  fi
  ln -sf "$CACHE/sculta-$SCULTA_VERSION/node_modules/.bin/sculta" "$BIN/sculta"
  ln -sf "$CACHE/sculta-$SCULTA_VERSION/node_modules/.bin/sculta-mcp" "$BIN/sculta-mcp"
else
  log "没有 npm，跳过 Sculta（可选工具）"
fi

log "版本"
"$BIN/blender-py" -c "import bpy; print('Blender (bpy)', bpy.app.version_string)"
"$BIN/godot" --headless --version 2>/dev/null | tail -1 | sed 's/^/Godot /'
[ -x "$BIN/sculta" ] && "$BIN/sculta" --version || true
if [ -n "${TRIPO_API_KEY:-}" ]; then echo "Tripo3D: 已检测到 TRIPO_API_KEY"; else echo "Tripo3D: 未设置 TRIPO_API_KEY（需要时再配）"; fi

[ "${1:-}" = "--no-test" ] && exit 0

# ---------- 冒烟测试：Blender 建模绑骨渲染 → Godot 低分辨率像素化 ----------
OUT="${TAPER_SMOKE_OUT:-/tmp/taper-smoke}"
rm -rf "$OUT"
log "冒烟测试 1/3：Blender 低模 + 骨骼 + 序列帧 + GLB"
"$BIN/blender-py" "$HERE/blender/smoke_rig_render.py" --out "$OUT" 2>&1 | grep '\[smoke\]'
log "冒烟测试 2/3：Godot 加载 GLB → SubViewport(Nearest) → 截帧"
"$BIN/godot" --path "$HERE/godot/pixel_smoke" -- --glb "$OUT/smoke_figure.glb" --out "$OUT/godot" 2>&1 | grep '\[smoke\]'
ls "$OUT/frames"/*.png "$OUT/godot"/*.png >/dev/null
if [ -x "$BIN/sculta" ]; then
  log "冒烟测试 3/3：Sculta 布尔建模导出 GLB"
  "$BIN/sculta" eval --scene --out "$OUT/sculta_wall.glb" --render "$OUT/sculta_wall.png" "$HERE/sculta/smoke_wall.sculta" | head -1
fi
log "全部通过，产物在 $OUT"
