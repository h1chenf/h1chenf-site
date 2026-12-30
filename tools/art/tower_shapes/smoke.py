# 没散的烟：真的吹一缕烟出来（一圈小点从烛芯往上飘，风把它拧起来），冻在某一刻，再当一层薄石头来画
import math, sys
import numpy as np
from numba import njit, prange
from sdf import vn, ss, cl

@njit(fastmath=True, cache=True)
def pot(x, y, z, t, s, k):
    # 三个互不相干的起伏，拿来算打旋的风
    y2 = y - 0.55 * t
    return (vn(x / k + 11.3 + s, y2 / k + 3.1, z / k + 7.7) + 0.45 * vn(x / k * 2.1 + 1.3, y2 / k * 2.1 + 13.1 + s, z / k * 2.1 + 2.7),
            vn(x / k + 31.7, y2 / k + 23.9 + s, z / k + 1.1) + 0.45 * vn(x / k * 2.1 + 5.3 + s, y2 / k * 2.1 + 9.4, z / k * 2.1 + 22.7),
            vn(x / k + 5.9, y2 / k + 41.3, z / k + 17.9 + s) + 0.45 * vn(x / k * 2.1 + 15.3, y2 / k * 2.1 + 3.4 + s, z / k * 2.1 + 12.7))

@njit(parallel=True, fastmath=True, cache=True)
def blow(nth, nag, H, seed, k, amp, y_on, y_full, wide, grow, spin):
    P = np.zeros((nag, nth, 3), np.float32)
    e = 1.5
    for a in prange(nag):
        age = H * (a / (nag - 1.0))
        for j in range(nth):
            th = 2 * math.pi * j / nth
            r0 = math.sqrt(max(1.0 - (a / (nag - 1.0)) ** 5, 0.0)) + 0.02
            x = wide * r0 * math.cos(th); y = 0.0; z = 0.42 * wide * r0 * math.sin(th)
            t = -age; dt = 2.0
            n = int(age / dt) + 1; dt = age / n
            for _ in range(n):
                A = amp * ss(y_on, y_full, y)
                if A > 0.0:
                    y1 = pot(x, y + e, z, t, seed, k); y0 = pot(x, y - e, z, t, seed, k)
                    z1 = pot(x, y, z + e, t, seed, k); z0 = pot(x, y, z - e, t, seed, k)
                    x1 = pot(x + e, y, z, t, seed, k); x0 = pot(x - e, y, z, t, seed, k)
                    q = A * k / (2 * e)
                    vx = q * ((y1[2] - y0[2]) - (z1[1] - z0[1]))
                    vy = q * ((z1[0] - z0[0]) - (x1[2] - x0[2]))
                    vz = q * ((x1[1] - x0[1]) - (y1[0] - y0[0]))
                else:
                    vx = 0.0; vy = 0.0; vz = 0.0
                # 往中间收一点，不然飘出画面
                g = grow * ss(60.0, 240.0, y) * (1.0 - ss(330.0, 500.0, y)); w = spin * ss(40.0, 220.0, y)
                qx = g * x - w * z; qz = g * 0.8 * z + w * x
                if x * x + z * z > 2500.0:
                    qx -= 0.010 * x; qz -= 0.010 * z
                vx += qx; vz += qz
                vy = 1.0 + 0.55 * vy
                x += vx * dt; y += vy * dt; z += vz * dt; t += dt
            P[a, j, 0] = x; P[a, j, 1] = y; P[a, j, 2] = z
    return P

