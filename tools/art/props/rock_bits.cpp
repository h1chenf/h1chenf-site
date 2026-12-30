// 零散小石六件，摆成一排一起做，写文件时拆开：摔成两半的圆石头、一头利的石劈、一身窝的疙瘩、起了层的薄片、一摊碴子、担在碎块上的石条。
// 跟第一批的三块散石（倒下的石刃、方块、薄片）不重。底是封上的，能翻着摆。每件都有一面老皮、一面断口，不是六块一样的疙瘩。
#include "core.hpp"
static const box BOX = {{-1.56f, -0.05f, -0.30f}, {1.60f, 0.36f, 0.32f}};
#include "erode.hpp"

static const float AT[] = {-1.300f, -0.790f, -0.350f, 0.080f, 0.630f, 1.240f}, CUT[] = {-1.050f, -0.560f, -0.150f, 0.330f, 0.940f};
static int who(v3 p) { int k = 0; while (k < 5 && p.x > CUT[k]) k++; return k; }
static inline v3 own(v3 p, int k) { return p - V(AT[k], 0, 0); }

// 一：圆石头，河里滚圆的，摔成两半。一半断面朝右上立着，一半翻过去扣着
static const v3 EGG = {0.150f, 0.092f, 0.112f};
static float egg(v3 q) { float k = std::sqrt(sqr(q.x / EGG.x) + sqr(q.y / EGG.y) + sqr(q.z / EGG.z)); return (k - 1.0f) * 0.105f + 0.010f * gn(q * 7.0f, 11); }
static float snap(v3 q) { return 0.014f * gn(V(0.5f, q.y * 9.0f, q.z * 9.0f), 12) + 0.006f * facets(V(0.5f, q.y, q.z), 0.07f, 13); }
static inline v3 eggl(v3 q) { return into(q - V(-0.050f, 0.072f, -0.02f), 0.55f, 0.10f, 0.55f); }
static inline v3 eggr(v3 q) { return into(q - V(0.120f, 0.044f, 0.060f), -0.50f, 0.15f, -1.30f); }
static float s0(v3 q) {
	v3 a = eggl(q), b = eggr(q);
	return std::fmin(smax(egg(a), a.x - 0.030f - snap(a), 0.0025f), smax(egg(b), 0.030f + snap(b) - b.x, 0.0025f));
}
// 二：石劈，一头厚一头利，躺在自己的长面上
static const plane P1[] = {
	side(0.30f, 1.0f, 0.12f, 0.070f), side(0.16f, -1.0f, 0.06f, 0.052f), side(-1.0f, 0.30f, 0.25f, 0.140f), side(-0.75f, 0.60f, -0.40f, 0.140f),
	side(0.20f, 0.25f, 1.0f, 0.098f), side(-0.05f, 0.10f, -1.0f, 0.090f), side(0.80f, 0.05f, -0.62f, 0.150f), side(0.72f, 0.0f, 0.66f, 0.165f)};
