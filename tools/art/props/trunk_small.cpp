// 小提箱：孩子自己的。几块长短不齐的旧板子钉的，两头穿了根绳当提手，攥的那截缠着布，耷拉向一边。
// 靠左勒了一道绳，前头打的活扣松了一半。盖子没合严，一只袖子夹在外头，拖到地上。
#include "core.hpp"
static const box BOX{V(-0.29f, -0.03f, -0.25f), V(0.42f, 0.44f, 0.36f)};
static const float CELL = 0.0033f, LOW = 0.08f;
#define SEWN
#include "goods.hpp"

static const float HX = 0.200f, HZ = 0.128f, HY = 0.232f, TH = 0.017f, Q = 1.5707963f;
static inline v3 local(v3 p) { return into(p - V(0.0f, -0.012f, 0.0f), -0.10f, 0.010f, 0.016f); }
static const v3 LC = V(0.0f, HY, -HZ);                                        // 盖子绕着后沿抬起来一点
static inline v3 lid_of(v3 q) { q = q - LC; float a = 0.050f, r = 0.030f; v3 k = V(q.x, std::cos(a) * q.y - std::sin(a) * q.z, std::sin(a) * q.y + std::cos(a) * q.z); return V(k.x * std::cos(r) + k.y * std::sin(r), -k.x * std::sin(r) + k.y * std::cos(r), k.z); }
static const plank PL[] = {
	{V(-0.004f, 0.0790f, HZ - TH / 2), V(HX + 0.006f, 0.0790f, TH / 2), 0, 0, 0.006f, 11, false, 0.004f, 0.002f, 0, 1.0f, 1.05f}, {V(0.004f, 0.1955f, HZ - TH / 2 + 0.002f), V(HX - 0.002f, 0.0355f, TH / 2), 0, 0, -0.010f, 12, false, 0.004f, 0, 0, 1.2f, 0.72f},
	{V(0.0f, 0.1150f, -HZ + TH / 2), V(HX, 0.1150f, TH / 2), 0, 0, 0, 13, false, 0.004f, 0, 0, 1.0f, 0.95f},
	{V(HX - TH / 2 - 0.004f, 0.0600f, 0.0f), V(HZ - TH, 0.0600f, TH / 2), Q, 0, 0, 14, false, 0.004f, 0, 0, 1.0f, 0.85f}, {V(HX - TH / 2 - 0.004f, 0.1760f, 0.0f), V(HZ - TH, 0.0540f, TH / 2), Q, 0, 0.012f, 15, false, 0.004f, 0, 0, 1.1f, 1.15f},
	{V(-HX + TH / 2 + 0.004f, 0.1150f, 0.0f), V(HZ - TH, 0.1150f, TH / 2), Q, 0, 0, 16, false, 0.004f, 0, 0, 1.0f, 1.0f}};
static const plank TOPS[] = {
	{V(-0.004f, 0.0110f, 0.060f), V(HX + 0.016f, 0.0092f, 0.0640f), 0, 0, 0, 21, true, 0.005f, 0.002f, 0.002f, 1.0f, 1.10f}, {V(0.006f, 0.0105f, 0.196f), V(HX + 0.009f, 0.0092f, 0.0690f), 0.012f, 0, 0.004f, 22, true, 0.006f, 0.0f, 0.003f, 1.2f, 0.85f}};

