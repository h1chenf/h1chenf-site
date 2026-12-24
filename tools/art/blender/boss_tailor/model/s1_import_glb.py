"""第 1 步：把 Tripo 出的 src.glb 读进来，按 2.62 米高摆正，抽出网格、贴图坐标和贴图；再把同一位置的点焊起来。

输入 src.glb；输出 tex0.jpeg（底色）、tex2.png（法线）、raw.npz、weld.npz。要 bpy。"""

import json, struct
import bpy, numpy as np
from PIL import Image
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import DATA

HEIGHT = 2.62  # 含高跟


def textures(glb):
    """GLB 里的贴图原样存出来（底色、粗糙度、法线）。"""
    b = glb.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20 : 20 + n])
    bv, off = j["bufferViews"], 20 + n + 8
    for k, i in enumerate(j["images"]):
        v = bv[i["bufferView"]]
        p = off + v.get("byteOffset", 0)
        (DATA / f"tex{k}.{i['mimeType'].split('/')[1]}").write_bytes(b[p : p + v["byteLength"]])


def load(glb):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    ob = [o for o in bpy.data.objects if o.type == "MESH"][0]
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    co = np.array([v.co for v in me.vertices])
    z0 = co[:, 2].min()
    co = (co - [0, 0, z0]) * HEIGHT / (co[:, 2].max() - z0)
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    me.calc_loop_triangles()

    def arr(n, w, src, key, t=float):
        q = np.empty(n * w, t)
        src.foreach_get(key, q)
        return q.reshape(-1, w)

    V = arr(len(me.vertices), 3, me.vertices, "co")
    T = arr(len(me.loop_triangles), 3, me.loop_triangles, "vertices", int)
    TL = arr(len(me.loop_triangles), 3, me.loop_triangles, "loops", int)
    uv = arr(len(me.loops), 2, me.uv_layers[0].data, "uv")
    NL = arr(len(me.loops), 3, me.corner_normals, "vector")
    return V, T, uv[TL], NL[TL]


def weld(V, T, UV):
    q = np.round(V * 1e5).astype(np.int64)
    _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    P = V[first]
    F = inv[T]
    tex = np.asarray(Image.open(DATA / "tex0.jpeg").convert("RGB").resize((2048, 2048), Image.BOX))
    cu = UV.mean(1)
    px = np.clip((cu[:, 0] % 1 * 2048).astype(int), 0, 2047)
    py = np.clip(((1 - cu[:, 1] % 1) * 2048).astype(int), 0, 2047)
    FC = tex[py, px].astype(np.float32) / 255
    C = np.zeros((len(P), 3))
    n = np.zeros(len(P))
    for k in range(3):
        np.add.at(C, F[:, k], FC)
        np.add.at(n, F[:, k], 1)
    C /= np.maximum(n, 1)[:, None]
    np.savez(DATA / "weld.npz", P=P, F=F, FC=FC, C=C, UV=UV, T=T, inv=inv)
    print("焊好", len(P), "点", len(F), "面")


if __name__ == "__main__":
    Image.MAX_IMAGE_PIXELS = None
    textures(DATA / "src.glb")
    V, T, UV, N = load(DATA / "src.glb")
    np.savez(DATA / "raw.npz", V=V, T=T, UV=UV, N=N)
    weld(V, T, UV)