static inline v3 wedge_(v3 q) { return into(q - V(0, 0.056f, 0), -0.18f, 0.0f, -0.10f); }
// 三：一身窝的疙瘩：水泡过的软石头，圆窝一个挨一个，朝天的那面塌了一块
static float s2(v3 q) {
	v3 a = into(q - V(0, 0.082f, 0), 0.40f, 0.06f, 0.12f);
	float d = (std::sqrt(sqr(a.x / 0.135f) + sqr(a.y / 0.100f) + sqr(a.z / 0.112f)) - 1.0f) * 0.105f + 0.022f * gn(a * 6.0f, 21);
	d = smax(d, dot(a, norm(V(0.40f, 0.88f, 0.10f))) - 0.066f + 0.012f * facets(a, 0.09f, 22), 0.004f);
	cell c = worley(a * V(17.0f, 20.0f, 17.0f) + V(gn(a * 14.0f, 23), gn(a * 14.0f, 24), gn(a * 14.0f, 25)) * 0.4f, 26), e = worley(a * V(39.0f, 44.0f, 39.0f), 27);
	return smax(smax(d, (0.42f + 0.24f * rnd(c.id) - c.f1) * 0.056f - 0.006f, 0.004f), (0.40f + 0.20f * rnd(e.id) - e.f1) * 0.025f - 0.004f, 0.002f);
}
// 四：起了层的薄片：四层，一层比一层短，当中张着缝
static float s3(v3 q) {
	v3 a = into(q - V(0, 0.056f, 0), 0.14f, 0.05f, 0.13f);
	v3 w = a + V(gn(a * 5.0f, 31), 0, gn(a * 5.0f, 32)) * 0.014f;
	static const float Y[] = {-0.056f, -0.030f, -0.002f, 0.028f, 0.050f}, X0[] = {-0.205f, -0.200f, -0.170f, -0.060f}, X1[] = {0.200f, 0.165f, 0.175f, 0.130f}, Z0[] = {-0.120f, -0.125f, -0.110f, -0.095f}, Z1[] = {0.135f, 0.110f, 0.125f, 0.070f};
	float r = 9;
	for (int i = 0; i < 4; i++) {
		float bow = 0.05f * i * sqr(std::fmax(0.0f, a.x + 0.02f)) * 1.3f, y = a.y - bow + 0.0035f * gn(a * V(9, 0, 9), 33 + i);                     // 越往上翘得越开
		float d = smax(std::fmax(Y[i] + 0.0025f - y, y - Y[i + 1] + 0.0025f), std::fmax(std::fmax(X0[i] - w.x, w.x - X1[i]), std::fmax(Z0[i] - w.z, w.z - Z1[i])) + 0.030f * facets(V(a.x, 0.2f * a.y + i, a.z), 0.090f, 37), 0.0025f);
		r = std::fmin(r, d);
	}
	return std::fmin(r, smax(std::fabs(a.y) - 0.045f, len(V(a.x + 0.05f, 0, a.z)) - 0.075f, 0.01f));                                       // 当中还连着
}
// 五：一摊碴子：刚从哪儿崩下来的，大的不过拳头，往右越滚越碎
struct chip { v3 at, r; float yaw, pitch, roll; };
static const chip CH[] = {
	{{-0.185f, 0.040f,-0.030f}, {0.078f, 0.050f, 0.062f},  0.40f,  0.20f, -0.25f}, {{-0.075f, 0.030f, 0.085f}, {0.058f, 0.036f, 0.050f}, -0.60f,  0.15f,  0.20f},
	{{-0.040f, 0.026f,-0.095f}, {0.062f, 0.030f, 0.044f},  0.90f, -0.12f,  0.10f}, {{ 0.050f, 0.024f, 0.000f}, {0.046f, 0.028f, 0.040f},  0.20f,  0.30f, -0.15f},
	{{ 0.135f, 0.016f, 0.080f}, {0.034f, 0.020f, 0.030f}, -0.35f,  0.10f,  0.25f}, {{ 0.150f, 0.014f,-0.060f}, {0.030f, 0.018f, 0.026f},  0.70f,  0.20f,  0.10f},
	{{ 0.225f, 0.010f, 0.015f}, {0.022f, 0.014f, 0.019f},  0.10f,  0.15f, -0.20f}, {{-0.115f, 0.084f, 0.015f}, {0.050f, 0.022f, 0.036f}, -0.25f,  0.18f,  0.30f},
	{{ 0.075f, 0.010f, 0.135f}, {0.020f, 0.013f, 0.017f},  0.50f,  0.10f,  0.10f},
};
static float s4(v3 q) {
	float r = 9;
	for (int i = 0; i < 9; i++) {
		if (len(q - CH[i].at) > 0.20f) { r = std::fmin(r, len(q - CH[i].at) - 0.12f); continue; }
		v3 g = into(q - CH[i].at, CH[i].yaw, CH[i].pitch, CH[i].roll);
		float h = brick(g, CH[i].r, 0.003f), s = CH[i].r.x;
		h = smax(h, dot(g, norm(V(rnd1(i, 41) - 0.5f, 0.6f, rnd1(i, 42) - 0.5f))) - 0.80f * CH[i].r.y, 0.002f);
		h = smax(h, dot(g, norm(V(rnd1(i, 43) > 0.5f ? 1.0f : -1.0f, 0.3f * rnd1(i, 44), rnd1(i, 45) - 0.2f))) - 0.86f * s, 0.002f);
		h += 0.20f * s * facets(g + V(i * 2.3f, 0, 0), s * 1.3f, 46 + i);
		r = std::fmin(r, h);
	}
	return r;
}
// 六：石条，两头都是断的，一头担在一块碎石上
static const plane P5[] = {
	side(0.03f, 1.0f, 0.10f, 0.050f), side(-0.02f, -1.0f, 0.12f, 0.050f), side(0.05f, 0.12f, 1.0f, 0.062f), side(-0.04f, -0.16f, -1.0f, 0.058f), side(0.0f, 0.75f, -0.75f, 0.070f),
	side(1.0f, 0.36f, 0.16f, 0.235f), side(0.90f, -0.40f, -0.30f, 0.240f), side(-1.0f, 0.12f, -0.34f, 0.230f), side(-0.80f, 0.60f, 0.30f, 0.225f)};
