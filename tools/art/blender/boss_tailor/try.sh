#!/usr/bin/env bash
# 在云端试打裁缝：拼一份工程副本，用假人自检，或者真渲染存图。不碰 game/，也不装到用户电脑。
#
#   try.sh build                                  拼副本：游戏工程 + 烘好的数据 + 试打房间
#   try.sh sync                                   只把这里改过的脚本拷进副本
#   try.sh bot   假人 [几局] [种子] [log pop jiao jia p2 tu]  不开窗口打一遍（假人有哪几种见 game/zz_test/tailor_bot.gd）
#   try.sh shots 目录 招:tick,tick:距离:阶段 …      把某一招的某几格渲出来
#   try.sh cue   目录 哪一段:第几格,第几格 …          把演出的某一段（open cut1 cut2 cut3 crowd fall 或某一招）从头演，在这些格上存图
#   try.sh pian  目录 招 起点米 从 到 隔             把一段动作单独拍成片子（主角不出场，镜头跟着她），一格一张
#   try.sh film  目录 从 到 假人 [种子] [0,3,6,10] [p2 jia]
#                                                 从第几次到第几次换动作（号照 bot … log 印的），换完隔这么多格各存一张
#   try.sh lu    目录 从 到 假人 [种子] [p2 jia]     把第几格到第几格的整个画面一格一张录下来（720p），剪短片用；长的分几段、一段一段录
#   try.sh test                                   游戏原有的几条自检，一起跑
#
# 环境变量：TAILOR_OUT（烘好的数据，见 bake_game.py）、GODOT、PLAY（副本放哪）、
#           SFX=1（带上她的临时声音；用户说先不用出声音，默认不带）、
#           BASE（拿哪份游戏工程当底，不写就是仓库的 game/；要和用户电脑上的一样）
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
BASE="${BASE:-$REPO/game}"
PLAY="${PLAY:-/tmp/taper_play}"
GODOT="${GODOT:-godot}"

sync_scripts() {
  cp "$HERE"/game/boss/tailor/*.gd "$HERE"/game/boss/tailor/*.gdshader "$PLAY/boss/tailor/"
  cp "$HERE"/game/zz_test/*.gd "$PLAY/zz_test/"
  mkdir -p "$PLAY/boss/tailor/stage/art"
  touch "$PLAY/boss/tailor/stage/art/.gdignore"
  cp "$HERE"/game/boss/tailor/stage/*.gd* "$PLAY/boss/tailor/stage/"
  cp "$TAILOR_OUT"/stage/* "$PLAY/boss/tailor/stage/art/"
  cp -r "$TAILOR_OUT"/game/tailor* "$PLAY/boss/tailor/data/"
  (cd "$HERE" && python3 refit_fight.py "$PLAY/boss/tailor/data/tailor.json" >/dev/null)      # 表和旋钮用仓库里现在的，不用重烘
  rm -rf "$PLAY/boss/tailor/data/sfx"                # 她的临时声音默认不放
  [ -z "${SFX:-}" ] || cp -r "$TAILOR_OUT/game/sfx" "$PLAY/boss/tailor/data/"
}

quiet() { grep -v 'Godot Engine\|OpenGL\|V-Sync\|^$' || true; }

headless() { (cd "$PLAY" && timeout 170 "$GODOT" --headless --path . --fixed-fps 60 -- "$@" 2>&1 | quiet); }

screen() {
  (cd "$PLAY" && timeout "${LIMIT:-170}" xvfb-run -a -s "-screen 0 1920x1080x24" "$GODOT" --path . --audio-driver Dummy \
    --rendering-driver opengl3 --fixed-fps 60 -- "$@" 2>&1 | quiet)
}

cmd="${1:-}"
shift || true
case "$cmd" in
  build)
    [ -f "$BASE/feel/body.gd" ] || { echo "$BASE 里没有新手感（feel/），裁缝靠它挨打，换一份底"; exit 1; }
    mkdir -p "$PLAY"
    cp -r "$BASE/." "$PLAY/"
    python3 "$HERE/patch_game.py" "$PLAY" --test
    mkdir -p "$PLAY/boss/tailor/data"
    touch "$PLAY/boss/tailor/data/.gdignore"
    sync_scripts
    (cd "$PLAY" && "$GODOT" --headless --path . --import 2>&1 | quiet | tail -3)
    ;;
  sync) sync_scripts ;;
  bot) headless --tailor "$@" ;;
  shots) mkdir -p "$1"; screen --tailor shots "$@" ;;
  cue) mkdir -p "$1"; screen --tailor cue "$@" ;;
  pian) mkdir -p "$1"; LIMIT=3000 screen --tailor pian "$@" ;;
  film)
    mkdir -p "$1"
    screen --tailor "$4" 1 "${5:-1}" film "$1" "$2" "$3" "${@:6}"
    ;;
  lu)
    mkdir -p "$1"
    LIMIT=3000 screen --tailor "$4" 1 "${5:-1}" lu "$1" "$2" "$3" "${@:6}"
    ;;
  test)
    for t in feeltest locotest selftest skilltest; do      # 一次两条：四条挤在一起会抢处理器，locotest 的慢镜那条按真时间算，会误报
      (cd "$PLAY" && "$GODOT" --headless --path . $([ $t = feeltest ] && echo --fixed-fps 60) -- "--$t" 2>&1 | quiet | grep -v 'ObjectDB\|at: cleanup' | tail -1 | sed "s/^/$t：/") &
      [ $t != locotest ] || wait
    done
    wait
    ;;
  *) sed -n '2,14p' "$0" ;;
esac
