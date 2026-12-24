// 天：一层在脚底下翻的云海，一层半空的积云，高处一大团被风卷着的卷云。每个方向往前走一趟，遇到云就往太阳那边再探几步，算它有多亮。
// 距离都用千米，人站在原点。出一张 360 度的图（行从正上方到正下方，列从正后方往右转一圈）。
#include <math.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#define N 96
#define M_ 48
static float *A1, *B1;                                              // 大块的形、细碎的边
static inline float clampf(float a, float lo, float hi){ return a < lo ? lo : a > hi ? hi : a; }
static inline float ss(float a, float b, float x){ float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
static inline float mix(float a, float b, float t){ return a + (b - a) * t; }
static uint32_t H(uint32_t x){ x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
static float h3(int x, int y, int z, int s){ return (H((uint32_t)(x * 73856093) ^ (uint32_t)(y * 19349663) ^ (uint32_t)(z * 83492791) ^ (uint32_t)(s * 2654435761U)) & 0xffffff) / 16777215.f; }
static float worley(float x, float y, float z, int f, int s){ x *= f; y *= f; z *= f; int i = (int)floorf(x), j = (int)floorf(y), k = (int)floorf(z); float m = 9; for (int c = -1; c < 2; c++) for (int b = -1; b < 2; b++) for (int a = -1; a < 2; a++){ int p = ((i + a) % f + f) % f, q = ((j + b) % f + f) % f, r = ((k + c) % f + f) % f; float u = i + a + h3(p, q, r, s) - x, v = j + b + h3(p, q, r, s + 1) - y, w = k + c + h3(p, q, r, s + 2) - z, d = u * u + v * v + w * w; if (d < m) m = d; } return 1 - clampf(sqrtf(m), 0, 1); }
static float value(float x, float y, float z, int f, int s){ x *= f; y *= f; z *= f; int i = (int)floorf(x), j = (int)floorf(y), k = (int)floorf(z); float u = x - i, v = y - j, w = z - k; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w);
    #define G(a, b, c) h3(((i + a) % f + f) % f, ((j + b) % f + f) % f, ((k + c) % f + f) % f, s)
    return mix(mix(mix(G(0,0,0), G(1,0,0), u), mix(G(0,1,0), G(1,1,0), u), v), mix(mix(G(0,0,1), G(1,0,1), u), mix(G(0,1,1), G(1,1,1), u), v), w); }
static void init(void){
    if (A1) return; A1 = malloc(4 * N * N * N); B1 = malloc(4 * M_ * M_ * M_);
    #pragma omp parallel for schedule(dynamic)
    for (int k = 0; k < N; k++) for (int j = 0; j < N; j++) for (int i = 0; i < N; i++){ float x = (i + .5f) / N, y = (j + .5f) / N, z = (k + .5f) / N, v = value(x, y, z, 4, 1) * .5f + value(x, y, z, 8, 2) * .28f + value(x, y, z, 16, 3) * .15f + value(x, y, z, 32, 4) * .07f, w = worley(x, y, z, 4, 11) * .56f + worley(x, y, z, 9, 12) * .29f + worley(x, y, z, 18, 13) * .15f; A1[i + N * (j + N * k)] = clampf(w * .72f + v * .50f - .12f, 0, 1); }
    #pragma omp parallel for schedule(dynamic)
    for (int k = 0; k < M_; k++) for (int j = 0; j < M_; j++) for (int i = 0; i < M_; i++){ float x = (i + .5f) / M_, y = (j + .5f) / M_, z = (k + .5f) / M_; B1[i + M_ * (j + M_ * k)] = worley(x, y, z, 4, 21) * .55f + worley(x, y, z, 8, 22) * .30f + worley(x, y, z, 14, 23) * .15f; }
}
static inline float tex(const float *T, int n, float x, float y, float z){ x = (x - floorf(x)) * n; y = (y - floorf(y)) * n; z = (z - floorf(z)) * n; int i = (int)x, j = (int)y, k = (int)z; float u = x - i, v = y - j, w = z - k; i %= n; j %= n; k %= n; int a = (i + 1) % n, b = (j + 1) % n, c = (k + 1) % n;
    #define T_(p, q, r) T[(p) + n * ((q) + n * (r))]
    return mix(mix(mix(T_(i,j,k), T_(a,j,k), u), mix(T_(i,b,k), T_(a,b,k), u), v), mix(mix(T_(i,j,c), T_(a,j,c), u), mix(T_(i,b,c), T_(a,b,c), u), v), w); }
static float fb2(float x, float y, int s, int o){ float a = .5f, v = 0, t = 0; for (int i = 0; i < o; i++){ int p = (int)floorf(x), q = (int)floorf(y); float u = x - p, w = y - q; u = u * u * (3 - 2 * u); w = w * w * (3 - 2 * w); v += a * mix(mix(h3(p, q, 0, s + i), h3(p + 1, q, 0, s + i), u), mix(h3(p, q + 1, 0, s + i), h3(p + 1, q + 1, 0, s + i), u), w); t += a; a *= .5f; x = x * 2.03f + 7.1f; y = y * 2.03f + 3.3f; } return v / t; }

typedef struct { float z0, z1, cover, size, bite, fine, k, shift; int kind; } L_;     // 一层云：底、顶、有多满、一团多大、边咬掉多少、碎边多细、多浓、挪一挪、样子（0 海 1 积云）
// 想让哪边云多：图上右边中间一大片，近处的正前方留空，免得糊住塔
static float want(float az, float el){ return 0; }
static float dens(const L_ *l, float x, float y, float z, int cheap){
    float h = (z - l->z0) / (l->z1 - l->z0); if (h <= 0 || h >= 1) return 0; float s = 1 / l->size, m = fb2(x * .34f * s + l->shift, y * .34f * s - l->shift, 40 + l->kind, 3), c = l->cover + (m - .5f) * (l->kind ? 1.25f : .62f), a = tex(A1, N, x * s * .5f + l->shift, y * s * .5f, z * s * .62f + l->shift * .3f), g, d;
    if (l->kind) { g = ss(0, .10f, h) * (1 - ss(.30f, 1.0f, h) * .92f); d = a * (.55f + .75f * g) - (1 - c) - .55f * h * h; d *= ss(0, .05f, h); d -= .9f * (1 - ss(2.0f, 5.2f, sqrtf(x * x + y * y))); }        // 头顶上不压云，都在几千米外，看见的是晒着太阳的侧面
    else d = a * 1.05f + (c - .5f) - h * 1.02f - .30f * (1 - ss(.35f, .62f, m)) * ss(.2f, .7f, h) - .9f * ss(15.0f, 26.0f, sqrtf(x * x + y * y));                                // 翻到二十千米外就化进地平线的白里，后头露出山
    if (d <= 0) return 0; if (!cheap){ float e = tex(B1, M_, x * l->fine, y * l->fine, z * l->fine * 1.1f); d -= e * l->bite * (1 - clampf(d * 3.2f, 0, 1)); if (d <= 0) return 0; }
    return clampf(d * 5.5f, 0, 1) * l->k;
}
static const float SX = -.515f, SY = .349f, SZ = .783f;                 // 太阳在哪边：灯罩后头，左上方。和场地里那盏太阳一个方向
// 往太阳那边探几步，穿过多厚的云。太阳本来很高，云海从上往下看全是亮面，看不出起伏；算云的明暗时把它放低，还是从左后方来，一团团就有了背光的一边
static const float LX[2] = {-.76f, -.62f}, LY[2] = {.46f, .42f}, LZ[2] = {.46f, .66f};
static float tau_sun(const L_ *l, float x, float y, float z){ float s = .028f * l->size, t = 0, o = s * .5f; int n = l->kind; for (int i = 0; i < 6; i++){ t += dens(l, x + LX[n] * o, y + LY[n] * o, z + LZ[n] * o, i > 2) * s; s *= 1.75f; o += s * .8f; } return t; }
static float phase(float c, float g){ float d = 1 + g * g - 2 * g * c; return (1 - g * g) / (d * sqrtf(d)); }

// 卷云在平面上一点有多厚。(a, b) 以旋涡的心为原点；臂沿着螺线走。云身顺着臂拉长，边上和蓝天里是一根根顺风抽出来的丝。
// 顺着臂走的时候 (cos sp, sin sp) 不变，拿它当横着臂的坐标取花样，丝就都顺着臂，也没有接缝
typedef struct { float body, hair, side; } Swirl;
static Swirl swirl(float a, float b, float seed, float turn){
    float ro = sqrtf(a * a * .8f + b * b * 1.35f) + 1e-4f, ph = atan2f(b, a), wx = fb2(a * 2.6f + 5 + seed, b * 2.6f, 60, 4) - .5f, wy = fb2(a * 2.6f, b * 2.6f + 9 + seed, 64, 4) - .5f, sp = ph - 3.1f * logf(ro + .10f) + wy * 1.5f, sc = cosf(sp), sn = sinf(sp);
    float at = 2 * sp + 1.4f * wx + turn, arm = .5f + .5f * cosf(at), big = fb2(a * 1.7f + 3 + seed, b * 1.7f + 1 - seed, 79, 3), lump = fb2(a * 6.0f + 1.7f * sc, b * 6.0f + 1.7f * sn + seed, 70, 6);
    #define GRAIN(K, L, o) tex(A1, N, sc * (K) + (o) + seed, sn * (K) + (o) * .7f, ro * (L))
    float g0 = GRAIN(.33f, 1.5f, .53f), g1 = GRAIN(.70f, 2.6f, .13f), g2 = GRAIN(1.5f, 4.2f, .37f), g3 = GRAIN(3.1f, 7.5f, .71f), comb = g0 * .42f + g1 * .30f + g2 * .18f + g3 * .10f;      // 顺着臂拉长三四倍
    float d = arm * .50f + lump * .62f + (comb - .5f) * 1.55f + (big - .5f) * .50f - .68f;
    #define HAIR(K, o) powf(fmaxf(1 - fabsf(value(sc * (K) / 4096 + .37f, sn * (K) / 4096 + .41f, ro * (K) * 1.7f / 4096 + .5f, 4096, o) - .5f) * 6.5f, 0), 1.5f)         // 一根根丝：花样值正好在当中的那些线，长是宽的八倍
    float bunch = ss(.38f, .58f, fb2(a * 4.2f - 2 + seed, b * 4.2f + 4, 83, 4)), near_ = ss(-.80f, -.05f, d), hair = (HAIR(13.f, 101) * .55f + HAIR(29.f, 102) * .75f + HAIR(61.f, 103) * .6f) * bunch * near_ * ss(.36f, .58f, g1 + .3f * (lump - .5f));
    float end = ss(1.75f, .70f, ro); return (Swirl){clampf(d * 3.2f, 0, 1.2f) * end, hair * end, sinf(at)};
}
// p：[天顶蓝3, 中间蓝3, 地平白3, 雾里走多远, 亮3(太阳照到的云), 影3(背阴的云), 云海底3, 山3, 总亮, 卷云绕着哪儿转2, 花样, 转到哪, 卷云身3, 卷云边3]
void sky(float *out, int W, int Hh, int r0, int r1, const float *p, const float *lay, int nl){
    init(); L_ Ls[4]; for (int i = 0; i < nl; i++){ const float *q = lay + 9 * i; Ls[i] = (L_){q[0], q[1], q[2], q[3], q[4], q[5], q[6], q[7], (int)q[8]}; }
    #pragma omp parallel for schedule(dynamic, 4)
    for (int r = r0; r < r1; r++) for (int c = 0; c < W; c++){
        float az = ((c + .5f) / W - .5f) * 6.2831853f, el = (.5f - (r + .5f) / Hh) * 3.14159265f, ce = cosf(el), dx = sinf(az) * ce, dy = cosf(az) * ce, dz = sinf(el), T = 1, C[3] = {0, 0, 0}, cs = dx * SX + dy * SY + dz * SZ, ed = el * 57.29578f; float fog = p[9];
        float bg[3]; float u = ss(-2, 26, ed), v = ss(20, 62, ed), pale = expf(-fmaxf(ed + 1.2f, 0) / 6.5f); for (int q = 0; q < 3; q++){ bg[q] = mix(mix(mix(p[6 + q], p[3 + q], .55f), p[3 + q], u), p[q], v); bg[q] = mix(bg[q], p[6 + q], pale * .92f); bg[q] *= 1 + .10f * phase(cs, .55f) * .4f; }
        if (ed < 0){ float t = ss(-1.2f, -9, ed), w = -1.7f / fminf(dz, -.01f), g_ = fb2(dx * w * .85f + 3, dy * w * .85f, 95, 6), lo = ss(.36f, .62f, g_) * .74f; for (int q = 0; q < 3; q++) bg[q] = mix(p[6 + q], mix(p[16 + q], p[6 + q] * .97f, lo), t); }       // 云缝里再往下，是更低更糊的一层
        {   // 天边的山：两三道淡淡的影子
            for (int m = 0; m < 3; m++){ float ridge = -.10f - .75f * m + (1.9f - .35f * m) * (fb2(az * (7 + 4 * m) + 20 * m, 3.7f * m, 90 + m, 5) - .42f), a = ss(-.09f, .09f, ridge - ed) * (.30f + .22f * m); a *= ss(-1.6f - 1.5f * m, -.3f - .9f * m, ed); for (int q = 0; q < 3; q++) bg[q] = mix(bg[q], p[19 + q], a); } }
        {   // 高处的卷云：一大团白云绕着右上方一个看不见的心卷进去，一臂一臂的，臂和臂之间露出蓝天；边上撕成丝
            const float ca = p[23], ea = p[24]; float cx = sinf(ca) * cosf(ea), cy = cosf(ca) * cosf(ea), cz = sinf(ea), k = dx * cx + dy * cy + dz * cz;
            if (dz > .02f){
                float ux = cosf(ca), uy = -sinf(ca), vx = -sinf(ca) * sinf(ea), vy = -cosf(ca) * sinf(ea), vz = cosf(ea), a = (dx * ux + dy * uy), b = (dx * vx + dy * vy + dz * vz), kk = fmaxf(k, .12f); a /= (.35f + kk); b /= (.35f + kk);
                Swirl w = swirl(a, b, p[25], p[26]); float edge = ss(.03f, .16f, dz), den = 1 - expf(-(w.body * 3.0f + w.hair * 1.5f) * edge);
                float thick = ss(.05f, .60f, w.body) * (.92f + 1.7f * (fb2(a * 9 + 11, b * 9 - 3, 87, 5) - .5f) - .45f * ss(.0f, .9f, w.side * p[33])), lit = 1 - clampf(thick, 0, 1);      // 薄的边和丝透着光，是亮的；厚的云身是灰的，微微发蓝；朝旋涡心的一边更亮
                for (int q = 0; q < 3; q++) bg[q] = mix(bg[q], mix(p[27 + q], p[30 + q], lit), den); } }
        float ts[4], te[4]; int ord[4], n = 0;
        for (int i = 0; i < nl; i++){ if (fabsf(dz) < 1e-4f) dz = 1e-4f; float a = Ls[i].z0 / dz, b = Ls[i].z1 / dz; if (a > b){ float t = a; a = b; b = t; } if (b <= 0) continue; if (a < 0) a = 0; if (a > 60) continue; b = fminf(b, a + 14); b = fminf(b, 70); ts[i] = a; te[i] = b; ord[n++] = i; }
        if (n == 2 && ts[ord[1]] < ts[ord[0]]){ int t = ord[0]; ord[0] = ord[1]; ord[1] = t; }
        float jit = h3(c, r, 5, 7);
        for (int o = 0; o < n && T > .01f; o++){ const L_ *l = &Ls[ord[o]]; float a = ts[ord[o]], b = te[ord[o]], t = a, base = .030f * l->size, step; t += base * jit; int miss = 0;
            for (int it = 0; it < 300 && t < b && T > .012f; it++){ step = base * (1 + t * .16f); if (miss > 3) step *= 2.0f; float x = dx * t, y = dy * t, z = dz * t, D = dens(l, x, y, z, miss > 3); if (D <= 0){ miss++; t += step; continue; } if (miss > 3){ miss = 0; t -= step * .5f; if (t < a) t = a; continue; } miss = 0;
                float ta = tau_sun(l, x, y, z), sun = 0, am = 1, bm = 1, gm = 1; for (int q = 0; q < 3; q++){ sun += am * expf(-ta * bm) * (.72f * phase(cs, .62f * gm) + .28f * phase(cs, -.25f * gm)); am *= .62f; bm *= .36f; gm *= .5f; } sun *= l->kind ? .40f : .62f; float pw = 1 - .55f * expf(-D * 9.0f / l->k * .22f); float h = (z - l->z0) / (l->z1 - l->z0), am_ = l->kind ? .62f + .38f * h : .24f + .76f * ss(.08f, .90f, h); float al = 1 - expf(-D * step), f = expf(-t / fog); 
                static const float cool[2][3] = {{.84f, .94f, 1.10f}, {1.10f, 1.05f, .98f}}; float shade = ss(.25f, 2.6f, ta);            // 云海背光的一边偏蓝；远处的积云浅一些、灰一些
                for (int q = 0; q < 3; q++){ float L = (p[10 + q] * sun * pw + p[13 + q] * am_) * mix(1, cool[l->kind][q], shade); L = mix(p[6 + q], L, f); C[q] += T * al * L; } T *= 1 - al; t += step; } }
        for (int q = 0; q < 3; q++){ float v_ = (C[q] + T * bg[q]) * p[22]; v_ = v_ < .72f ? v_ : .72f + .28f * (1 - expf(-(v_ - .72f) / .28f)); out[3 * ((r - r0) * (long)W + c) + q] = v_; }
    }
}
