// 泡散的箱：在水里泡过又搁浅的。前脸那块板掉下来趴在地上，盖子只剩一边合页吊着，往后仰；里头衣裳还一件一件叠着，最上头那件淌出来搭在箱沿上。
#include "core.hpp"
static const box BOX{V(-0.62f, -0.03f, -0.52f), V(0.64f, 0.66f, 0.66f)};
static const float CELL = 0.0044f, LOW = 0.20f;
#define SEWN
#include "goods.hpp"

static const float HX = 0.420f, HZ = 0.240f, HY = 0.350f, TH = 0.022f, Q = 1.5707963f;
static inline v3 local(v3 p) { return into(p - V(0.0f, -0.050f, 0.0f), 0.16f, 0.055f, 0.042f); }       // 往后、往右沉
static const plank PL[] = {
	{V(0.0f, 0.0900f, -HZ + TH / 2), V(HX, 0.0900f, TH / 2), 0, 0, 0, 11, false, 0.006f, 0, 0, 1.4f, 0.85f}, {V(0.004f, 0.2680f, -HZ + TH / 2), V(HX - 0.006f, 0.0840f, TH / 2), 0, 0.02f, 0, 12, false, 0.006f, 0, 0, 1.6f, 0.95f},
	{V(HX - TH / 2, 0.0850f, 0.0f), V(HZ, 0.0850f, TH / 2), Q, 0, 0, 13, false, 0.006f, 0, 0, 1.5f, 0.9f}, {V(HX - TH / 2 + 0.010f, 0.2560f, 0.004f), V(HZ - 0.004f, 0.0820f, TH / 2), Q, 0.09f, -0.02f, 14, false, 0.006f, 0.006f, 0, 1.6f, 1.1f},          // 右头上面那块往外撇了
	{V(-HX + TH / 2, 0.0900f, 0.0f), V(HZ, 0.0900f, TH / 2), Q, 0, 0, 15, false, 0.006f, 0, 0, 1.4f, 0.9f}, {V(-HX + TH / 2, 0.2400f, -0.050f), V(HZ - 0.052f, 0.0560f, TH / 2), Q, 0, 0.03f, 16, false, 0.006f, 0, 0, 1.6f, 1.0f},
	{V(0.0f, 0.0240f, HZ - TH / 2), V(HX - 0.004f, 0.0250f, TH / 2), 0, 0, 0.010f, 17, false, 0.007f, 0.004f, 0, 1.6f, 0.85f}};                                                                                                                             // 前脸只剩底下一窄条
static const plank FELL{V(-0.060f, 0.040f, 0.420f), V(0.400f, 0.0120f, 0.1080f), 0.10f, -0.150f, 0.030f, 21, true, 0.007f, 0.012f, -0.007f, 1.6f, 1.0f};           // 掉下来的前脸，一边搭在底条上（世界里的）
static inline v3 lid_of(v3 q) { q = q - V(-0.040f, HY + 0.016f, -HZ - 0.010f); q = roty(q, 0.10f); float a = -1.92f; v3 k = V(q.x, std::cos(a) * q.y - std::sin(a) * q.z, std::sin(a) * q.y + std::cos(a) * q.z); float r = -0.10f; return V(k.x * std::cos(r) + k.y * std::sin(r), -k.x * std::sin(r) + k.y * std::cos(r), k.z); }
static const plank LID[] = {{V(0.010f, 0.0f, 0.085f), V(HX + 0.010f, 0.0110f, 0.0800f), 0, 0, 0, 31, true, 0.007f, 0.004f, 0.004f, 1.4f, 0.95f}, {V(-0.004f, 0.001f, 0.262f), V(HX - 0.010f, 0.0110f, 0.0880f), 0.014f, 0, 0.004f, 32, true, 0.007f, -0.003f, 0.006f, 1.6f, 1.08f},
	{V(0.300f, 0.022f, 0.175f), V(0.165f, 0.0110f, 0.0260f), Q, 0, 0, 33, true, 0.005f, 0, 0, 1.0f, 0.8f}, {V(-0.290f, 0.022f, 0.175f), V(0.168f, 0.0110f, 0.0260f), Q, 0, 0.02f, 34, true, 0.005f, 0, 0, 1.0f, 0.8f}};

// 叠着的衣裳：一摞，每件折成几层，泡涨了又干了，边不齐
struct fold { float x, z, y, hx, hz, h; int n, id; float tone, yaw; };
static const fold PILE[] = {{-0.185f, 0.010f, 0.022f, 0.176f, 0.182f, 0.066f, 4, 61, 0.62f, 0.02f}, {-0.178f, 0.004f, 0.088f, 0.170f, 0.176f, 0.052f, 3, 62, 1.00f, -0.03f}, {-0.186f, 0.012f, 0.140f, 0.172f, 0.180f, 0.046f, 3, 63, 0.45f, 0.04f},
	{0.186f, 0.004f, 0.022f, 0.172f, 0.184f, 0.084f, 5, 64, 0.80f, -0.02f}, {0.182f, 0.010f, 0.106f, 0.176f, 0.176f, 0.056f, 3, 65, 0.52f, 0.05f}, {0.176f, 0.000f, 0.162f, 0.164f, 0.170f, 0.052f, 3, 66, 0.90f, -0.05f}};
