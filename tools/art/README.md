# 《烛城》美术工具链（3D 转像素管线）

> 动手做任何美术产出前，先按仓库根目录 `CLAUDE.md` 读 `docs/08-美术统一感规范.md`。
> 这里的脚本只是工具，冒烟测试里的分辨率、帧数都是测试值，**不代表**第 8 节 `[待定]` 参数已定。

## 一键安装

```bash
bash tools/art/setup.sh            # 安装 + 冒烟测试（云端约 1 分钟）
bash tools/art/setup.sh --no-test  # 只安装
```

云端环境是临时的，每个新会话先跑一次即可；重复执行会跳过已装好的部分。

| 工具 | 用途 | 装好后怎么调用 |
|---|---|---|
| Blender（PyPI 官方 `bpy` 5.3.1） | 主力：建模、绑骨、渲染序列帧、导出 GLB | `tools/art/bin/blender-py 脚本.py` |
| Godot 4.6.3 | 3D 转像素、游戏本体 | `tools/art/bin/godot --path 工程目录`（自带 xvfb，无显卡可渲染；加 `--headless` 则不渲染） |
| Sculta（原名 Forma）0.4.7 | 可选：用声明式语言快速出建筑/场景粗模（布尔、倒角），有 MCP | `tools/art/bin/sculta eval --scene --out x.glb --render x.png 文件.sculta` |
| Tripo3D API | 文字/图片出粗模、自动绑骨、套预设动画 | `python3 tools/art/tripo/tripo.py --help` |

## 冒烟测试做了什么

1. `blender/smoke_rig_render.py`：几何体小人 → 5 根骨骼自动蒙皮 → 8 帧走路循环 → Cycles CPU 透明底序列帧 + GLB + .blend。
2. `godot/pixel_smoke/`：运行时加载上一步 GLB → 低分辨率 `SubViewport` + 最近邻放大 + 正交侧视 → 逐帧截图存 PNG（对应 08 第 7.2 节的引擎渲染要求）。
3. `sculta/smoke_wall.sculta`：带门洞的墙 + 台阶，布尔运算后导出 GLB。

产物默认在 `/tmp/taper-smoke`。

## Tripo3D

密钥只从环境变量 `TRIPO_API_KEY` 读，**不要贴进聊天或提交进仓库**。在 claude.ai 云端环境设置里配置（环境变量或网络密钥），新会话生效。云端网络还需要放行 `openapi.tripo3d.com`（以及首次下载模型时提示被拦的文件域名）。

```bash
T=tools/art/tripo/tripo.py
python3 $T balance                                     # 验证密钥，不扣费
python3 $T --dry-run text "低模 旧木门" --face-limit 1500   # 只打印请求
python3 $T text "..." --face-limit 2000 --out out/     # 出模并下载
python3 $T rig-check <task_id>
python3 $T rig <task_id> --spec tripo                  # 自动绑骨
python3 $T retarget <task_id> --anim preset:walk --anim preset:idle
```

08 第 7.2 节要求角色 ~1,000–2,000 面、平涂材质，所以出模时建议带 `--face-limit`，贴图拿回来后在 Blender 里换成平涂色块。

## 已知注意点

- bpy 模块里只有 Cycles CPU 可靠可用（EEVEE 需要 GPU 上下文），小分辨率像素渲染几秒内完成。
- Blender 导 GLB 时用 `export_anim_slide_to_zero=True`，让第 1 帧对齐 t=0，Godot 里按帧率逐帧 `seek` 才能一一对应。
- Godot 官方最新已到 4.8，这里按 08 第 7.3 节钉在 4.6；升级只改 `setup.sh` 顶部版本号。