@njit(fastmath=True, cache=True)
def sheet(P, W, H, ex, ey, ez, x0, x1, y0, y1, tau):
    """一格格三角形往画面上铺：记最前头那层的朝向，再记一共穿过多厚。"""
    na, nt, _ = P.shape
    dep = np.full((H, W), 1e9, np.float32); nor = np.zeros((H, W, 3), np.float32); thick = np.zeros((H, W), np.float32)
    lay = np.zeros((H, W), np.float32)
    sx = W / (x1 - x0); sy = H / (y1 - y0)
    for a in range(na - 1):
        for j in range(nt):
            j2 = (j + 1) % nt
            for half in range(2):
                if half == 0: i0 = (a, j); i1 = (a, j2); i2 = (a + 1, j)
                else: i0 = (a + 1, j2); i1 = (a + 1, j); i2 = (a, j2)
                A = P[i0[0], i0[1]]; B = P[i1[0], i1[1]]; C = P[i2[0], i2[1]]
                ux = B[0] - A[0]; uy = B[1] - A[1]; uz = B[2] - A[2]
                vx = C[0] - A[0]; vy = C[1] - A[1]; vz = C[2] - A[2]
                nx = uy * vz - uz * vy; ny = uz * vx - ux * vz; nz = ux * vy - uy * vx
                area = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
                nx /= area; ny /= area; nz /= area
                k = ez / (ez - A[2]); axs = (ex + (A[0] - ex) * k - x0) * sx; ays = (y1 - (ey + (A[1] - ey) * k)) * sy; da = ez - A[2]
                k = ez / (ez - B[2]); bxs = (ex + (B[0] - ex) * k - x0) * sx; bys = (y1 - (ey + (B[1] - ey) * k)) * sy; db = ez - B[2]
                k = ez / (ez - C[2]); cxs = (ex + (C[0] - ex) * k - x0) * sx; cys = (y1 - (ey + (C[1] - ey) * k)) * sy; dc = ez - C[2]
                D = (bys - cys) * (axs - cxs) + (cxs - bxs) * (ays - cys)
                if abs(D) < 1e-9: continue
                # 扯得越开的地方越薄
                thin = tau / (1.0 + 0.10 * max(area - 1.0, 0.0))
                op = thin / max(abs(nz), 0.10)
                lx = int(max(0, math.floor(min(axs, bxs, cxs)))); hx = int(min(W - 1, math.ceil(max(axs, bxs, cxs))))
                ly = int(max(0, math.floor(min(ays, bys, cys)))); hy = int(min(H - 1, math.ceil(max(ays, bys, cys))))
                for q in range(ly, hy + 1):
                    for p in range(lx, hx + 1):
                        fx = p + 0.5; fy = q + 0.5
                        l0 = ((bys - cys) * (fx - cxs) + (cxs - bxs) * (fy - cys)) / D
                        l1 = ((cys - ays) * (fx - cxs) + (axs - cxs) * (fy - cys)) / D
                        l2 = 1.0 - l0 - l1
                        if l0 < 0 or l1 < 0 or l2 < 0: continue
                        thick[q, p] += op; lay[q, p] += 1.0
                        d = l0 * da + l1 * db + l2 * dc
                        if d < dep[q, p]:
                            dep[q, p] = d; f = 1.0 if nz > 0 else -1.0
                            nor[q, p, 0] = nx * f; nor[q, p, 1] = ny * f; nor[q, p, 2] = nz * f
    return dep, nor, thick, lay

if __name__ == "__main__":
    import cv2, time
    out = []
    t0 = time.time()
    k = float(sys.argv[1]); amp = float(sys.argv[2]); seeds = range(int(sys.argv[3]), int(sys.argv[3]) + 8)
    for s in seeds:
        P = blow(260, 520, 520.0, float(s) * 3.7, k, amp, 60.0, 430.0, float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6]))
        P[..., 1] += 46.0
        W, H = 230, 620
        dep, nor, th, lay = sheet(P, W, H, 0., 60., 1600., -115., 115., -10., 610., 0.35)
        im = 0.72 * np.exp(-th * 0.55)
        im = (np.clip(im, 0, 1) ** (1 / 1.4) * 255).astype(np.uint8).copy(); cv2.putText(im, str(s), (8, 24), 0, .7, 0, 2); out.append(im)
    print(round(time.time() - t0, 1), P[..., 1].max(), np.abs(P[..., 0]).max())
    cv2.imwrite('out/smoke.png', np.hstack(out))
