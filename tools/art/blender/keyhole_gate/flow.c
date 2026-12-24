// 淌蜡：一股一股地倒。每一股从源头出发，贴着面往下爬：立面上直着走、变细，平面上摊开、往外找边，出了檐就挂下来或者掉到下一层接着走。
// 每走完一股就化进已经凝住的蜡里，后来的股子会顺着先来的沟走，自己就并成了绺。
// W 蜡的距离场，S 蜡和石头合起来的距离场（走路看它），都是米，里负外正，nx*ny*nz，x 走得最快。
#include <math.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#define BIG 1e3f
#define NODE 9                                  // 每个节点：x y z 法线3 半宽 扁 走了多远
#define SRC 18                                  // 每股：x y z 半宽 长 化开多少 种子 朝向3 摆动 扁 最多挂多长 平处往哪偏2 收细多少 梢头鼓多少 平处摊多宽
typedef struct { int nx, ny, nz; float ox, oy, oz, h; } G;
static inline float clampf(float a, float lo, float hi){ return a < lo ? lo : a > hi ? hi : a; }
static inline float ss(float a, float b, float x){ float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
static inline float smin(float a, float b, float k){ float q = k - fabsf(a - b); if (q <= 0) return a < b ? a : b; return (a < b ? a : b) - q * q / (4 * k); }
static float h01(int i, int s){ uint32_t n = (uint32_t)i * 374761393u + (uint32_t)s * 668265263u; n = (n ^ (n >> 13)) * 1274126177u; return ((n ^ (n >> 16)) & 0xffffff) / 16777215.f; }
static float wob(float x, int s){ int i = (int)floorf(x); float f = x - i; f = f * f * (3 - 2 * f); return (h01(i, s) * (1 - f) + h01(i + 1, s) * f) * 2 - 1; }

static float samp(const float *D, const G *g, const float *p){
    float x = clampf((p[0] - g->ox) / g->h, 0, g->nx - 1.001f), y = clampf((p[1] - g->oy) / g->h, 0, g->ny - 1.001f), z = clampf((p[2] - g->oz) / g->h, 0, g->nz - 1.001f);
    int i = (int)x, j = (int)y, k = (int)z; float f = x - i, u = y - j, w = z - k; long a = i + (long)g->nx * (j + (long)g->ny * k), X = 1, Y = g->nx, Z = (long)g->nx * g->ny;
    #define L(b) (D[b] * (1 - f) + D[(b) + X] * f)
    return (L(a) * (1 - u) + L(a + Y) * u) * (1 - w) + (L(a + Z) * (1 - u) + L(a + Z + Y) * u) * w;
    #undef L
}
static int inside(const G *g, const float *p, float m){ return p[0] > g->ox + m && p[1] > g->oy + m && p[2] > g->oz && p[0] < g->ox + g->h * (g->nx - 1) - m && p[1] < g->oy + g->h * (g->ny - 1) - m && p[2] < g->oz + g->h * (g->nz - 1); }      // 离缸边 m 以内就算出去了
static float unitv(float *v){ float l = sqrtf(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) + 1e-9f; v[0] /= l; v[1] /= l; v[2] /= l; return l; }
static void grad(const float *D, const G *g, const float *p, float e, float *n){ for (int k = 0; k < 3; k++){ float a[3] = {p[0], p[1], p[2]}, b[3] = {p[0], p[1], p[2]}; a[k] += e; b[k] -= e; n[k] = samp(D, g, a) - samp(D, g, b); } unitv(n); }

// 把一串节点（当中的点、面的朝向、半宽、扁多少）化进 W、S
static void lay(float *W, float *S, float *T, int *hit, const G *g, const float *N, int n, float k){
    long nt = 0, sy = g->nx, sz = (long)g->nx * g->ny;
    for (int a = 0; a + 1 < n || (n == 1 && a == 0); a++){
        const float *A = N + a * NODE, *B = n == 1 ? A : A + NODE; float rm = (A[6] > B[6] ? A[6] : B[6]) + k + g->h * 1.5f; int lo[3], hi[3], dim[3] = {g->nx, g->ny, g->nz}; float o[3] = {g->ox, g->oy, g->oz};
        for (int c = 0; c < 3; c++){ float m = A[c] < B[c] ? A[c] : B[c], M = A[c] > B[c] ? A[c] : B[c]; lo[c] = (int)ceilf((m - rm - o[c]) / g->h); hi[c] = (int)floorf((M + rm - o[c]) / g->h); if (lo[c] < 0) lo[c] = 0; if (hi[c] > dim[c] - 1) hi[c] = dim[c] - 1; }
        float d[3] = {B[0] - A[0], B[1] - A[1], B[2] - A[2]}, L2 = d[0] * d[0] + d[1] * d[1] + d[2] * d[2] + 1e-12f;
        for (int z = lo[2]; z <= hi[2]; z++) for (int y = lo[1]; y <= hi[1]; y++) for (int x = lo[0]; x <= hi[0]; x++){
            float q[3] = {g->ox + x * g->h - A[0], g->oy + y * g->h - A[1], g->oz + z * g->h - A[2]}, t = clampf((q[0] * d[0] + q[1] * d[1] + q[2] * d[2]) / L2, 0, 1); for (int c = 0; c < 3; c++) q[c] -= t * d[c];
            float r = A[6] + t * (B[6] - A[6]), f = A[7] + t * (B[7] - A[7]), m[3] = {A[3] + t * (B[3] - A[3]), A[4] + t * (B[4] - A[4]), A[5] + t * (B[5] - A[5])}; float v = q[0] * m[0] + q[1] * m[1] + q[2] * m[2], w2 = q[0] * q[0] + q[1] * q[1] + q[2] * q[2] - v * v; if (w2 < 0) w2 = 0;
            float u = v / f, e = sqrtf(w2 + u * u), dd = e - r; if (e > 1e-6f){ float gn = sqrtf(w2 + u * u / (f * f)) / e; dd /= gn < 1 ? 1 : gn; }                 // 压扁的截面，除一下梯度，离面近处还是准的
            long i = x + sy * y + sz * z; if (dd < T[i]){ if (T[i] > BIG * .5f) hit[nt++] = (int)i; T[i] = dd; }
        }
        if (n == 1) break;
    }
    for (long a = 0; a < nt; a++){ int i = hit[a]; W[i] = smin(W[i], T[i], k); if (W[i] < S[i]) S[i] = W[i]; T[i] = BIG; }
}

// 倒 n 股。end：每股停在哪（x y z 走了多远），给下一波接着用
void pour(float *W, float *S, const int *dim, const float *org, const float *src, int n, float *end){
    G g = {dim[0], dim[1], dim[2], org[0], org[1], org[2], org[3]}; long N = (long)g.nx * g.ny * g.nz; float *T = malloc(4 * N); int *hit = malloc(4 * N); for (long i = 0; i < N; i++) T[i] = BIG; int cap = 6000; float *P = malloc(sizeof(float) * NODE * cap);
    for (int a = 0; a < n; a++){
        const float *s = src + a * SRC; float r = s[3], L = s[4], k = s[5]; int sd = (int)s[6]; float p[3] = {s[0], s[1], s[2]}, v[3] = {s[7], s[8], s[9]}, m[3] = {0, 0, 1}, wall[2] = {s[7], s[8]}; unitv(v); float wl = sqrtf(wall[0] * wall[0] + wall[1] * wall[1]) + 1e-9f; wall[0] /= wl; wall[1] /= wl;
        float ds = r * .30f; if (ds < g.h * .6f) ds = g.h * .6f; if (ds > g.h * 2.f) ds = g.h * 2.f; float len = 0; int c = 0, hung = 0;
        while (len < L && c < cap - 400 && inside(&g, p, r * 1.6f + 3 * g.h)){
            float e[3], d = samp(S, &g, p); grad(S, &g, p, g.h * 1.3f, e); for (int q = 0; q < 3; q++) m[q] = m[q] * .55f + e[q] * .45f; unitv(m);
            if (d > r * .9f + g.h * 1.5f || m[2] < -.62f){                                                                       // 出了檐：往下找落脚的地方
                float q[3] = {p[0], p[1], p[2]}, fall = 0, most = s[12]; int land = 0; if (most < g.h * 2) break;
                while (fall < most + 6.f && inside(&g, q, 0)){ q[2] -= g.h * .5f; fall += g.h * .5f; if (fall > r * 1.2f && samp(S, &g, q) < r * .3f){ land = 1; break; } }
                if (land && fall < most * 1.6f){                                                                                 // 够得着：拉成一根细的，落下去接着走
                    int st = (int)(fall / (g.h * 1.2f)) + 2; for (int j = 1; j <= st && c < cap; j++){ float u = (float)j / st, *b = P + c++ * NODE; b[0] = p[0]; b[1] = p[1]; b[2] = p[2] - fall * u; b[3] = wall[0]; b[4] = wall[1]; b[5] = 0; b[6] = r * (.62f + .30f * powf(fabsf(2 * u - 1), 3)); b[7] = 1; len += fall / st; b[8] = len; }
                    p[2] -= fall; v[0] = wall[0]; v[1] = wall[1]; v[2] = 0; m[0] = m[1] = 0; m[2] = 1; continue;
                }
                float l = most * (.30f + .70f * h01(a, sd + 7)); int st = (int)(l / (g.h * 1.1f)) + 3; float x0 = p[0], y0 = p[1], z0 = p[2];                  // 够不着：挂成一根
                for (int j = 1; j <= st && c < cap; j++){ float u = (float)j / st, *b = P + c++ * NODE; b[0] = x0 + .03f * l * wob(u * 2.1f, sd) * u; b[1] = y0 + .03f * l * wob(u * 1.9f, sd + 3) * u; b[2] = z0 - l * u; b[3] = wall[0]; b[4] = wall[1]; b[5] = 0; float w = r * .95f * powf(1 - u * .93f, .72f) * (1 + .10f * wob(u * l / (r * 2.2f), sd + 5)); if (w < g.h * .55f) w = g.h * .55f; b[6] = w; b[7] = 1; b[8] = len + l * u; }
                hung = 1; break;
            }
            float off = d - r * .10f; for (int q = 0; q < 3; q++) p[q] -= e[q] * off * .7f;
            float slope = sqrtf(fmaxf(0, 1 - m[2] * m[2])), w = ss(.22f, .62f, slope), t[3] = {m[0] * m[2], m[1] * m[2], -1 + m[2] * m[2]}; unitv(t);
            float f[3] = {wall[0] + s[13], wall[1] + s[14], 0}; float fd = f[0] * m[0] + f[1] * m[1]; for (int q = 0; q < 3; q++) f[q] -= fd * m[q]; unitv(f); if (m[2] < 0) w = 1;
            float D[3]; for (int q = 0; q < 3; q++) D[q] = t[q] * w + f[q] * (1 - w); unitv(D); float side[3] = {m[1] * D[2] - m[2] * D[1], m[2] * D[0] - m[0] * D[2], m[0] * D[1] - m[1] * D[0]}; float a_ = s[10] * wob(len / (r * 7.f) + sd * .37f, sd); for (int q = 0; q < 3; q++) D[q] += side[q] * a_; unitv(D);
            float in = .45f; for (int q = 0; q < 3; q++) v[q] = v[q] * in + D[q] * (1 - in); unitv(v); if (slope > .75f && m[2] > -.3f){ float l = sqrtf(m[0] * m[0] + m[1] * m[1]) + 1e-6f; wall[0] = wall[0] * .6f + m[0] / l * .4f; wall[1] = wall[1] * .6f + m[1] / l * .4f; }
            float *b = P + c++ * NODE; for (int q = 0; q < 3; q++){ b[q] = p[q]; b[3 + q] = m[q]; } b[6] = r * (1 + (s[17] - 1) * (1 - w)); b[7] = s[11] * (1 - .35f * (1 - w)); b[8] = len;
            for (int q = 0; q < 3; q++) p[q] += v[q] * ds; len += ds;
        }
        if (c < 2) { end[4 * a] = p[0]; end[4 * a + 1] = p[1]; end[4 * a + 2] = p[2]; end[4 * a + 3] = 0; continue; }
        float tot = P[(c - 1) * NODE + 8];
        for (int j = 0; j < c; j++){ float *b = P + j * NODE, u = b[8] / (tot + 1e-6f), z = (tot - b[8]) / r; b[6] *= (1 - s[15] * ss(.04f, .55f, u)) * (1 + .11f * wob(b[8] / (r * 3.1f), sd + 11)); if (!hung) b[6] *= 1 + s[16] * expf(-(z - .8f) * (z - .8f) / .9f); float h0 = g.h * .62f; if (b[6] < h0) b[6] = h0; }
        lay(W, S, T, hit, &g, P, c, k); end[4 * a] = p[0]; end[4 * a + 1] = p[1]; end[4 * a + 2] = p[2]; end[4 * a + 3] = tot;
    }
    free(T); free(hit); free(P);
}

// 只化一批现成的椭球（x y z 横半径 竖半径 化开多少）：摊开的一小滩、鼓包
void blobs(float *W, float *S, const int *dim, const float *org, const float *B, int n){
    G g = {dim[0], dim[1], dim[2], org[0], org[1], org[2], org[3]};
    for (int a = 0; a < n; a++){ const float *b = B + 6 * a; float R = b[3] + b[5] + g.h * 2, Rz = b[4] + b[5] + g.h * 2; int x0 = (int)((b[0] - R - g.ox) / g.h), x1 = (int)((b[0] + R - g.ox) / g.h) + 1, y0 = (int)((b[1] - R - g.oy) / g.h), y1 = (int)((b[1] + R - g.oy) / g.h) + 1, z0 = (int)((b[2] - Rz - g.oz) / g.h), z1 = (int)((b[2] + Rz - g.oz) / g.h) + 1; if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (z0 < 0) z0 = 0; if (x1 > g.nx) x1 = g.nx; if (y1 > g.ny) y1 = g.ny; if (z1 > g.nz) z1 = g.nz;
        for (int z = z0; z < z1; z++) for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++){ float q0 = (g.ox + x * g.h - b[0]) / b[3], q1 = (g.oy + y * g.h - b[1]) / b[3], q2 = (g.oz + z * g.h - b[2]) / b[4], e = sqrtf(q0 * q0 + q1 * q1 + q2 * q2), gn = sqrtf((q0 * q0 + q1 * q1) / (b[3] * b[3]) + q2 * q2 / (b[4] * b[4])) / (e + 1e-6f), d = (e - 1) / (gn + 1e-6f); if (e < 1e-3f) d = -b[4]; long i = x + (long)g.nx * (y + (long)g.ny * z); W[i] = smin(W[i], d, b[5]); if (W[i] < S[i]) S[i] = W[i]; } }
}

