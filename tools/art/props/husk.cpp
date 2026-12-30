// 塌墙底下的空壳：侧着坐在断墙根上的一个人，膝盖蜷着，两只手搭在膝盖上往下耷拉，头低着。里头是空的：胸口到肚子裂开窄窄一条，天光从那头透过来。
// 壳只有两三公分厚，后脑勺缺一块，看得见断口；没有肋骨，不烂。旁边那件背架（pack_*.cpp）是一样的朝向、一样的低头。
#include "core.hpp"
static const box BOX{V(-0.66f, -0.06f, -0.46f), V(0.62f, 1.02f, 0.48f)};
static const float CELL = 0.0052f, LOW = 0.16f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
static float ball(v3 q, v3 r) { float k0 = len(V(q.x / r.x, q.y / r.y, q.z / r.z)), k1 = len(V(q.x / (r.x * r.x), q.y / (r.y * r.y), q.z / (r.z * r.z))); return k1 < 1e-6f ? -std::fmin(r.x, std::fmin(r.y, r.z)) : k0 * (k0 - 1.0f) / k1; }
static float chain(v3 p, const std::vector<v3>& q, const std::vector<float>& r, float k) { float d = 9; for (size_t i = 1; i < q.size(); i++) d = smin(d, seg(p, q[i - 1], q[i], r[i - 1], r[i]), k); return d; }
static const v3 HEAD = V(-0.052f, 0.838f, 0.004f);
static float skull(v3 p) {                                              // 低着头：脸朝左下
	v3 h = into(p - HEAD, 0.0f, 0.0f, 0.72f); float d = ball(h - V(0.012f, 0.022f, 0), V(0.100f, 0.102f, 0.078f)); d = smin(d, ball(h - V(-0.036f, -0.050f, 0), V(0.058f, 0.072f, 0.054f)), 0.035f);
	d = smin(d, seg(h, V(-0.094f, -0.002f, 0), V(-0.106f, -0.026f, 0), 0.011f, 0.014f), 0.018f); return smin(d, seg(h, V(-0.070f, -0.098f, 0), V(-0.050f, -0.100f, 0), 0.020f, 0.022f), 0.020f);
}
static float figure(v3 p) {
	float d = chain(p, {V(0.150f, 0.150f, 0), V(0.196f, 0.330f, 0), V(0.176f, 0.520f, 0), V(0.105f, 0.655f, 0)}, {0.150f, 0.128f, 0.132f, 0.098f}, 0.05f);
	d = smin(d, seg(p, V(0.105f, 0.640f, 0.135f), V(0.105f, 0.640f, -0.135f), 0.066f, 0.066f), 0.07f); d = smin(d, seg(p, V(0.085f, 0.690f, 0), V(0.010f, 0.780f, 0), 0.056f, 0.050f), 0.035f); d = smin(d, skull(p), 0.016f);
	for (float g : {1.0f, -1.0f}) {
		float back = g < 0 ? 0.070f : 0.0f; v3 hip = V(0.110f, 0.130f, g * 0.085f), knee = V(-0.262f + back * 0.4f, 0.470f + 0.030f * (g < 0), g * 0.128f), ankle = V(-0.306f - back, 0.085f, g * 0.120f);
		float l = seg(p, hip, knee, 0.098f, 0.066f); l = smin(l, seg(p, knee, ankle, 0.064f, 0.044f), 0.025f); l = smin(l, seg(p, ankle + V(0.018f, -0.034f, 0), ankle + V(-0.150f, -0.052f, g * 0.012f), 0.042f, 0.028f), 0.025f); d = smin(d, l, 0.035f);
		v3 sh = V(0.100f, 0.640f, g * 0.178f), el = V(0.020f - back * 0.5f, 0.395f, g * 0.232f), wr = V(-0.250f - back * 0.3f, 0.540f, g * 0.150f); float a = seg(p, sh, el, 0.058f, 0.045f); a = smin(a, seg(p, el, wr, 0.046f, 0.030f), 0.025f);
		a = smin(a, seg(p, wr + V(-0.006f, 0.004f, 0), wr + V(-0.082f, -0.020f, -g * 0.012f), 0.027f, 0.022f), 0.018f); for (int f = 0; f < 4; f++) { v3 r = wr + V(-0.080f + 0.006f * f, -0.020f - 0.002f * f, g * (0.014f - 0.0115f * f)), m = r + V(-0.030f, -0.034f - 0.004f * f, 0), t = m + V(0.000f - 0.004f * (f % 2), -0.036f, 0); a = smin(a, std::fmin(seg(p, r, m, 0.0108f, 0.0098f), seg(p, m, t, 0.0098f, 0.0078f)), 0.006f); }
		d = smin(d, a, 0.020f);
	}
	return smin(d, smax(ball(p - V(0.070f, 0.040f, 0), V(0.270f, 0.200f, 0.270f)), p.y - 0.20f, 0.05f), 0.05f);       // 衣裳堆在身子底下
}
// 裂口：从胸口到肚子窄长一条，两边都裂透了，正对着看过去是一道天光；t 是顺着缝往下走多远
static float slit(v3 p) {
	float t = sat((0.625f - p.y) / 0.345f), mid = mix(0.118f, 0.196f, std::pow(t, 0.8f)) + 0.016f * gn(V(p.y * 13.0f, 0.5f, 0), 841) + 0.007f * gn(V(p.y * 41.0f, 2.5f, 0), 842), w = 0.0265f * std::pow(std::sin(3.14159f * clampf(t * 0.94f + 0.05f, 0.0f, 1.0f)), 0.60f) * (1.0f + 0.35f * gn(V(p.y * 21.0f, 4.5f, 0), 843));
	return std::fmax(std::fabs(p.x - mid) - w, std::fabs(p.y - 0.452f) - 0.172f);
}
static float gone(v3 p) {                                              // 后脑勺掉了一块；裂口岔出去的细缝
	float d = len(p - HEAD - V(0.118f, 0.060f, 0.020f)) - 0.078f * (1.0f + 0.35f * gn(p * 22.0f, 844)); float y = p.y - 0.500f - 0.030f * gn(V(p.x * 12.0f, 0.5f, p.z * 9.0f), 845); d = std::fmin(d, std::fmax(std::fabs(y - 0.25f * (p.x - 0.13f)) - 0.0035f, std::fabs(p.x - 0.200f) - 0.090f));
	return d;
}
static const rock_ FALL[] = {{V(0.180f, 0.028f, 0.380f), V(0.075f, 0.050f, 0.060f), 2.0f, 0.1f, 83}, {V(0.420f, 0.050f, 0.300f), V(0.120f, 0.078f, 0.092f), 1.2f, -0.10f, 82}};
static void build(v3 p, hit& h) {
	{ float B = figure(p), d = std::fabs(B + 0.0125f) - 0.0125f; d = smax(d, -slit(p), 0.0015f); d = smax(d, -gone(p), 0.0015f); hit k; k.mat = CLAY; k.id = 1; k.t = p.x; k.a = p.y; k.b = p.z; k.tone = 1.5f; k.L = 0.5f; k.d = d * 0.85f; put(h, k); }
	for (const rock_& k : FALL) put(h, stone(p, k));
	if (p.y < 0.14f) { float o = std::sqrt(sqr(std::fmax(std::fabs(p.x - 0.10f) - 0.20f, 0.0f)) + sqr(std::fmax(std::fabs(p.z) - 0.12f, 0.0f))) - 0.05f; put(h, silt(p, o, 0.050f, 0.16f, 91)); }
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
