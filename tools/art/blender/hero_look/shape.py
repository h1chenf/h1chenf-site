"""主角的身子：抬惯重东西的人。宽在骨架，厚在前后；脸是真人的侧影。"""
import mh
def person(muscle=.80, weight=.42, asian=.9, **k):
    w = mh.macro(muscle=muscle, weight=weight, asian=asian, height=.5, prop=.75, age=.56)
    B = {'torso/torso-scale-depth-incr': .55, 'torso/torso-muscle-dorsi-incr': .5, 'torso/torso-muscle-pectoral-incr': .25, 'torso/torso-vshape-incr': .35, 'neck/neck-scale-depth-incr': .55, 'neck/neck-scale-horiz-incr': .5, 'neck/neck-back-scale-depth-incr': .6, 'neck/neck-scale-vert-decr': .3,
         'stomach/stomach-tone-incr': .5, 'head/head-back-scale-depth-incr': .15, 'chin/chin-prominent-incr': .35, 'chin/chin-bones-incr': .3, 'nose/nose-scale-depth-incr': .35, 'nose/nose-hump-incr': .15, 'nose/nose-curve-convex': .15, 'forehead/forehead-trans-backward': .15, 'mouth/mouth-trans-backward': .2, 'eyebrows/eyebrows-trans-forward': .3}
    for s in 'lr':
        B[f'arms/{s}-lowerarm-muscle-incr'] = .5; B[f'arms/{s}-upperarm-shoulder-muscle-incr'] = .35; B[f'arms/{s}-lowerarm-scale-horiz-incr'] = .2; B[f'hands/{s}-hand-scale-incr'] = .5
        B[f'cheek/{s}-cheek-bones-incr'] = .3; B[f'cheek/{s}-cheek-volume-decr'] = .4
    B.update(k.get('extra', {})); w.update(B); return mh.world(mh.make(w))
