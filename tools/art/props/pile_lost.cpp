// 寄居巷第三家门口：等了多年，没人再来收。抽屉柜的背板、侧板都掉了，上头两格空着，天光从里头穿过去；一只抽屉抽出来一半，悬在外头，再没有人推回去。
// 右边三只箱子是一只接一只陷下去的，一级比一级低，最后那只只剩一个包铁的角。草从箱子缝里、地脚下长出来。
#include "core.hpp"
static const box BOX{V(-1.20f, -0.03f, -0.46f), V(1.50f, 1.02f, 0.66f)};
static const float CELL = 0.0054f, LOW = 0.20f;
#define OWNED
#include "case.hpp"

// 往坡下（右）歪 lean 弧度的一只：转了 yaw 再歪，换算成它自己的俯仰和左右
static seat leaned(v3 c, float yaw, float lean, float nod = 0.0f) { return {c, yaw, -lean * std::sin(yaw) + nod * std::cos(yaw), -lean * std::cos(yaw) - nod * std::sin(yaw)}; }
static const v3 R1 = V(0.250f, 0.420f, 0.190f), R2 = V(0.262f, 0.176f, 0.190f), R3 = V(0.215f, 0.150f, 0.166f), R4 = V(0.200f, 0.140f, 0.156f);
static const seat S1 = leaned(V(-0.560f, 0.396f, -0.100f), 1.02f, 0.130f);                       // 抽屉柜：脸朝左，往坡下歪
static const seat S2 = leaned(V(0.052f, 0.214f, -0.060f), 0.30f, 0.055f);                         // 头一只：灌了泥，盖子掉进去一头
static const seat S3 = leaned(V(0.648f, 0.108f, -0.050f), -0.24f, 0.125f, 0.04f);                 // 第二只：陷了一大半
static const seat S4 = leaned(V(1.165f, -0.026f, -0.030f), 0.52f, -0.300f, 0.10f);                // 第三只：只露一个角，往回翘着
static const seat S5{V(-0.330f, 0.046f, 0.400f), -0.36f, 0.24f, 0.09f};                         // 掉在前头的一只抽屉
static float rot(v3 q, float n, int s) { return n * (0.6f * gn(q * V(9, 26, 26), s) + 0.4f * gn(q * V(22, 80, 80), s + 1)); }      // 烂掉的边：顺着纹一条一条地缺
static hit rotten(v3 l, const plank& b, float eat, int s, float deep = 1.15f) {                    // 一块烂板：两头啃进去多，边上少
	hit k = board(l, b); if (k.d > 0.05f) return k; v3 q = into(l - b.c, b.yaw, b.pitch, b.roll); float a = std::fabs(q.x) - b.r.x, w = b.flat ? std::fabs(q.z) - b.r.z : std::fabs(q.y) - b.r.y; k.d = smax(k.d, std::fmax(a + eat * (0.8f + rot(V(q.x * 0.2f, q.y, q.z), 1.6f, s)), w + 0.30f * eat * (0.5f + rot(V(q.x, 0, 0), 1.8f, s + 3))), 0.0022f); k.deep = deep; return k;
}
static inline hit earth(float d, v3 p, int id) { hit g; g.mat = MUD; g.id = id; g.t = p.x; g.a = p.y; g.b = p.z; g.d = d; return g; }
static float dirt(v3 l, float top, float hx, float hz, int s) { return std::fmax((l.y - top - 0.016f * gn(V(l.x * 7.0f, 0.5f, l.z * 7.0f), s) - 0.006f * gn(V(l.x * 24.0f, 0.5f, l.z * 24.0f), s + 1)) * 0.8f, std::fmax(std::fabs(l.x) - hx, std::fabs(l.z) - hz)); }

