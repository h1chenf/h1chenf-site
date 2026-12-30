// 石轮本身，连着铁轴和曲柄。磨了几十年，一圈磨得不圆了，边上崩掉一块，裂过一道，拿两只铁钉马骑着缝钉住。
#include "core.hpp"
static const box BOX{V(-0.45f, 0.32f, -0.60f), V(0.45f, 1.22f, 0.66f)};
static const float CELL = 0.0050f, LOW = 0.001f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "wheel_grind.hpp"
static inline v3 loc(v3 p) { v3 q = p - AX; float c = std::cos(TURN), s = std::sin(TURN); return V(c * q.x + s * q.y, -s * q.x + c * q.y, q.z); }       // 跟着轮子转的坐标：曲柄朝 +x
static float crack_y(float x) { return 0.030f + 0.020f * gn(V(x * 9.0f, 0.5f, 0), 771) + 0.007f * gn(V(x * 34.0f, 1.5f, 0), 772); }                  // 裂缝：从轴眼一直通到左边沿
static void build(v3 p, hit& h) {
	v3 q = loc(p); float rho = std::sqrt(q.x * q.x + q.y * q.y), th = std::atan2(q.y, q.x);
	if (rho < 0.52f && std::fabs(q.z) < 0.12f) {
		float R = WHEEL + 0.012f * std::sin(th * 2.0f + 0.6f) + 0.007f * std::sin(th * 3.0f + 2.0f) - 0.020f * bell(wrapped(th + 1.9f), 0.35f) + 0.0035f * gn(V(std::cos(th) * 9.0f, std::sin(th) * 9.0f, 0.5f), 773), dish = 0.012f * step01(0.10f, 0.40f, rho);
		hit k; k.mat = OWN; k.id = 80; k.t = q.x; k.a = q.y; k.b = q.z; k.tone = 1.0f; float hollow = 0.0075f * std::sin(clampf((q.z + HALF) / (2 * HALF), 0.0f, 1.0f) * 3.14159f);     // 轮沿当中磨凹了
		k.d = smax(rho - R + hollow, std::fabs(q.z) - HALF + dish * 0.7f, 0.010f);
		v3 e = V(q.x - 0.330f, q.y + 0.270f, q.z - 0.022f); k.d = smax(k.d, -(len(V(e.x, e.y, e.z * 0.8f)) - 0.120f * (1.0f + 0.35f * gn(q * 19.0f, 774))), 0.008f);            // 边上崩掉一块
		if (q.x < 0.0f) k.d = smax(k.d, 0.0020f + 0.0085f * step01(0.10f, 0.39f, -q.x) - std::fabs(q.y - crack_y(q.x)), 0.002f);
		k.d = smax(k.d, 0.040f - std::fmax(std::fabs(q.x), std::fabs(q.y)), 0.004f); put(h, k);                                                                       // 方的轴眼
		for (int i = 0; i < 4; i++) { float a = i * Q; v3 w = V(std::cos(a) * q.x + std::sin(a) * q.y, -std::sin(a) * q.x + std::cos(a) * q.y, q.z); put(h, board(w, {V(0.0285f, 0.004f * (i % 2 ? 1 : -1), 0.012f * (i - 1.5f)), V(0.0105f, 0.026f, 0.075f), 0, 0, 0.03f, 61 + i, false, 0.003f})); }       // 塞紧轴的木楔
		for (float g : {1.0f, -1.0f}) for (float x : {-0.165f, -0.300f}) {                    // 骑着缝的铁钉马
			float y = crack_y(x), zz = g * q.z - HALF + 0.0085f * step01(0.10f, 0.40f, rho); v3 m = V(q.x - x, q.y - y, zz); float bar = smax(std::fmax(std::fabs(m.x + 0.12f * m.y) - 0.0085f, std::fabs(m.y) - 0.052f), std::fabs(m.z - 0.004f) - 0.0050f, 0.003f); put(h, iron(bar, m, 71 + (x < -0.2f) + (g > 0 ? 2 : 0), 0.2f)); }
	} else h.d = std::fmin(h.d, std::fmax(rho - 0.46f, std::fabs(q.z) - 0.07f));
	float ax = smax(rho - 0.0165f - 0.0008f * gn(V(th * 2, q.z * 30.0f, 0), 775), std::fabs(q.z - 0.010f) - 0.560f, 0.004f); put(h, iron(ax, V(th * 0.02f, q.z, rho), 21, 0.25f));
	put(h, iron(seg(q, V(0, 0, 0.562f), V(CRANK, 0, 0.562f), 0.0150f, 0.0130f) + 0.0006f * gn(q * 60.0f, 776), q, 22, 0.1f)); put(h, iron(seg(q, V(CRANK, 0, 0.555f), V(CRANK, 0, 0.625f), 0.0125f, 0.0135f), q, 23, 0.4f));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
// 砂岩：一粒一粒的沙；两面拿尖錾子啄平的；轮沿磨了几十年，光得只剩一圈一圈的细线
struct grit { float rho, th, rim, face; };                                  // 离轴多远、转到哪儿、轮沿几成、凿面几成
static grit where_(const hit& q) { float rho = std::sqrt(q.t * q.t + q.a * q.a), rim = step01(WHEEL - 0.030f, WHEEL - 0.012f, rho) * step01(HALF + 0.001f, HALF - 0.008f, std::fabs(q.b)); v3 e = V(q.t - 0.330f, q.a + 0.270f, (q.b - 0.022f) * 0.8f); float snapped = step01(0.150f, 0.128f, len(e)); return {rho, std::atan2(q.a, q.t), rim * (1.0f - snapped), (1.0f - rim) * (1.0f - snapped)}; }
static float peck_(const hit& q, const grit& g, float* deep) {               // 尖錾子一下一下啄平的：一个个浅坑，疏密不匀，越靠轮沿磨得越浅
	v3 l = V(q.t, q.a, q.b * 0.4f); cell w = worley(l * 78.0f, 781), big = worley(l * 31.0f + V(5, 0, 2), 782); float some = step01(-0.25f, 0.25f, gn(l * 7.0f, 783));
	*deep = step01(0.42f, 0.14f, w.f1) * (rnd(w.id) < 0.34f + 0.30f * some ? 1.0f : 0.0f); return *deep + 1.6f * step01(0.30f, 0.12f, big.f1 + 0.10f * gn(l * 60.0f, 784)) * (rnd(big.id) < 0.16f ? 1.0f : 0.0f);
}
static float own_in(v3 p, const hit& q) {
	if (q.id != 80) return case_in(p, q); grit g = where_(q); v3 l = V(q.t, q.a, q.b); float k;
	float sand = 0.00060f * gn(l * 430.0f, 785) + 0.0006f * gn(l * 210.0f, 786) + 0.0011f * step01(0.42f, 0.60f, gn(l * 120.0f, 787)), wear = 0.0012f * gn(V(q.b * 260.0f, g.rho * 60.0f, g.th * 0.8f), 788);
	float lump = 0.0040f * fbm(l * 15.0f, 4, 789, 0.55f), rub = 0.0007f * gn(V(g.rho * 230.0f, g.th * 1.2f, 0.5f), 790) * step01(WHEEL - 0.110f, WHEEL - 0.040f, g.rho);                                            // 靠边的一圈叫刀面蹭出细细的圆线
	return g.face * (0.0016f * peck_(q, g, &k) + lump + rub) + sand * mix(1.0f, 0.30f, g.rim) + g.rim * wear + (1.0f - g.face - g.rim) * (0.0045f * chips(l, 0.030f, 791) + 0.0020f * chips(l, 0.012f, 792));
}
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	if (q.id != 80) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); return; }
	grit g = where_(q); v3 l = V(q.t, q.a, q.b); float k, pk = peck_(q, g, &k), bed = q.a * 0.94f + q.t * 0.34f + 0.050f * gn(l * 3.0f, 793), lay_ = step01(-0.20f, 0.20f, gn(V(bed * 9.0f, 0.5f, 0), 794));              // 石头沉下来的时候分过两三层，很宽，淡淡的
	float cloud = fbm(l * 6.0f, 4, 795, 0.6f), t = 0.60f * (0.86f + 0.14f * lay_ + 0.30f * cloud + 0.20f * gn(l * 330.0f, 796) + 0.16f * gn(l * 130.0f, 797) - 0.30f * step01(0.45f, 0.62f, gn(l * 240.0f, 798)));
	t *= (1.0f + 0.5f * edge) * mix(1.0f, 0.42f, cave) * (1.0f - 0.26f * g.face * std::fmin(pk, 1.0f)); a = V(1.04f, 1.0f, 0.92f) * t; rough = 0.92f; damp = 0.10f;
	// 泡过水的一圈：边沿不齐，水一缕一缕往里走过；里头干着，积了一层干石浆，发白
	float ray = gn(V(std::cos(g.th + g.rho * 0.9f) * 7.0f, std::sin(g.th + g.rho * 0.9f) * 7.0f, g.rho * 2.0f), 799) + 0.6f * gn(V(std::cos(g.th + g.rho * 0.9f) * 24.0f, std::sin(g.th + g.rho * 0.9f) * 24.0f, g.rho * 5.0f), 800);
	float dry = step01(WHEEL - 0.085f, WHEEL - 0.160f, g.rho + 0.045f * ray), crust = g.face * dry * step01(-0.05f, 0.40f, cloud + 0.5f * gn(l * 34.0f, 801)); a = mix(a, V(0.70f, 0.69f, 0.65f) * (0.86f + 0.22f * gn(l * 90.0f, 802)), 0.55f * crust);
	float ring = step01(WHEEL - 0.115f, WHEEL - 0.050f, g.rho + 0.045f * ray + 0.010f * gn(l * 40.0f, 803)), w = std::fmax(ring * (1.0f - 0.35f * (1.0f - g.face - g.rim)), 0.9f * g.rim), line = bell(WHEEL - 0.120f - g.rho - 0.045f * ray, 0.006f);
	a = mix(a, V(0.110f, 0.109f, 0.103f) * (0.90f + 0.35f * gn(l * 200.0f, 804) + 0.25f * cloud + 0.6f * edge), 0.78f * w); a = mix(a, a * 0.55f, 0.6f * line); rough = mix(rough, 0.42f, w); damp = mix(damp, 0.85f, w);
	// 轮沿：铁末子嵌进去，磨得发亮
	a = mix(a, V(0.165f, 0.165f, 0.165f) * (0.8f + 0.5f * gn(V(q.b * 300.0f, 0.5f, g.th * 2.0f), 805) + 0.4f * edge), 0.70f * g.rim); rough = mix(rough, 0.30f, g.rim); damp = mix(damp, 0.80f, g.rim);
	// 铁轴、钉马底下的锈：顺着裂缝，往外洇
	float rs = step01(0.105f, 0.040f, g.rho + 0.016f * ray); for (float x : {-0.165f, -0.300f}) rs = std::fmax(rs, step01(0.058f, 0.014f, std::sqrt(sqr((q.t - x) * 1.5f) + sqr((q.a - crack_y(x)) * 0.72f)) + 0.008f * gn(l * 60.0f, 806))); if (q.t < 0.0f) rs = std::fmax(rs, 0.65f * step01(0.014f, 0.002f, std::fabs(q.a - crack_y(q.t)) + 0.004f * gn(l * 70.0f, 807)));
	a = mix(a, V(0.120f, 0.068f, 0.040f) * (1.0f + 0.5f * gn(l * 80.0f, 808)), 0.72f * rs); damp = std::fmax(damp, 0.35f * rs);
	(void)flow; (void)wet;
}
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; if (q.mat == IRON && q.id == 23) { c.alb = V(0.17f, 0.17f, 0.175f); c.rough = 0.32f; } }      // 曲柄叫连杆磨亮了
#include "goods_end.hpp"