static const float R = 0.0088f;
// 提手：两头从侧板的眼里穿出来，里头打了疙瘩；松着，往后塌，中间拱起来
static const strand GRIP = lay({V(-HX + 0.030f, 0.176f, -0.010f), V(-HX - 0.006f, 0.177f, -0.010f), V(-HX - 0.026f, 0.196f, -0.012f), V(-HX - 0.026f, 0.236f, -0.016f), V(-0.176f, 0.292f, -0.022f), V(-0.110f, 0.334f, -0.030f), V(-0.030f, 0.352f, -0.036f), V(0.050f, 0.350f, -0.036f), V(0.128f, 0.322f, -0.030f), V(0.190f, 0.276f, -0.022f), V(HX + 0.028f, 0.226f, -0.014f), V(HX + 0.022f, 0.186f, -0.050f), V(HX - 0.004f, 0.177f, -0.060f), V(HX - 0.040f, 0.176f, -0.060f)}, 0.0098f, 41, 1.0f);
static const float XT = -0.098f;                                             // 勒的那道绳在哪
static const strand WIDE = route({V(XT, -0.02f, HZ + 0.006f), V(XT + 0.002f, HY + 0.004f, HZ + 0.019f), V(XT + 0.003f, HY + 0.040f, HZ + 0.014f), V(XT + 0.004f, HY + 0.0365f, 0.02f), V(XT + 0.004f, HY + 0.0300f, -HZ - 0.006f), V(XT + 0.004f, HY - 0.010f, -HZ - 0.008f), V(XT, -0.02f, -HZ - 0.006f)}, 0.013f, R, 42, false, 0.002f, 1.1f);
static const v3 K0 = V(XT + 0.004f, 0.196f, HZ + 0.016f);                     // 活扣打在前脸上
static const strand KNOT_ = trefoil(K0, V(0.10f, 0.20f, 1.0f), V(0.3f, 1.0f, 0), 0.0225f, R, 43, 1.1f, 0.62f, 0.5f);
static const strand LOOP1 = lay({K0 + V(-0.006f, 0.000f, 0.008f), K0 + V(-0.030f, 0.006f, 0.020f), K0 + V(-0.058f, -0.012f, 0.020f), K0 + V(-0.074f, -0.050f, 0.010f), K0 + V(-0.066f, -0.086f, 0.004f), K0 + V(-0.044f, -0.084f, 0.006f), K0 + V(-0.024f, -0.046f, 0.012f), K0 + V(-0.004f, -0.006f, 0.012f)}, R, 44, 1.1f);
static const strand END1 = lay({K0 + V(0.004f, -0.004f, 0.010f), K0 + V(0.020f, -0.014f, 0.022f), K0 + V(0.034f, -0.048f, 0.010f), K0 + V(0.030f, -0.100f, 0.002f), K0 + V(0.036f, -0.150f, 0.003f), K0 + V(0.050f, -0.180f, 0.016f), K0 + V(0.078f, -0.187f, 0.052f), K0 + V(0.118f, -0.186f, 0.066f)}, R * 0.95f, 46, 1.05f, 1.1f), END2 = lay({K0 + V(0.004f, 0.004f, 0.010f), K0 + V(0.024f, 0.010f, 0.020f), K0 + V(0.042f, -0.008f, 0.016f), K0 + V(0.050f, -0.036f, 0.006f)}, R * 0.95f, 47, 1.05f, 1.1f);

// 袖子：上头夹在右边的缝里，顺着侧板垂下来，袖口搭在地上
static const int NX = 44, NY = 54;
static const float SP = 0.0070f;
static float solid(v3 q) { return smax(brick(q - V(0, HY * 0.5f - 0.01f, 0), V(HX - 0.002f, HY * 0.5f + 0.01f, HZ), 0.004f), -9.0f, 0.001f); }
static void sleeve() {
	sheet c; c.stiff = 0.16f; c.thick = 0.0064f; c.stretch = 0.5f; c.rub = 0.55f; c.floor_y = 0.006f;
	c.flat(NX, NY, SP, V(0, 0, 0), V(1, 0, 0), V(0, 0, 1));
	for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) {
		float u = i / (NX - 1.0f) - 0.5f, a = u * 6.2831853f * 0.94f, w = 0.058f, t = j * SP;                 // 一根压扁的筒子，缝在后头
		c.x[c.id(i, j)] = V(HX + 0.022f + 0.010f * std::cos(a) + 0.16f * std::fmax(t - 0.02f, 0.0f), HY + 0.004f - 0.90f * t, 0.036f + w * std::sin(a) * 0.98f + 0.10f * t);
	}
	c.q = c.x;
	std::vector<v3> hold(NX);
	for (int i = 0; i < NX; i++) { float u = i / (NX - 1.0f) - 0.5f, a = u * 6.2831853f * 0.94f; hold[i] = V(HX - 0.004f + 0.0036f * std::cos(a), HY + 0.004f, 0.036f + 0.054f * std::sin(a) + 0.004f * std::sin(a * 5.0f)); }
	c.fall(2200, solid, [&](int t) {
		float k = sat(t / 400.0f);
		for (int j = 0; j < 3; j++) for (int i = 0; i < NX; i++) { int m = c.id(i, j); c.w[m] = 0.0f; v3 to = hold[i] + V(j == 0 ? -0.006f : j == 1 ? 0.002f : 0.010f, j == 2 ? -0.003f : 0.0f, 0); c.x[m] = c.x[m] + (to - c.x[m]) * (0.02f + 0.98f * k * k); }
		if (t == 1500) c.damp = 0.98f;
	});
	CLOTH_.add(c); CLOTH_.take(0.0030f, 0.0027f);
}
static float stitched(const hit& q) { if (q.id != 1) return 0.0f; float e = (NY - 1) * SP - q.a, f = q.t / 0.009f; f = std::fabs(f - std::floor(f) - 0.5f); return -0.0012f * step01(0.024f, 0.022f, e) + 0.0014f * bell(e - 0.026f, 0.0016f) - 0.0009f * bell(e - 0.021f, 0.0014f) * step01(0.30f, 0.20f, f); }