// 绕一圈接得上的噪声：a 角度的余弦、正弦，z 高
static float ring(float c, float s, float z, int sd){ return (wob(c * 1.7f + z * .9f + 3, sd) + wob(s * 1.7f - z * .8f + 9, sd + 1) + .5f * wob(c * 3.9f - s * 2.1f + z * 2.3f, sd + 2)) / 2.2f; }
// 一支粗蜡烛的身子化进 W、S。q：x y 底高 半径 高 肩多圆 往下粗多少 窝多深 歪x 歪y 化开 起伏 口沿塌多少 脚撑开多少 种子
void candle(float *W, float *S, const int *dim, const float *org, const float *c){
    G g = {dim[0], dim[1], dim[2], org[0], org[1], org[2], org[3]}; float x0 = c[0], y0 = c[1], z0 = c[2], r = c[3], h = c[4], tp = c[6], dish = c[7], lx = c[8], ly = c[9], k = c[10], ro = c[11], sag = c[12], ft = c[13]; int sd = (int)c[14]; float R1 = r * (1 + tp + ft) * (1 + ro) + k + g.h * 2;
    int a0 = (int)((x0 + fminf(lx, 0) - R1 - g.ox) / g.h), a1 = (int)((x0 + fmaxf(lx, 0) + R1 - g.ox) / g.h) + 1, b0 = (int)((y0 + fminf(ly, 0) - R1 - g.oy) / g.h), b1 = (int)((y0 + fmaxf(ly, 0) + R1 - g.oy) / g.h) + 1, c0 = (int)((z0 - k - g.oz) / g.h), c1 = (int)((z0 + h + r * sag + k + g.h * 2 - g.oz) / g.h) + 1; if (a0 < 0) a0 = 0; if (b0 < 0) b0 = 0; if (c0 < 0) c0 = 0; if (a1 > g.nx) a1 = g.nx; if (b1 > g.ny) b1 = g.ny; if (c1 > g.nz) c1 = g.nz;
    for (int z = c0; z < c1; z++){ float Z = g.oz + z * g.h, u = clampf((Z - z0) / h, 0, 1), lu = powf(u, 1.5f), rz = r * (1 + tp * powf(1 - u, 1.2f) + ft * expf(-fmaxf(Z - z0, 0) / (r * .45f)));
        for (int y = b0; y < b1; y++) for (int x = a0; x < a1; x++){ float dx = g.ox + x * g.h - x0 - lx * lu, dy = g.oy + y * g.h - y0 - ly * lu, rad = sqrtf(dx * dx + dy * dy); if (rad > R1) continue; float ca = dx / (rad + 1e-6f), sa = dy / (rad + 1e-6f), w = rad < r ? rad / r : 1, top = z0 + h + r * sag * w * w * ring(ca, sa, 0, sd + 5), R = rz * (1 + ro * ring(ca, sa, Z / (r * 1.6f), sd)), cc = c[5] * r;
            float e1 = rad - (R - cc), e2 = fmaxf(Z - (top - cc), z0 - Z - cc), d = sqrtf(powf(fmaxf(e1, 0), 2) + powf(fmaxf(e2, 0), 2)) + fminf(fmaxf(e1, e2), 0) - cc; if (dish > 0){ float t = (Z - top - r * .05f) / (r * dish), v = rad / (r * .74f), e = (sqrtf(v * v + t * t) - 1) * r * dish; d = -smin(-d, e, r * .14f); }
            long i = x + (long)g.nx * (y + (long)g.ny * z); W[i] = smin(W[i], d, k); if (W[i] < S[i]) S[i] = W[i]; } }
}
