// 锯过的老树桩：前头先锯进去一多半，再从后头高一指的地方锯过来，中间剩一溜没锯透，树倒的时候自己撕断了，只立着一片高的、两三个矮茬。
// 锯面朝镜头斜着，年轮、放射的裂口看得清，芯子烂了个黑窟窿；树皮跟木头脱开了一圈，右前头让斧子砍过几下。人走了很多年了。
#include "quick.hpp"
static const box BOX = {{-1.32f, -0.22f, -1.00f}, {1.30f, 0.86f, 1.12f}};
#include "grow.hpp"
static const v3 PITH = V(0.05f, 0, -0.03f);                         // 树芯偏在一边
static const v3 UP = norm(V(-0.06f, 1.0f, 0.29f));                  // 锯面朝哪边
static inline float across(v3 p) { return (p.x * 0.16f + p.z * 0.99f) + 0.170f + 0.016f * gn(V(p.x * 4.0f, 0.3f, 0.7f), 991); }      // 离没锯透的那一溜多远，朝镜头是正
static float cut_at(v3 p, int& zone) {                              // 离锯面多高（正的 = 上头）；0 前头的锯面，1 后头的，2 撕断的那一溜，3 斧子砍的
	const float u = across(p), h = dot(p - V(0, 0.500f, 0), UP); float d = h;
	if (u > 0.030f) { zone = 0; d = h + 0.003f * gn(V(p.x * 3.0f, 0.1f, p.z * 3.0f), 992); }
	else if (u < -0.030f) { zone = 1; d = h - 0.042f + 0.003f * gn(V(p.x * 3.0f, 2.1f, p.z * 3.0f), 992); }
	else {                                                          // 没锯透的那一溜：只剩左边三成那儿一片高的、两三个矮茬，别处都齐根折了
		zone = 2; const cell a = worley(V(p.x * 34.0f, 0.2f, p.z * 26.0f), 993, 0.95f), b = worley(V(p.x * 88.0f, 0.6f, p.z * 80.0f), 994, 0.95f);
		auto shard = [&](float x0, float w, float H, float lean) { const float x = p.x - x0 - lean * std::max(h, 0.0f) + 0.004f * gn(V(p.x * 60.0f, h * 9.0f, p.z * 50.0f), 995); return H * std::pow(sat(1.0f - std::fabs(x) / w), 0.55f); };
		const float e = std::sqrt(sat(1.0f - sqr(u / 0.034f))), up = std::max(std::max(shard(-0.130f, 0.040f, 0.215f, -0.20f), shard(-0.083f, 0.022f, 0.095f, 0.12f)), std::max(shard(0.075f, 0.017f, 0.040f, 0.0f), std::max(shard(0.205f, 0.026f, 0.066f, 0.20f), shard(-0.275f, 0.015f, 0.030f, 0.0f))));
		const float low = 0.012f * gn(V(p.x * 9.0f, 0.7f, 0.4f), 1016), tall = e * up * (0.84f + 0.16f * rnd(a.id)) + 0.004f * rnd(b.id) - (0.002f + 0.10f * up) * a.f1; d = (h - 0.022f - low - std::max(tall, -0.004f)) * 0.34f;
	}
	return d;
}
static const struct { v3 c, n; } AXE[] = {{{0.21f, 0.350f, 0.36f}, {0.42f, 0.62f, 0.66f}}, {{0.06f, 0.330f, 0.42f}, {-0.05f, 0.55f, 0.83f}}, {{0.33f, 0.360f, 0.24f}, {0.84f, 0.46f, 0.30f}}};
static const struct { float az, r0, w; } SPLIT[] = {{58, 0.02f, 0.0085f}, {-28, 0.10f, 0.0060f}, {158, 0.06f, 0.0075f}, {112, 0.16f, 0.0045f}, {-96, 0.09f, 0.0065f}, {8, 0.20f, 0.0040f}, {-150, 0.17f, 0.0045f}};      // 放射的裂口：朝哪边（0 右、90 朝镜头）、从离芯子多远起、到边上多宽
static float split_at(v3 p) {                                       // 离裂口的边多远，负的 = 在里头
	const float x = p.x - PITH.x, z = p.z - PITH.z, rho = std::sqrt(x * x + z * z), az = std::atan2(z, x) * 57.29578f; float m = 9;
	for (const auto& q : SPLIT) { if (rho < q.r0) continue; float e = std::remainder(az - q.az + 5.0f * gn(V(rho * 9.0f, q.az, p.y * 3.0f), 996), 360.0f) * 0.01745329f * rho; m = std::fmin(m, std::fabs(e) - q.w * step01(q.r0, 0.40f, rho)); }
	return m;
}
static int plant(int) {
	thread({{0.00f, -0.20f, 0.00f, 0.490f}, {0.00f, 0.06f, 0.00f, 0.450f}, {0.00f, 0.28f, 0.00f, 0.418f}, {-0.01f, 0.60f, 0.00f, 0.405f}, {-0.02f, 1.00f, 0.00f, 0.400f}}, 641, {0.018f, 0.15f, false, 0.0f, 0.15f, 0, 0.90f});
	bend r{0.028f, 0.2f, false, 0.0f, 0.5f, 1, 1.0f};
	thread({{0.24f, 0.26f, 0.05f, 0.140f}, {0.50f, 0.11f, 0.12f, 0.124f}, {0.76f, 0.03f, 0.10f, 0.084f}, {1.00f, -0.01f, 0.18f, 0.055f}, {1.18f, -0.14f, 0.17f, 0.036f}}, 651, r);
	thread({{-0.24f, 0.28f, 0.06f, 0.144f}, {-0.50f, 0.12f, 0.13f, 0.130f}, {-0.78f, 0.04f, 0.10f, 0.090f}, {-1.02f, -0.01f, 0.20f, 0.056f}, {-1.20f, -0.14f, 0.20f, 0.036f}}, 652, r);
	thread({{-0.14f, 0.20f, 0.22f, 0.130f}, {-0.28f, 0.07f, 0.46f, 0.112f}, {-0.30f, 0.00f, 0.72f, 0.072f}, {-0.44f, -0.13f, 0.92f, 0.044f}}, 653, r);
	thread({{0.18f, 0.26f, -0.16f, 0.134f}, {0.42f, 0.10f, -0.38f, 0.116f}, {0.66f, -0.01f, -0.58f, 0.076f}, {0.82f, -0.14f, -0.76f, 0.046f}}, 654, r);
	thread({{-0.18f, 0.26f, -0.16f, 0.130f}, {-0.42f, 0.09f, -0.40f, 0.112f}, {-0.62f, -0.01f, -0.62f, 0.072f}, {-0.80f, -0.14f, -0.78f, 0.044f}}, 655, r);
	thread({{0.14f, 0.18f, 0.20f, 0.120f}, {0.32f, 0.06f, 0.46f, 0.098f}, {0.52f, -0.01f, 0.64f, 0.060f}, {0.60f, -0.12f, 0.84f, 0.038f}}, 656, r);
	return (int)T.size();
}
static const int PLANTED = plant(1);
static float sawn(v3 p, float r, float d, float& end) {
	if (d > 0.30f || p.y < 0.12f) return d;
	int zone; const float d0 = d, c = cut_at(p, zone); d = smax(d, c, zone == 2 ? 0.003f : 0.009f);      // 棱让雨磨圆了一点
	for (const auto& q : AXE) d = smax(d, dot(p - q.c, norm(q.n)) + 0.006f * gn(p * 9.0f, 997), 0.004f);
	const float rho = std::sqrt(sqr(p.x - PITH.x) + sqr(p.z - PITH.z)), hole = 0.062f * (1.0f + 0.5f * gn(V(p.x * 13.0f, p.y * 6.0f, p.z * 13.0f), 998)) * (1.0f - 0.4f * sat((0.50f - p.y) / 0.16f));
	d = smax(d, std::fmin(hole - rho, p.y - 0.32f), 0.008f);                   // 芯子烂了的窟窿
	d = smax(d, -std::fmax(split_at(p), 0.40f - p.y - 0.12f * rho / 0.4f), 0.002f);      // 大裂口
	const float loose = std::fabs(d0 + 0.050f + 0.010f * gn(p * 7.0f, 999)) - 0.0065f * step01(-0.05f, 0.25f, gn(V(p.x * 2.6f, 0.2f, p.z * 2.6f), 1000) + 0.25f * step01(0.1f, -0.3f, p.x));      // 皮和木头脱开的那道缝
	d = smax(d, -std::fmax(loose, 0.36f - p.y), 0.002f);
	(void)r; end = zone == 2 && c > -0.10f ? 0.02f : std::fmin(end, std::fmax(-c, 0.0f) + 0.10f);
	return d;
}
#define TRIM(t, p, a, b, r, d, end) ((t) == 0 ? sawn(p, r, d, end) : (d))
#define EXTRA
#define OTHER
#define MOSS(p, up) (0.50f * (up) + 1.00f * step01(0.40f, 0.02f, (p).y) + 0.35f * step01(0.1f, -0.5f, (p).x) - 0.98f)
#include "deadwood.hpp"
const hide HIDE = {0.046f, 0.15f, 0.026f, 0.013f, 0.40f, 0.8f};
static float extra(v3 p, float d, spot* h, bool) {
	if (h->t != 0 || h->mat || p.y < 0.30f || d > 0.04f) return d;
	int zone; const float c = cut_at(p, zone), side = 0.86f * (std::sqrt(h->a * h->a + h->b * h->b) - h->r);
	if (zone == 2 && c > -0.06f) { h->raw = true; return d; }
	if (c > -0.012f && c > side + 0.030f) h->mat = 4;              // 锯面（树皮那一圈不算）
	for (const auto& q : AXE) if (dot(p - q.c, norm(q.n)) > -0.008f) { h->mat = 5; break; }
	return d;
}
static inline float ring_at(v3 p, float& rho) {                     // 走到第几圈年轮
	float x = p.x - PITH.x, z = p.z - PITH.z, a = std::atan2(z, x); rho = std::sqrt(x * x + z * z);
	float w = rho * (1.0f + 0.11f * gn(V(std::cos(a) * 1.2f, 0.4f, std::sin(a) * 1.2f), 1001) + 0.035f * gn(V(std::cos(a) * 4.0f, rho * 3.0f, std::sin(a) * 4.0f), 1002));
	return w * 92.0f + 1.7f * gn(V(w * 26.0f, 0.5f, 0.5f), 1003) + 0.10f * gn(p * 40.0f, 1004);
}
static float other_skin(v3 p, const spot& h, float d) {
	float rho; const float k = ring_at(p, rho), f = k - std::floor(k), late = step01(0.55f, 0.86f, f) * step01(1.0f, 0.95f, f);      // 一圈里头，密的那一线凸出来
	const float fine = std::fmin(9.0f, std::fabs(std::sin(std::atan2(p.z - PITH.z, p.x - PITH.x) * 23.0f + 3.0f * gn(p * 11.0f, 1005)))), saw = std::sin((p.x * 0.55f + p.z * 0.83f) * 380.0f + 4.0f * gn(p * 5.0f, 1006));
	d += 0.0009f * (0.5f - late) + 0.0013f * step01(0.10f, 0.0f, fine) * step01(0.10f, 0.30f, rho) * step01(-0.1f, 0.3f, gn(p * V(13.0f, 1.0f, 13.0f), 1007)) + 0.0006f * gn(p * 70.0f, 1008);
	return h.mat == 4 ? d + 0.00035f * saw : d + 0.0012f * gn(p * V(30.0f, 90.0f, 30.0f), 1009);
}
static Paint other_paint(v3 p, v3 n, const spot& h, float cave, float edge) {
	float rho; const float k = ring_at(p, rho), f = k - std::floor(k), late = step01(0.50f, 0.86f, f) * step01(1.0f, 0.93f, f), crack = step01(0.010f, -0.001f, split_at(p));
	float t = 0.560f * (1.0f + 0.22f * gn(p * 7.0f, 1010) + 0.16f * gn(p * 60.0f, 1011)) * mix(1.0f, 0.62f, late) * mix(0.50f, 1.0f, step01(0.05f, 0.17f, rho + 0.03f * gn(p * 16.0f, 1012)));      // 芯子黑
	t *= mix(1.0f, 0.70f, step01(0.33f, 0.40f, rho)) * mix(1.0f, 0.30f, crack) * mix(1.0f, 0.32f, sat(1.2f * cave)) * (1.0f + 0.6f * edge); if (h.mat == 5) t *= 0.90f;
	const float wet = step01(0.05f, 0.45f, gn(p * 4.3f, 1013) + 0.4f * cave + 0.8f * crack), li = lichen_at(p) * step01(0.3f, 0.7f, n.y), m = step01(0.0f, 0.22f, 1.5f * (rho - 0.36f) * step01(0.1f, -0.3f, p.x) + 0.5f * gn(p * 6.0f, 1014) + 0.25f * gn(p * 19.0f, 1015) - 0.22f);
	Paint o{V(1.05f, 1.0f, 0.90f) * (t * mix(1.0f, 0.66f, wet)), mix(0.88f, 0.55f, wet), mix(0.35f, 0.85f, wet)};
	o.alb = mix(o.alb, V(0.94f, 1.0f, 0.86f) * 0.42f, 0.75f * li); o.alb = mix(o.alb, V(0.92f, 1.0f, 0.55f) * (0.135f * (1.0f + 0.7f * gn(p * 48.0f, 714))), m); o.rough = mix(o.rough, 0.98f, m);
	return o;
}
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || h.mat || h.raw || T[h.t].role == 3) return -1.0f;
	if (T[h.t].role == 1) return 0.35f + 0.7f * gn(q * V(3.4f, 3.0f, 3.4f), 721);
	float bald = 0.9f * bell(q.x - 0.36f, 0.20f) * step01(-0.2f, 0.1f, q.z) * step01(0.16f, 0.34f, q.y);      // 右前头让斧子连皮带肉砍掉了
	return 0.46f - bald + 0.55f * gn(q * V(3.0f, 1.8f, 3.0f), 721) + 0.2f * gn(q * 9.0f, 722);
}
static const bool HASHED = (SOIL = {{0.0f, 0.05f, 0.74f, 0.60f, 0.09f}, {0.72f, 0.12f, 0.36f, 0.30f, 0.05f}, {-0.74f, 0.22f, 0.38f, 0.32f, 0.05f}}, hash_all(BOX), true);