static void build(v3 p, hit& h) {
	v3 q = local(p);
	float shell = brick(q - V(0, 0.12f, 0), V(HX + 0.02f, 0.16f, HZ + 0.02f), 0.0f);
	hit w;
	if (shell > 0.10f) w.d = shell - 0.02f;
	else {
		for (const plank& b : PL) put(w, board(q, b));
		v3 l = lid_of(q); for (const plank& b : TOPS) put(w, board(l, b));
		hit core; core.id = 9; core.tone = 0.12f; core.d = brick(q - V(0, HY * 0.5f, 0), V(HX - 0.022f, HY * 0.5f - 0.004f, HZ - 0.019f), 0.002f); core.t = q.x; core.a = q.y; core.b = q.z; put(w, core);
	}
	float rp = 9.0f;
	for (const strand* s : {&WIDE}) { hit k = rope(q, *s); rp = std::fmin(rp, k.d); put(h, k); }
	for (const strand* s : {&KNOT_, &LOOP1, &END1, &END2}) put(h, rope(q, *s));
	{   // 提手，攥的那截缠着布条
		hit k = rope(q, GRIP); put(h, k);
		float t = k.t - 0.5f * k.L + 0.01f;
		if (std::fabs(t) < 0.10f && k.d < 0.05f) { float v = k.t / 0.024f + k.a / 6.2831853f, f = v - std::floor(v); hit c = k; c.mat = CLOTH; c.id = 3; c.tone = 0.55f; c.d = smax(k.d - 0.0030f - 0.0034f * f - 0.0012f * gn(V(k.a * 1.5f, k.t * 60.0f, 0.5f), 744), std::fabs(t) - 0.066f, 0.003f) * 0.8f; c.t = k.a * 0.012f; c.a = k.t; put(h, c); }
		for (v3 e : {V(-HX - 0.001f, 0.177f, -0.010f), V(HX + 0.000f, 0.177f, -0.060f)}) cut(w, std::sqrt(sqr(q.y - e.y) + sqr(q.z - e.z)) - 0.0125f + (std::fabs(q.x - e.x) > 0.022f ? 9.0f : 0.0f), 0.002f);
	}
	if (rp < 0.03f) w.d = smax(w.d, -(rp - 0.0012f), 0.004f);
	put(h, w);
	if (shell < 0.05f) {
		for (int i = 0; i < 2; i++) for (int j = 0; j < 3; j++) { float s = i ? 1.0f : -1.0f; put(h, nail(q, V(s * (HX - 0.012f - 0.004f * rnd1(j + i * 5, 731)), 0.035f + 0.082f * j, HZ + (j == 2 ? 0.0030f : 0.0010f)), V(0, 0, 1), 0.0058f, 801 + i * 10 + j)); }
		v3 l = lid_of(q); for (int i = 0; i < 4; i++) put(h, nail(l, V((i % 2 ? 1 : -1) * (HX - 0.020f), 0.0200f, i < 2 ? 0.060f : 0.196f), V(0, 1, 0), 0.0058f, 821 + i));
	}
	if (off_box(q, V(HX - 0.03f, -0.03f, -0.14f), V(HX + 0.16f, HY + 0.03f, 0.18f)) < 0.0025f) {
		hit c = cloth(q, CLOTH_, 1, 0.95f);
		if (std::fabs(c.d) < 0.008f && c.a > 0) cut(c, (NY - 1) * SP - c.a - 0.003f, 0.0015f);
		put(h, c);
	}
	float away = len(V(std::fmax(std::fabs(q.x) - HX, 0.0f), 0, std::fmax(std::fabs(q.z) - HZ, 0.0f)));
	if (p.y < 0.07f && away < 0.14f) put(h, silt(p, away - 0.004f, 0.014f, 0.060f, 95));
}
extern "C" void prepare() { sleeve(); cast(1.5f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return step01(0.065f, 0.012f, p.y + 0.03f * gn(p * V(9, 3, 9), 818)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n;
	if (q.mat == WOOD && q.id >= 11 && q.id < 30 && q.id != 13) {                // 旧板子上原来的钉眼，锈印子拖下来一点
		cell w = worley(V(q.t * 9.0f, q.a * 14.0f, q.id), 823); if (rnd(w.id) < 0.40f) { float d = len(V((q.t * 9.0f - w.at.x) / 9.0f, (q.a * 14.0f - w.at.y) / 14.0f, 0)); c.alb = c.alb * mix(1.0f, 0.15f, step01(0.0036f, 0.0024f, d)); c.alb = mix(c.alb, V(0.13f, 0.075f, 0.045f), 0.5f * bell(d, 0.010f)); }
	}
	if (q.mat == CLOTH && q.id == 1) {                                                      // 袖口一道深色的边，拖在地上的地方吸了泥水
		float e = (NY - 1) * SP - q.a; c.alb = c.alb * mix(1.0f, 0.45f, step01(0.024f, 0.022f, e));
		float mud = step01(0.050f, 0.012f, p.y + 0.02f * gn(p * 40.0f, 824)); c.alb = mix(c.alb, V(0.10f, 0.084f, 0.064f), 0.7f * mud);
	}
}
#include "goods_end.hpp"
