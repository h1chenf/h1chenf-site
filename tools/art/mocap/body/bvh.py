"""最小的 BVH 读取和正向运动学（只给这次对照用的一次性脚本）。"""
import numpy as np, math

def _rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    if axis == 'X': return np.array([[1,0,0],[0,c,-s],[0,s,c]])
    if axis == 'Y': return np.array([[c,0,s],[0,1,0],[-s,0,c]])
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])

class BVH:
    def __init__(self, path):
        toks = open(path).read().split()
        self.names, self.parent, self.offset, self.chan = [], [], [], []
        stack, i = [], 0
        while toks[i] != 'MOTION':
            t = toks[i]
            if t in ('ROOT', 'JOINT'):
                self.names.append(toks[i+1]); self.parent.append(stack[-1] if stack else -1)
                self.offset.append(None); self.chan.append([]); cur = len(self.names) - 1; i += 2
            elif t == 'End':
                self.names.append(self.names[stack[-1]] + '_End'); self.parent.append(stack[-1])
                self.offset.append(None); self.chan.append([]); cur = len(self.names) - 1; i += 2
            elif t == '{': stack.append(cur); i += 1
            elif t == '}': stack.pop(); i += 1
            elif t == 'OFFSET':
                self.offset[stack[-1]] = np.array([float(toks[i+1]), float(toks[i+2]), float(toks[i+3])]); i += 4
            elif t == 'CHANNELS':
                n = int(toks[i+1]); self.chan[stack[-1]] = toks[i+2:i+2+n]; i += 2 + n
            else: i += 1
        i += 1
        assert toks[i] == 'Frames:'; self.n = int(toks[i+1]); i += 2
        assert toks[i] == 'Frame' ; self.dt = float(toks[i+2]); i += 3
        nch = sum(len(c) for c in self.chan)
        self.data = np.array(toks[i:i + self.n * nch], dtype=float).reshape(self.n, nch)
        self.idx = {n: k for k, n in enumerate(self.names)}

    def fk(self, f):
        """返回每个关节的世界位置和世界朝向（BVH 坐标：Y 朝上）。"""
        P = np.zeros((len(self.names), 3)); R = np.zeros((len(self.names), 3, 3)); c = 0
        row = self.data[f]
        for k in range(len(self.names)):
            ch = self.chan[k]; loc = np.eye(3); pos = self.offset[k].copy()
            for cn in ch:
                v = row[c]; c += 1
                if cn.endswith('position'):
                    pos['XYZ'.index(cn[0])] = v if self.parent[k] < 0 else pos['XYZ'.index(cn[0])] + v
                else:
                    loc = loc @ _rot(cn[0], v)
            p = self.parent[k]
            if p < 0: P[k], R[k] = pos, loc
            else: P[k] = P[p] + R[p] @ pos; R[k] = R[p] @ loc
        return P, R
