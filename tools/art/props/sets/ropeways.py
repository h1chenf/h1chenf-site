"""吊桥、栈道、梯子、栏杆这条串的石头。木头和绳子不走这儿，在 ropeways.py。一行怎么写看 sets/nature.py 开头。"""
SETS = {
    # 砸穿栈道的那块大石头，跟 zc_gallery_crush 放在同一个原点上就卡得住
    'zc_crush_rock': dict(size=1024, rays=9, pieces=[dict(src='crush_rock', faces=3800, dense=1.0, step=0.009, far=0.50, close=True, careful='round', see=(1, 1.25, 0.65), shift=[0, -1.28, 0], least=0.001)]),
}
