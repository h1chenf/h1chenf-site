// 滴水的牛角：口朝上接着雨，尖上锥了眼，一滴一滴落在石轮上。三根铁丝吊在架子弯过来的梢上，风里轻轻晃，单出一件。
#include "core.hpp"
static const box BOX{V(-0.13f, 1.22f, -0.07f), V(0.08f, 1.84f, 0.10f)};
static const float CELL = 0.0026f, LOW = 0.001f;
#define OWNED
#include "case.hpp"
// 滴水的牛角：尖上锥了眼，口朝上接着雨，尖朝下，一滴一滴落在石头上
static const limb HORN = grow({V(-0.052f, 1.560f, 0.016f), V(-0.050f, 1.505f, 0.015f), V(-0.040f, 1.430f, 0.013f), V(-0.018f, 1.350f, 0.012f), V(0.016f, 1.280f, 0.012f), V(0.040f, 1.245f, 0.012f)}, {0.0560f, 0.0510f, 0.0410f, 0.0290f, 0.0165f, 0.0075f}, 25, 0.9f, 8);
static hit horn(v3 p) {
	hit t = branch(p, HORN, 0.0f); v3 c = V(-0.0526f, 1.560f, 0.016f), u = norm(V(-0.002f, 0.055f, 0.001f)); float up = dot(p - c, u) + 0.004f * gn(p * 30.0f, 767); t.d = smax(t.d, up, 0.002f);                                // 口是锯平的
	t.d = smax(t.d, -(seg(p, c + u * 0.02f, V(-0.040f, 1.440f, 0.013f), 0.0510f, 0.0330f)), 0.002f); t.id = 70; t.mat = OWN; return t;
}
static const strand WIRE[] = {lay({V(-0.106f, 1.535f, 0.016f), V(-0.098f, 1.600f, 0.015f), V(-0.030f, 1.740f, 0.012f), V(-0.004f, 1.800f, 0.012f)}, 0.0040f, 31, 0.6f), lay({V(0.002f, 1.535f, 0.016f), V(0.004f, 1.590f, 0.015f), V(0.004f, 1.700f, 0.012f), V(0.002f, 1.800f, 0.012f)}, 0.0040f, 32, 0.6f), lay({V(-0.052f, 1.540f, 0.070f), V(-0.046f, 1.600f, 0.062f), V(-0.018f, 1.710f, 0.024f), V(0.0f, 1.800f, 0.014f)}, 0.0040f, 33, 0.6f)};
static const strand HOOK = lay({V(0.000f, 1.792f, 0.012f), V(0.002f, 1.806f, 0.026f), V(0.002f, 1.822f, 0.020f), V(0.002f, 1.822f, 0.000f), V(0.002f, 1.804f, -0.006f), V(0.000f, 1.790f, 0.006f)}, 0.0042f, 34, 0.6f);
static void build(v3 p, hit& h) { put(h, horn(p)); for (const strand& k : WIRE) { hit w = rope(p, k); w.mat = IRON; put(h, w); } { hit w = rope(p, HOOK); w.mat = IRON; put(h, w); } }
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
// 牛角：口那头发白，一圈一圈长出来的棱；越往尖越黑越光。t 从口量起
static float own_in(v3 p, const hit& q) {
	if (q.id != 70) return case_in(p, q); float s = q.t + q.L, al = std::atan2(q.b, q.a), grow_ = step01(0.20f, 0.03f, s);
	return grow_ * 0.0013f * (0.5f + 0.5f * std::sin(s * 6.2831853f / 0.0165f + 1.5f * gn(V(al * 1.2f, s * 14.0f, 0.5f), 781))) + 0.00045f * gn(V(al * 14.0f, s * 9.0f, 1.5f), 782) + 0.0007f * step01(0.30f, 0.50f, gn(V(al * 7.0f, s * 26.0f, 3.5f), 783)) + 0.00025f * gn(p * 300.0f, 784);
}
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	if (q.id != 70) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); return; }
	float s = q.t + q.L, al = std::atan2(q.b, q.a), pale = step01(0.27f, 0.02f, s + 0.045f * gn(V(al * 1.4f, s * 5.0f, 0.5f), 785)), streak = gn(V(al * 9.0f, s * 5.0f, 2.5f), 786) + 0.5f * gn(V(al * 24.0f, s * 9.0f, 4.5f), 787);
	a = mix(V(0.050f, 0.048f, 0.046f), V(0.52f, 0.47f, 0.36f), pale * (0.72f + 0.28f * streak)) * ((1.0f + 0.6f * edge) * mix(1.0f, 0.35f, cave) * (1.0f + 0.10f * gn(p * 120.0f, 788)));
	rough = mix(0.30f, 0.62f, pale); damp = 0.55f; (void)flow; (void)wet;
}
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