static hit cloths(v3 q, const fold& f) {
	hit h; h.mat = CLOTH; h.id = f.id; h.tone = f.tone;
	v3 l = roty(q - V(f.x, f.y, f.z), f.yaw); float far = brick(l - V(0, f.h * 0.5f, 0), V(f.hx, f.h * 0.5f, f.hz), 0.004f); if (far > 0.03f) { h.d = far - 0.006f; return h; }
	float sag = 0.013f * gn(V(l.x * 5.0f, f.id, l.z * 5.0f), 731) + 0.008f * (sqr(l.x / f.hx) - 0.4f), y = l.y - sag * (l.y / f.h), t = f.h / f.n, k = clampf(std::floor(y / t), 0.0f, f.n - 1.0f), e = y - (k + 0.5f) * t;
	float in = 0.010f * gn(V(k * 3.3f + f.id, l.x * 4.0f, l.z * 4.0f), 732);                         // 每层进出不一样；边是对折的圆边
	v3 r = V(f.hx - 0.004f + in, t * 0.50f, f.hz - 0.004f + 1.2f * in); float ro = t * 0.48f;
	h.d = (len(V(std::fmax(std::fabs(l.x) - r.x + ro, 0.0f), std::fmax(std::fabs(e) - r.y + ro, 0.0f), std::fmax(std::fabs(l.z) - r.z + ro, 0.0f))) - ro + 0.0010f) * 0.85f;
	h.t = l.x + 0.3f * k; h.a = std::fabs(l.x) > r.x - 0.004f || std::fabs(l.z) > r.z - 0.004f ? l.z + e : l.z; h.b = e;
	return h;
}
// 最上头那件：摊开的，从前沿淌出来搭到掉下来的板子上
static const int NX = 58, NY = 74;
static const float SP = 0.0088f;
static float solid(v3 q) {
	float d = 9.0f;
	for (const fold& f : PILE) d = std::fmin(d, brick(roty(q - V(f.x, f.y + f.h * 0.5f, f.z), f.yaw), V(f.hx, f.h * 0.5f, f.hz), 0.012f));
	for (const plank& b : PL) d = std::fmin(d, brick(into(q - b.c, b.yaw, b.pitch, b.roll), b.r, 0.006f));
	v3 w = q; {   // 趴在地上的板子写的是世界里的位置，换过来
		float c = std::cos(0.042f), s = std::sin(0.042f); w = V(c * w.x - s * w.y, s * w.x + c * w.y, w.z); c = std::cos(0.055f); s = std::sin(0.055f); w = V(w.x, c * w.y - s * w.z, s * w.y + c * w.z); w = roty(w, -0.16f) + V(0, -0.050f, 0); }
	d = std::fmin(d, brick(into(w - FELL.c, FELL.yaw, FELL.pitch, FELL.roll), FELL.r, 0.006f));
	return std::fmin(d, w.y - 0.002f);
}
static void spill() {
	sheet c; c.stiff = 0.14f; c.thick = 0.0072f; c.stretch = 0.5f; c.rub = 0.70f; c.floor_y = -0.2f;
	float a = 0.42f; v3 ex = V(std::cos(a), 0, std::sin(a)), ez = V(-std::sin(a), 0, std::cos(a));
	c.flat(NX, NY, SP, V(0.215f, 0.300f, 0.150f) - ex * (NX * SP * 0.5f) - ez * (NY * SP * 0.46f), ex, ez);
	for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) { v3& p = c.x[c.id(i, j)]; p.y += 0.035f * std::sin(i * 0.28f + 0.05f * j) + 0.020f * gn(V(i * 0.09f, j * 0.09f, 0.5f), 733); p.x += (p.x - 0.215f) * -0.22f; }        // 先揉一把，落下去才有褶
	c.q = c.x;
	c.fall(2000, solid, [&](int t) { if (t == 1300) c.damp = 0.982f; });
	CLOTH_.add(c); CLOTH_.take(0.0034f, 0.0030f);
}
static float stitched(const hit& q) { if (q.id != 1) return 0.0f; float e = std::fmin(std::fmin(q.t, (NX - 1) * SP - q.t), std::fmin(q.a, (NY - 1) * SP - q.a)); return -0.0011f * step01(0.016f, 0.014f, e) + 0.0010f * bell(e - 0.017f, 0.0014f); }