static inline v3 bar_(v3 q) { return into(q - V(-0.005f, 0.098f, 0.0f), 0.16f, 0.12f, 0.20f); }
static inline v3 prop_(v3 q) { return into(q - V(0.120f, 0.036f, 0.005f), -0.5f, 0.10f, -0.10f); }
static float s5(v3 q) {
	v3 a = bar_(q), b = prop_(q);
	float d = hull(a, P5, 9, 0.004f) + 0.010f * facets(a, 0.13f, 51) - 0.0035f * strata(a.y + 0.3f, a, 0.030f, 52, 0.40f), h = brick(b, V(0.068f, 0.044f, 0.060f), 0.004f) + 0.016f * facets(b, 0.08f, 53);
	return std::fmin(d, h);
}
static float one(v3 q, int k) {
	switch (k) {
	case 0: return s0(q);
	case 1: { v3 a = wedge_(q); return hull(a + V(gn(a * 6.0f, 14), gn(a * 6.0f, 15), gn(a * 6.0f, 16)) * 0.008f, P1, 8, 0.004f) + 0.010f * facets(a, 0.12f, 17) - 0.003f * strata(a.y + 0.2f, a, 0.026f, 18, 0.40f); }
	case 2: return s2(q);
	case 3: return s3(q);
	case 4: return s4(q);
	default: return s5(q);
	}
}
static float base(v3 p) {
	int k = who(p); float d = one(own(p, k), k);
	return std::fmin(d, std::fmax(0.02f, k < 5 ? CUT[k] - p.x : 9.0f) + (k < 5 ? 0.02f : 0.0f));
}
// 每件自己的层理朝哪边
static float bed(v3 p) {
	int k = who(p); v3 q = own(p, k);
	switch (k) {
	case 0: { v3 a = eggl(q), b = eggr(q); return 0.4f + (egg(a) < egg(b) ? a : b).z * 0.8f; }
	case 1: return 0.9f + wedge_(q).y;
	case 2: return 1.4f + q.y + 0.2f * q.x;
	case 3: return 1.9f + into(q, 0.14f, 0.05f, 0.13f).y;
	case 4: return 2.4f + q.x * 0.5f + q.y;
	default: return 2.9f + bar_(q).y;
	}
}
// 新断口：圆石头的断面、石劈的一面、石条的两头、碴子的一半
static float fresh(v3 p) {
	int k = who(p); v3 q = own(p, k);
	if (k == 0) { v3 a = eggl(q), b = eggr(q); return egg(a) < egg(b) ? step01(0.018f, 0.010f, std::fabs(a.x - 0.030f - snap(a))) : step01(0.018f, 0.010f, std::fabs(b.x - 0.030f - snap(b))); }
	if (k == 1) return step01(0.020f, 0.045f, dot(wedge_(q), P1[0].n)) * step01(-0.12f, -0.02f, wedge_(q).x) * 0.8f;
	if (k == 2) return 0.0f;
	if (k == 3) return 0.5f * step01(0.05f, 0.20f, gn(p * 5.0f, 93));
	if (k == 4) return step01(-0.05f, 0.15f, gn(p * 9.0f, 94));
	return step01(0.185f, 0.215f, std::fabs(bar_(q).x));
}
extern "C" void prepare() {
	WHOLE = true;
	if (form_only(base)) return;
	auto any = [](v3 p, v3 n) { return (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - 0.9f * fresh(p)) * step01(0.0f, 0.04f, p.y); };
	fill(G, BOX.lo, BOX.hi, 0.0034f, [](v3 p) {
		float d = base(p);
		if (std::fabs(d) > 0.03f) return d;
		int k = who(p); float f = fresh(p), amp = k == 0 ? 0.25f : k == 2 ? 0.2f : k == 4 ? 0.35f : 0.8f;
		return d - amp * (0.45f + 0.55f * f) * (0.0060f * chips(p * V(1, 1.3f, 1), 0.060f, 95) + 0.0026f * chips(p, 0.022f, 96)) + 0.0009f * gn(p * 40.0f, 83);
	});
	erode(G, 90000, 100, 0.00003f, 0.0080f, 0.08f, 0.40f, 3, any);
	soften(G, 1, 0.40f, [](v3 p) { return 1.0f - 0.7f * fresh(p); });
	keep_big(G, 0.0004f);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const crack CRACK[] = {{norm(V(0.90f, 0.30f, 0.30f)), -0.70f, 0.014f, 0.7f, 141}, {norm(V(0.62f, -0.72f, 0.30f)), 0.74f, 0.014f, 0.7f, 151}};
static const seam SEAM[] = {{0.905f, 0.010f, 0.010f, 171}, {2.915f, 0.011f, 0.011f, 177}};
static const float LOW = 0.045f;
static const inkline INK[] = {{1, 0.0f, 0.0f, 0.0f, 0.0f, 1}};
static float crown(v3 p) {                                                              // 老皮那面发黑：圆石头的外皮、石劈的背、石条的顶
	int k = who(p); v3 q = own(p, k);
	if (k == 0) return 0.8f * (1.0f - fresh(p));
	if (k == 1) return 0.9f * step01(0.03f, 0.05f, -dot(wedge_(q), P1[2].n) * -1.0f - 0.07f);
	if (k == 5) return 0.7f * step01(0.02f, 0.045f, bar_(q).y) * (1.0f - fresh(p));
	return k == 2 ? 0.35f : 0.0f;
}
static float sore(v3 p) { int k = who(p); return k == 2 ? 0.9f : k == 0 ? 0.35f * (1.0f - fresh(p)) : 0.25f; }
static const float FILM = 0.0f;
static const float PITS = 0.35f;
#define DENT 0.3f
#include "limestone.hpp"
#include "kernels.hpp"