// ---- 抽屉柜：四根立柱夹着横档的框子 ----
static const float DY[5] = {-0.386f, -0.190f, 0.006f, 0.204f, 0.400f};                            // 四格的上下
static const v3 RD = V(0.214f, 0.084f, 0.168f);                          // 一只抽屉的半长半高半深
static const float PULL = 0.272f;                                         // 抽出来多少
static void tray(hit& h, v3 q, v3 r, int id, float eat) {                // 抽屉：前脸厚，三边薄，没有上头。q 的正中是抽屉正中，z 朝前
	put(h, rotten(q, {V(0, 0, r.z - 0.009f), V(r.x, r.y, 0.0095f), 0, 0, 0, id, false, 0.006f}, eat, 772));
	for (float g : {-1.0f, 1.0f}) put(h, rotten(q, {V(g * (r.x - 0.016f), -0.010f, -0.008f), V(r.z - 0.012f, r.y - 0.012f, 0.0072f), Q, 0, 0, id + 1 + (g > 0), false, 0.004f}, eat, 775));
	put(h, board(q, {V(0, -0.010f, -r.z + 0.010f), V(r.x - 0.012f, r.y - 0.014f, 0.0072f), 0, 0, 0, id + 3, false, 0.004f})); put(h, board(q, {V(0, -r.y + 0.012f, 0), V(r.x - 0.014f, 0.0058f, r.z - 0.012f), 0, 0, 0, id + 4, true, 0.003f}));
}
static void ring(hit& h, v3 e, int id, float swing = 0.0f) {              // 抽屉上的铁环，挂在一片圆垫上
	if (len(e) > 0.09f) return;
	put(h, iron(smax(std::sqrt(e.x * e.x + e.y * e.y) - 0.0130f, std::fabs(e.z) - 0.0036f, 0.0015f), e, id, 0.1f)); v3 g = e; g.x += swing * g.y; put(h, iron(std::sqrt(sqr(std::sqrt(sqr(g.x) + sqr(g.y + 0.021f)) - 0.0255f) + sqr(g.z - 0.0055f)) - 0.0044f, e, id + 1, 0.15f));
}
static void cabinet(v3 p, hit& h) {
	v3 l = in_(p, S1); float far = std::fmax(std::fmax(std::fabs(l.x) - R1.x, std::fabs(l.y) - R1.y), std::fmax(-l.z - R1.z, l.z - R1.z - PULL)) - 0.05f; if (far > 0.10f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	const float P = 0.0185f;
	for (int i = 0; i < 4; i++) { float gx = i & 1 ? 1.0f : -1.0f, gz = i & 2 ? 1.0f : -1.0f; hit k = board(l, {V(gx * (R1.x - P), 0.0f, gz * (R1.z - P)), V(R1.y, P, P), 0, 0, Q, 11 + i, false, 0.0055f}); k.deep = 0.95f; put(h, k); }
	for (int j = 0; j < 5; j++) {                                          // 横档：前后各一根，两边各一根；空了的那两格，档子还在
		for (float g : {-1.0f, 1.0f}) { if (j == 3 && g < 0) continue; hit k = board(l, {V(0, DY[j], g * (R1.z - 0.0150f)), V(R1.x - 2 * P + 0.004f, 0.0095f, 0.0135f), 0, 0, j == 3 ? 0.022f : 0.0f, 15 + j * 4 + (g > 0), true, 0.004f}); k.deep = 1.0f; put(h, k); }
		for (float g : {-1.0f, 1.0f}) { hit k = board(l, {V(g * (R1.x - 0.0170f), DY[j], 0), V(R1.z - 2 * P + 0.004f, 0.0110f, 0.0095f), Q, 0, 0, 17 + j * 4 + (g > 0), true, 0.004f}); k.deep = 1.0f; put(h, k); }
	}
	// 顶上两块板，一块烂剩半截，翘着
	put(h, rotten(l, {V(-0.006f, R1.y + 0.004f, -0.086f), V(R1.x + 0.022f, 0.0115f, 0.1040f), 0, 0, 0.004f, 41, true, 0.007f, 0.004f, 0.004f}, 0.014f, 777)); { plank b{V(-0.070f, R1.y + 0.016f, 0.108f), V(0.206f, 0.0115f, 0.0880f), 0.05f, -0.05f, 0.070f, 42, true, 0.007f, -0.010f, -0.005f}; put(h, rotten(l, b, 0.030f, 778)); }
	// 侧板：底下两格还在，上沿烂得长短不齐；上头只剩一条，靠一颗钉子吊着
	for (float g : {-1.0f, 1.0f}) { hit w; wall(w, g > 0 ? V(-l.z, l.y + 0.190f, l.x - R1.x + 0.012f) : V(l.z, l.y + 0.190f, -l.x - R1.x + 0.012f), R1.z - 2 * P + 0.002f, 0.196f, 3, true, g > 0 ? 45 : 48, 0.0065f, 1.15f, 0.80f, 0.004f); w.d = smax(w.d, l.y + 0.010f + 0.030f * (g > 0 ? 1.0f : 0.3f) + rot(V(l.z, l.y * 0.3f, g), 0.085f, 776), 0.002f); put(h, w); }
	put(h, rotten(l, {V(R1.x - 0.010f, 0.262f, -0.080f), V(0.142f, 0.0270f, 0.0062f), Q, 0, Q - 0.23f, 51, false, 0.004f}, 0.016f, 779)); put(h, rotten(l, {V(-0.120f, 0.225f, -R1.z + 0.006f), V(0.176f, 0.0300f, 0.0062f), 0, 0, Q + 0.05f, 52, false, 0.004f}, 0.022f, 780));
	// 最底下那只胀死了，抽不动；第三格那只抽出来，前头往下耷拉
	put(h, rotten(l, {V(0.002f, 0.5f * (DY[0] + DY[1]), R1.z - 0.0110f), V(R1.x - 2 * P + 0.001f, 0.5f * (DY[1] - DY[0]) - 0.0105f, 0.0100f), 0, 0, 0.004f, 53, false, 0.006f, 0.008f, 0.003f}, 0.006f, 781)); ring(h, l - V(0.004f, 0.5f * (DY[0] + DY[1]) + 0.012f, R1.z + 0.002f), 72);
	if (l.y < DY[1] - 0.01f && std::fabs(l.x) < R1.x - 0.02f) { hit c; c.id = 9; c.tone = 0.16f; c.d = std::fmax(brick(l - V(0, 0.5f * (DY[0] + DY[1]), -0.012f), V(R1.x - 0.030f, 0.5f * (DY[1] - DY[0]) - 0.012f, R1.z - 0.020f), 0.002f), -9.0f); c.t = l.x; c.a = l.y; c.b = l.z; put(h, c); }
	v3 q = into(l - V(0.003f, 0.5f * (DY[1] + DY[2]) - 0.0180f, 0.010f + PULL), -0.02f, 0.085f, 0.015f); tray(h, q, RD, 31, 0.006f); ring(h, q - V(0.004f, 0.012f, RD.z + 0.003f), 74, 0.35f);
}
// ---- 头一只：平盖的箱，盖板断了，一头掉进去 ----
static void first_(v3 p, hit& h) {
	v3 l = in_(p, S2); float far = brick(l - V(0, 0.03f, 0), R2 + V(0.03f, 0.08f, 0.03f), 0.0f); if (far > 0.10f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	const float TH = 0.0120f; bool f = l.z > 0, r = l.x > 0; hit w;
	wall(w, f ? V(l.x, l.y, l.z - R2.z) : V(-l.x, l.y, -l.z - R2.z), R2.x, R2.y, 3, false, f ? 141 : 144, TH, 1.10f, 0.85f, 0.006f); if (f) w.d = smax(w.d, l.y - R2.y + 0.052f * bell(l.x - 0.120f, 0.080f) - 0.004f + rot(V(l.x, 0, 0.3f), 0.020f, 783), 0.0025f);
	{ hit s; wall(s, r ? V(-l.z, l.y, l.x - R2.x) : V(l.z, l.y, -l.x - R2.x), R2.z - 0.022f, R2.y - 0.004f, 3, false, r ? 147 : 150, TH, 1.10f, 0.80f, 0.006f); put(w, s); } put(h, w);
	put(h, earth(dirt(l, 0.060f, R2.x - 0.022f, R2.z - 0.022f, 784), p, 98));
	put(h, rotten(l, {V(-0.115f, R2.y + 0.0130f, -0.060f), V(0.168f, 0.0125f, 0.1360f), 0, 0, 0.012f, 56, true, 0.007f, 0.003f, 0.004f}, 0.020f, 787)); put(h, rotten(l, {V(0.070f, R2.y - 0.010f, 0.035f), V(0.215f, 0.0120f, 0.0820f), 0.12f, 0.10f, 0.42f, 57, true, 0.007f, 0.003f, -0.003f}, 0.024f, 788));      // 一块还盖着，一块右头翘起来、左头掉进去了
	for (float g : {-1.0f, 1.0f}) {                                       // 竖着两道铁箍，左边那道断了
		float x = l.x - g * 0.165f - 0.010f; if (std::fabs(x) > 0.06f || l.z < 0) continue; float s = l.z - R2.z, lift = g < 0 ? 0.032f * sqr(step01(-0.02f, -0.12f, l.y)) : 0.0f, end = g < 0 ? -0.095f + 0.012f * gn(V(x * 90.0f, 0.5f, 0), 785) - l.y : -R2.y - l.y;
		put(h, iron(smax(std::fabs(s - 0.0022f - lift) - 0.0026f, std::fmax(std::fabs(x) - 0.0165f - 0.0022f * gn(V(l.y * 26.0f, g, 0), 786), std::fmax(end, l.y - R2.y + 0.004f)), 0.0012f), V(l.y, x, s), 81 + (g > 0), 0.05f)); for (float y : {0.120f, 0.010f}) put(h, nail(l, V(g * 0.165f + 0.010f, y, R2.z + 0.0042f), V(0, 0, 1), 0.0062f, 740 + (int)(y * 100) + (g > 0 ? 30 : 0)));
	}
}
// ---- 第二只：带围板的盖子还扣着，右头陷得深 ----
static const outline LOCK = eye(0.0280f, 0.0380f, -0.0460f), KEY_ = eye(0.0062f, 0.0110f, -0.0160f, 8);
static void second_(v3 p, hit& h) {
	v3 l = in_(p, S3); float far = brick(l, R3 + V(0.03f, 0.03f, 0.03f), 0.0f); if (far > 0.10f || p.y < -0.12f) { h.d = std::fmin(h.d, std::fmax(far - 0.02f, 0.02f)); return; }
	const float LID = 0.078f, G = 0.0075f; hit w; crated(w, l - V(0, 0.5f * (LID - R3.y), 0), {V(R3.x, 0.5f * (LID + R3.y) - 0.001f, R3.z), 0.0115f, 2, 2, 1, false, false, false, 161, 1.05f, 0.80f});
	crated(w, l - V(0, 0.5f * (LID + R3.y) + 0.001f, 0), {V(R3.x + G, 0.5f * (R3.y - LID), R3.z + G), 0.0105f, 1, 1, 3, false, false, false, 201, 1.05f, 0.92f}); { float c = std::fmax(0.0f, 0.045f - (l.x + R3.x + G)), e = std::fmax(0.0f, 0.030f - (R3.y - l.y)); (void)c; (void)e; } put(h, w);
	if (l.z > R3.z - 0.03f && std::fabs(l.x + 0.030f) < 0.09f && l.y > -0.06f) { v3 k = V(l.x + 0.030f, l.y - 0.018f, l.z - R3.z - 0.0008f); float lk = LOCK.at(k.x, k.y), d = smax(lk, std::fabs(k.z) - 0.0032f, 0.0014f); d = smax(d, -std::fmax(KEY_.at(k.x, k.y + 0.013f), 0.0005f - k.z), 0.001f); put(h, iron(d, k, 83, 0.0f)); put(h, iron(brick(V(k.x, l.y - 0.084f, k.z - 0.0095f), V(0.0125f, 0.0520f, 0.0032f), 0.0016f), k, 84, 0.0f)); }      // 锁还锁着
	{ v3 e = l - V(-R3.x - 0.010f, -0.010f, 0.0f); if (len(e) < 0.12f) { put(h, iron(smax(std::sqrt(sqr(e.y) + sqr(e.z)) - 0.0280f, std::fabs(e.x - 0.006f) - 0.0040f, 0.002f), e, 85, 0.0f)); v3 g = e; g.x += 0.010f + 0.06f * g.y; g.y += 0.034f; put(h, iron(std::sqrt(sqr(std::sqrt(sqr(g.z * 0.85f) + sqr(g.y)) - 0.0420f) + sqr(g.x)) - 0.0064f, g, 86, 0.1f)); } }                  // 左头的提环
}
// ---- 第三只：只露一个包铁的角 ----
static void third_(v3 p, hit& h) {
	v3 l = in_(p, S4); float far = brick(l, R4 + V(0.02f, 0.02f, 0.02f), 0.0f); if (far > 0.10f || p.y < -0.12f) { h.d = std::fmin(h.d, std::fmax(far - 0.02f, 0.02f)); return; }
	hit w; crated(w, l, {R4, 0.0120f, 2, 2, 3, false, false, false, 241, 1.10f, 0.82f}); put(h, w); float s = brick(l, R4, 0.006f), a = R4.x - std::fabs(l.x), b = R4.y - l.y, c = R4.z - std::fabs(l.z);      // 角上三面折过来的铁
	float lo = std::fmin(a, std::fmin(b, c)), hi = std::fmax(a, std::fmax(b, c)), m = a + b + c - lo - hi; put(h, iron(smax(std::fabs(s - 0.0024f) - 0.0026f, std::fmax(m - 0.030f, hi - 0.092f - 0.006f * gn(l * 30.0f, 788)), 0.0014f), l, 87, 0.05f));
	if (l.x > 0 && l.z > 0) for (float t : {0.030f, 0.068f}) { put(h, nail(l, V(R4.x - t, R4.y - 0.014f, R4.z + 0.0044f), V(0, 0, 1), 0.0060f, 780 + (int)(t * 100))); put(h, nail(l, V(R4.x - 0.014f, R4.y + 0.0044f, R4.z - t), V(0, 1, 0), 0.0060f, 790 + (int)(t * 100))); }
}
// ---- 草 ----
struct culm { std::vector<v3> q; v3 x, mid; float W, far, L; int id; };
static std::vector<culm> BL;
static void tuft(v3 at, v3 lean, int n, float len0, float len1, float spread, float droop, int seed) {
	for (int i = 0; i < n; i++) {
		int k = seed * 97 + i; float az = 6.2831853f * rnd1(k, 801), out = 0.10f + 0.55f * rnd1(k, 802), L = mix(len0, len1, rnd1(k, 803)); v3 d = norm(V(std::cos(az) * out, 1.0f, std::sin(az) * out) + lean), side = norm(V(std::cos(az + 0.9f), 0, std::sin(az + 0.9f)) * 0.5f + lean * 0.8f + V(std::cos(az), 0, std::sin(az)) * 0.6f);
		culm b; b.L = L; b.W = (0.0032f + 0.0022f * rnd1(k, 804)) * (0.7f + 0.6f * L / 0.4f); b.id = 300 + (int)BL.size() % 60; v3 p = at + V((rnd1(k, 805) - 0.5f) * spread, -0.020f, (rnd1(k, 806) - 0.5f) * spread); b.q = {p}; const int N = 11; float dr = droop * (0.55f + 0.9f * rnd1(k, 807)); bool snap = rnd1(k, 808) < 0.22f;
		for (int j = 1; j <= N; j++) { float u = (j - 0.5f) / N; v3 g = norm(d + (side * 0.85f + V(0, -1.55f, 0)) * (dr * u * u)); if (snap && j >= 8) g = norm(V(side.x * 0.6f, -0.85f, side.z * 0.6f)); p = p + g * (L / N); b.q.push_back(p); }
		b.x = norm(cross(d, side)); b.mid = b.q[N / 2]; b.far = 0; for (v3 e : b.q) b.far = std::fmax(b.far, len(e - b.mid)); b.far += b.W; BL.push_back(b);
	}
}
static float half_(const culm& b, float u) { return std::fmax(0.0008f, b.W * std::fmin(1.0f, 0.55f + 2.2f * u) * std::pow(std::fmax(1.0f - u, 0.0f), 0.62f)); }
static bool plant() {
	tuft(V(-0.232f, 0.055f, 0.055f), V(-0.10f, 0, 0.25f), 13, 0.20f, 0.40f, 0.07f, 0.80f, 3); tuft(V(-0.205f, 0.050f, -0.120f), V(0.02f, 0, 0.05f), 9, 0.30f, 0.52f, 0.07f, 0.70f, 4);                          // 柜子和头一只箱子当中的缝里
	tuft(V(0.372f, 0.040f, 0.040f), V(0.05f, 0, 0.25f), 11, 0.14f, 0.30f, 0.06f, 0.90f, 5); tuft(V(0.372f, 0.040f, -0.150f), V(0.10f, 0, 0.0f), 8, 0.22f, 0.40f, 0.06f, 0.80f, 6);                             // 头一只和第二只当中
	tuft(V(0.915f, 0.030f, 0.060f), V(0.10f, 0, 0.25f), 11, 0.12f, 0.27f, 0.07f, 0.95f, 7); tuft(V(1.390f, 0.012f, 0.030f), V(0.35f, 0, 0.15f), 9, 0.12f, 0.25f, 0.06f, 1.0f, 8);
	tuft(V(-0.800f, 0.030f, -0.020f), V(-0.30f, 0, 0.10f), 9, 0.08f, 0.17f, 0.07f, 0.95f, 9); tuft(out_(V(0.080f, -0.020f, -0.060f), S5), V(0.10f, 0, 0.10f), 12, 0.12f, 0.28f, 0.10f, 1.00f, 10); tuft(V(0.060f, 0.020f, 0.330f), V(0.10f, 0, 0.35f), 6, 0.08f, 0.17f, 0.07f, 1.0f, 11);
	for (const culm& b : BL) { wisp w; w.sides = 4; w.cutoff = false; w.axis = b.x; w.flat = 0.0010f; const int N = (int)b.q.size() - 1; for (float u : {0.0f, 0.20f, 0.42f, 0.60f, 0.76f, 0.90f, 1.0f}) { int i = std::min(N - 1, (int)(u * N)); w.p.push_back(mix(b.q[i], b.q[i + 1], u * N - i)); w.r.push_back(half_(b, u)); } THIN.push_back(w); }
	return true;
}
static const bool PLANTED = plant();
static hit grass(v3 p) {
	hit h; h.mat = OWN; h.d = 9.0f;
	for (const culm& b : BL) {
		float far = len(p - b.mid) - b.far; if (far > 0.010f) { h.d = std::fmin(h.d, far); continue; }
		float best = 9, w0 = 0; int at = 0; const int N = (int)b.q.size() - 1; for (int i = 0; i < N; i++) { v3 d = b.q[i + 1] - b.q[i]; float t = sat(dot(p - b.q[i], d) / dot(d, d)), l = len(p - b.q[i] - d * t); if (l < best) { best = l; at = i; w0 = t; } }
		v3 d = norm(b.q[at + 1] - b.q[at]), s = norm(b.x - d * dot(b.x, d)), n = cross(s, d), e = p - mix(b.q[at], b.q[at + 1], w0); float u = (at + w0) / N, v = dot(e, s), w = dot(e, n) + 0.35f * std::fabs(v), W_ = half_(b, u), g = std::fmax(std::fabs(w) - 0.0010f, std::fabs(v) - W_) * 0.8f; if (g < h.d) { h.d = g; h.id = b.id; h.t = u; h.a = v / b.W; h.b = w; }
	}
	return h;
}
// 一截烂断的绳，软塌塌贴在头一只箱子的盖板上
static v3 F_(float x, float y, float z) { return out_(V(x, y, z), S2); }
static const float LT = R2.y + 0.0255f + 0.0075f;
static const strand CORD = lay({F_(-0.203f, -0.012f, R2.z + 0.0125f), F_(-0.206f, 0.050f, R2.z + 0.0085f), F_(-0.200f, R2.y - 0.010f, R2.z + 0.0085f), F_(-0.192f, R2.y + 0.016f, 0.0890f), F_(-0.180f, LT, 0.0600f), F_(-0.140f, LT, 0.0060f), F_(-0.150f, LT, -0.0500f), F_(-0.112f, LT, -0.1050f), F_(-0.060f, LT + 0.001f, -0.1500f), F_(-0.040f, LT - 0.006f, -0.1960f), F_(-0.036f, R2.y - 0.030f, -0.2060f)}, 0.0070f, 101, 0.72f, 1.0f, false, 7);
static bool sew() { THIN.push_back(thread(CORD, 0.0022f, 5)); return true; }
static const bool SEWN_ = sew();
// 泥：薄薄一层，贴着每只箱子的脚往上爬一点，中间是平的，不堆成包
static float hug(v3 p, const seat& s, v3 r) { v3 l = in_(V(p.x, 0.02f, p.z), s); return std::fmax(std::fabs(l.x) - r.x, std::fabs(l.z) - r.z); }
static float land(float x, float z, v3 p) {
	float a = std::fmin(std::fmin(hug(p, S1, V(R1.x, 0, R1.z)), hug(p, S2, R2)), std::fmin(hug(p, S3, R3), hug(p, S4, R4))), rag = 0.050f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 789) + 0.022f * gn(V(x * 14.0f, 2.5f, z * 14.0f), 793), edge = step01(0.190f, 0.015f, a + rag);
	float gone = 0.040f * step01(-0.70f, -0.88f, x + 0.3f * rag) + 0.034f * bell(x + 0.420f, 0.055f) + 0.032f * bell(x - 0.370f, 0.050f) + 0.030f * bell(x - 0.905f, 0.045f) + 0.046f * step01(1.36f, 1.47f, x);      // 左脚那头压进地里，边上断成几截
	return 0.024f * edge + 0.030f * step01(0.085f, 0.0f, a) * (1.0f + 0.6f * gn(V(x * 8.0f, 1.5f, z * 8.0f), 790)) + 0.009f * edge * gn(V(x * 17.0f, 0.5f, z * 17.0f), 791) - 0.030f * (1.0f - edge) - 0.004f - gone;
}
static void build(v3 p, hit& h) {
	cabinet(p, h); first_(p, h); second_(p, h); third_(p, h);
	{ v3 q = in_(p, S5); float far = brick(q, RD + V(0.02f, 0.02f, 0.02f), 0.0f); if (far < 0.10f) { tray(h, q, V(RD.x, RD.y, RD.z), 36, 0.024f); put(h, earth(dirt(q, -0.012f, RD.x - 0.020f, RD.z - 0.016f, 792), p, 97)); } else h.d = std::fmin(h.d, far - 0.02f); }
	if (!NO_THIN) { put(h, rope(p, CORD)); put(h, grass(p)); }
	if (p.y < 0.16f) put(h, earth((p.y - land(p.x, p.z, p)) * 0.70f, p, 95));
}
extern "C" void prepare() { cast_thin(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float own_in(v3 p, const hit& q) { return q.id >= 300 ? 0.0004f * step01(0.12f, 0.02f, std::fabs(q.a)) : case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	if (q.id < 300) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); return; }
	float dry = step01(0.35f, 0.75f, q.t + 0.8f * (rnd1(q.id, 809) - 0.5f)); a = mix(V(0.085f, 0.098f, 0.052f), V(0.235f, 0.205f, 0.135f), dry) * (0.80f + 0.4f * rnd1(q.id, 810) + 0.5f * step01(0.15f, 0.03f, std::fabs(q.a))) * mix(1.0f, 0.5f, cave); rough = 0.70f; damp = 0.35f;
}
static float soak(v3 p) { return 0.7f * step01(0.36f, 0.05f, p.y + 0.10f * gn(p * V(5, 3, 5), 818)); }
static float moss_(v3 p, v3 n, float amount) { return amount * step01(-0.05f, 0.45f, n.y + 0.35f * gn(p * 9.0f, 838)) * step01(0.02f, 0.30f, gn(p * V(6, 5, 6), 839) + 0.45f * gn(p * V(19, 15, 19), 840)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	v3 l = in_(p, S2), m = in_(p, S3), k = in_(p, S1);
	if (q.mat == WOOD && q.id >= 141 && q.id < 144) { for (float g : {-1.0f, 1.0f}) rust(c, l.x - g * 0.165f - 0.010f, (g < 0 ? -0.090f : 0.150f) - l.y, g < 0 ? 0.10f : 0.24f, 0.026f, 0.75f, l + V(g, 0, 0)); }                    // 断了的那道铁箍，锈印还在板上接着往下
	if (q.mat == WOOD && q.id >= 161 && q.id < 240 && m.z > R3.z - 0.012f) rust(c, m.x + 0.030f, 0.0f - m.y, 0.11f, 0.018f, 0.8f, m);
	if (q.mat == WOOD && q.id >= 53 && q.id < 54) rust(c, k.x - 0.004f, 0.5f * (DY[0] + DY[1]) - 0.030f - k.y, 0.055f, 0.016f, 0.7f, k);
	if (q.mat == WOOD) {
		float grey = step01(-0.10f, 0.35f, gn(p * V(5, 4, 5), 841)); c.alb = c.alb * mix(0.86f, 1.10f, grey);                                                                                             // 晒雨淋得一块灰一块黑
		float a = moss_(p, n, q.id >= 41 && q.id <= 42 ? 0.35f : 0.75f) * step01(0.52f, 0.20f, p.y); c.alb = mix(c.alb, moss_tone(p, 0.0f, 0.0f), a); c.rough = mix(c.rough, 0.97f, a); c.damp = mix(c.damp, 0.35f, a);      // 苔从底下往上爬，盖板上斑斑点点
	}
	if (q.mat == WOOD || q.mat == IRON) splash(p, n, c, 0.12f, 0.6f);
}
#include "goods_end.hpp"