static void build(v3 p, hit& h) {
	v3 q = local(p);
	hit w;
	float shell = brick(q - V(0, HY * 0.5f, 0), V(HX + 0.04f, HY * 0.5f + 0.03f, HZ + 0.04f), 0.0f);
	if (shell > 0.10f) w.d = shell - 0.03f;
	else {
		for (const plank& b : PL) { hit k = board(q, b); k.deep = 1.7f; if (b.id == 16 || b.id == 17 || b.id == 14) cut(k, std::fmin(k.L - std::fabs(k.t), 0.05f) - 0.014f - 0.016f * gn(V(k.a * 40.0f, b.id, k.t * 8.0f), 734), 0.003f); put(w, k); }
		hit bed; bed.id = 18; bed.d = brick(q - V(0, 0.012f, 0), V(HX - 0.02f, 0.011f, HZ - 0.02f), 0.002f); bed.t = q.x; bed.a = q.z; bed.b = q.y; bed.L = HX; bed.W = HZ; put(w, bed);
	}
	put(h, w);
	{ v3 l = lid_of(q); if (brick(l - V(0, 0, 0.17f), V(HX + 0.03f, 0.05f, 0.20f), 0) < 0.10f) for (const plank& b : LID) { hit k = board(l, b); k.deep = 1.6f; if (b.id == 32) cut(k, dot(V(l.x + 0.36f, 0, l.z - 0.30f), norm(V(1, 0, -1.3f))) + 0.010f * gn(V(l.x * 60.0f, l.y * 80.0f, l.z * 14.0f), 735), 0.002f); put(h, k); } else { hit k; k.d = brick(l - V(0, 0, 0.17f), V(HX + 0.03f, 0.05f, 0.20f), 0) - 0.03f; put(h, k); } }
	{ hit k = board(p, FELL); k.deep = 1.7f; put(h, k); }
	if (shell < 0.04f) for (const fold& f : PILE) put(h, cloths(q, f));
	hit c = cloth(q, CLOTH_, 1, 0.86f);
	if (std::fabs(c.d) < 0.008f && c.t + c.a > 0) { cut(c, std::fmin(c.t, (NX - 1) * SP - c.t) - 0.004f - 0.003f * gn(V(c.a * 40.0f, 0.5f, 0), 736), 0.0015f); cut(c, std::fmin(c.a, (NY - 1) * SP - c.a) - 0.004f - 0.003f * gn(V(c.t * 40.0f, 3.5f, 0), 737), 0.0015f); }
	put(h, c);
	if (shell < 0.05f) {                                                        // 铁件：后头两片合页（一片撕脱了），前脸留在底条上的锁鼻子
		v3 l = q - V(-0.250f, HY - 0.040f, -HZ + TH); if (len(l) < 0.12f) put(h, iron(smax(std::fmax(std::fabs(l.x) - 0.020f, std::fabs(l.y) - 0.048f), std::fabs(l.z - 0.002f) - 0.0034f, 0.002f), q, 71));
		for (float x : {-0.30f, 0.02f, 0.33f}) for (float s : {-1.0f, 1.0f}) if (std::fabs(q.x - x) < 0.04f) put(h, nail(q, V(x, 0.024f + 0.012f * s, HZ + 0.0010f), V(0, 0, 1), 0.0066f, 800 + (int)(x * 100) + (int)s));
	}
	// 半边埋在淤泥里：右后头高
	float away = len(V(std::fmax(std::fabs(q.x) - HX, 0.0f), 0, std::fmax(std::fabs(q.z) - HZ, 0.0f)));
	if (p.y < 0.16f && away < 0.24f) put(h, silt(p, away - 0.006f, mix(0.022f, 0.075f, step01(-0.35f, 0.40f, p.x - 0.4f * p.z)), 0.150f, 95));
	{ v3 l = into(p - FELL.c, FELL.yaw, FELL.pitch, FELL.roll); float o = len(V(std::fmax(std::fabs(l.x) - FELL.r.x, 0.0f), 0, std::fmax(std::fabs(l.z) - FELL.r.z, 0.0f))); if (p.y < 0.06f && o < 0.12f && p.z > 0.40f) put(h, silt(p, o - 0.002f, 0.016f, 0.060f, 96)); }
}
extern "C" void prepare() { spill(); cast(1.6f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { v3 q = local(p); return step01(0.27f, 0.10f, q.y + 0.05f * gn(q * V(6, 2, 6), 818) + 0.02f * gn(q * V(24, 6, 24), 819)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n; v3 l = local(p);
	if (q.mat == WOOD) {                                                      // 泡过的水线：一道一道白碱
		for (int i = 0; i < 3; i++) c.alb = mix(c.alb, V(0.40f, 0.39f, 0.36f), 0.45f * bell(l.y - 0.262f - 0.022f * i - 0.006f * gn(V(l.x * 6.0f, i, l.z * 6.0f), 820), 0.0040f) * sat(0.5f + gn(p * 45.0f, 821)));
	}
	if (q.mat == CLOTH) {
		if (q.id == 1) { float e = std::fmin(std::fmin(q.t, (NX - 1) * SP - q.t), std::fmin(q.a, (NY - 1) * SP - q.a)); c.alb = c.alb * mix(1.0f, 0.70f, step01(0.017f, 0.015f, e)); }
		float mold = step01(0.18f, 0.42f, gn(p * 16.0f, 822) + 0.5f * gn(p * 50.0f, 823)); c.alb = c.alb * mix(1.0f, 0.55f, mold * 0.7f);        // 霉点子
		if (q.id > 60) c.alb = c.alb * mix(0.55f, 1.0f, step01(-0.008f, 0.004f, std::fabs(q.b) * -1.0f + 0.006f));
	}
}
#include "goods_end.hpp"
