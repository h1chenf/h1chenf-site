"""收主角：现行那个模型（tools/art/blender/protagonist/v4/hero_anim.glb）站着的一格，连刀，存成点和三角。只当一个全黑的剪影用。
用法：get_hero.py [动作=idle] [第几格=0]          存 LAND_WORK/人.npz：点（脚底在原点，脸朝 +X，Z 朝上）、三角"""
import os, sys, numpy as np, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); GLB = os.path.join(HERE, '..', 'blender', 'protagonist', 'v4', 'hero_anim.glb')
WORK = os.path.expanduser(os.environ.get('LAND_WORK', '~/work/land'))


if __name__ == '__main__':
    act, frame = (sys.argv[1:] + ['idle', '0'])[:2]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB); rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    rig.animation_data_create(); rig.animation_data.action = bpy.data.actions[act]
    try: rig.animation_data.action_slot = rig.animation_data.action_suitable_slots[0]
    except Exception: pass
    bpy.context.scene.frame_set(int(frame)); dg = bpy.context.evaluated_depsgraph_get(); V, T = [], []; n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.parent is None: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = np.array(e.matrix_world); v = np.array([p.co[:] for p in me.vertices]); V.append(v @ M[:3, :3].T + M[:3, 3]); T.append(np.array([t.vertices[:] for t in me.loop_triangles]) + n); n += len(v); e.to_mesh_clear()
    V, T = np.vstack(V), np.vstack(T); V[:, 2] -= V[:, 2].min(); print(act, frame, len(V), '点', len(T), '面', '高', V[:, 2].max().round(3), '占地', V.min(0).round(2), V.max(0).round(2))
    os.makedirs(WORK, exist_ok=True); np.savez(f'{WORK}/人.npz', V=V.astype(np.float32), T=T.astype(np.int32))
