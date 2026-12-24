#!/usr/bin/env bash
# 《烛城》美术工具一键安装（云端临时环境 / Linux x86_64，可重复执行，装过的会跳过）
#
#   bash tools/art/setup.sh
#
# 装什么（版本都钉死，改版本只改这里）：
#   - Blender：PyPI 上的官方 bpy 模块（没有界面，Cycles 用 CPU 渲染）
#       → tools/art/bin/blender-py 脚本.py
#   - Godot：官方 Linux 版，SHA-512 校验；渲染走 xvfb + OpenGL 软件光栅（llvmpipe）
#       → tools/art/bin/godot（已包好 xvfb-run，直接当 godot 用）
#   - Tripo：tools/art/tripo/tripo.py（只用标准库，不用安装）
#
# 下载源只用 PyPI 和 github.com，云端默认网络放行。
set -euo pipefail

BPY_VERSION="5.3.1"
GODOT_VERSION="4.7.2"          # 和 game/project.godot、用户电脑上用的一致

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
  "$VENV/bin/pip" install -q "bpy==$BPY_VERSION" OpenEXR numpy pillow scipy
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

log "版本"
"$BIN/blender-py" -c "import bpy; print('Blender (bpy)', bpy.app.version_string)"
"$BIN/godot" --headless --version 2>/dev/null | tail -1 | sed 's/^/Godot /'
if [ -n "${TRIPO_API_KEY:-}" ]; then echo "Tripo: 已检测到 TRIPO_API_KEY"; else echo "Tripo: 没设置 TRIPO_API_KEY（需要时再配）"; fi
echo "游戏自检：tools/art/bin/godot --headless --path game -- --selftest"
