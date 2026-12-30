// 石轮本身，连着铁轴和曲柄。磨了几十年，一圈磨得不圆了，边上崩掉一块，裂过一道，拿两只铁钉马骑着缝钉住。
#include "core.hpp"
static const box BOX{V(-0.45f, 0.32f, -0.60f), V(0.45f, 1.22f, 0.66f)};
static const float CELL = 0.0050f, LOW = -9.0f;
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
		hit k; k.mat = STONE; k.id = 11; k.t = q.x; k.a = q.y; k.b = q.z; k.tone = 1.0f; float hollow = 0.0075f * std::sin(clampf((q.z + HALF) / (2 * HALF), 0.0f, 1.0f) * 3.14159f);     // 轮沿当中磨凹了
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
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
