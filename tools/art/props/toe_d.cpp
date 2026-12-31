// 近处的黑石头之三（塌石那屏右下角，六米半长，露出水面一米六）：塌下来的石板里滚得最远的一块，一块快两米厚的，平着拍在水边，拍断了。
// 右边一半翘着，断口朝左，露出里头一层一层；左边一半低一截，歪到水里去，当中一道口子灌着水。石层厚薄跟塌石那堆是一家。
// 没进水的只做二十公分。原点：第一章 (194.2, -0.87, 3.7)，塌石试验间里就是 (8.2, 0, 3.7)。y 0 是路面，水面 -0.34。
#include "core.hpp"
#define FLOOR_Y -0.56f
static const box BOX = {{-3.75f, -0.56f, -1.95f}, {3.60f, 1.80f, 2.10f}};
#include "cliff.hpp"
#include "scan.hpp"
static const v3 LAY = norm(V(-0.34f, 1.0f, 0.16f)), LAY2 = norm(V(-0.20f, 1.0f, 0.24f));
static const int SEED = 23;
static float slab(v3 p, v3 up, float mid, float half, int s) {
	const float t = dot(up, p) - mid + 0.03f * gn(p * 0.7f, s); float d = std::fabs(t) - half;
	const auto in = [&](float c, float h, float deep) { return deep * step01(h + 0.035f, h, std::fabs(t - c)); };
	const float a = in(half - 0.30f, 0.045f, 0.13f) + in(half - 0.62f, 0.10f, 0.20f) + in(half - 1.46f, 0.03f, 0.09f) + 0.05f * gn(V(p.x * 0.8f, t * 2.0f, p.z * 0.8f), s + 5) + 0.05f * step01(half - 0.72f, half - 0.80f, t);      // 边上三道薄层往里缩，厚薄、深浅都不一样，不许排匀
	const float side_ = std::fabs(p.z + 0.10f + 0.16f * p.x) - 1.55f + 0.16f * (notches(p.x + 20.0f, 2.4f, s + 3) - 0.5f);
	return smax(d, side_ + a, 0.03f);
}
static const plane CUT_ = thru(V(-0.93f, 0.10f, 0.30f), V(-0.10f, 0.4f, 0.2f)), CUT2 = thru(V(0.95f, 0.05f, -0.28f), V(-0.52f, 0.0f, 0.2f)), END_ = thru(V(-0.80f, 0.45f, -0.30f), V(-2.95f, -0.3f, 0.0f));
static float jag(v3 p, int s) { return 0.24f * (notches(p.z + 20.0f + 0.3f * p.y, 0.55f, s) - 0.5f) + 0.09f * (notches(p.y + 9.0f, 0.16f, s + 1) - 0.5f); }
// 断口别裂成一排一样粗的柱子（像一排手指）：一道大错台斜着劈下来，靠前那半截往里缩四十公分，剩下的只碎一点
static float snap(v3 p) {
	const float k = p.z + 0.55f * p.y - 0.42f + 0.10f * gn(p * V(0.5f, 1.2f, 0.5f), 79), k2 = p.z - 0.35f * p.y + 0.95f;
	return 0.42f * step01(-0.07f, 0.07f, k) - 0.16f * step01(-0.02f, 0.02f, -k2) + 0.09f * (notches(p.y + 9.0f, 0.42f, 74) - 0.5f) * step01(0.05f, 0.22f, std::fabs(k)) + 0.06f * gn(p * 1.1f, 81);
}
static float form(v3 p) {
	const float a = smax(slab(p, LAY, -0.42f, 1.02f, 61), out(p, CUT_) + snap(p), 0.03f);
	const float b = smax(smax(slab(p, LAY2, -0.36f, 0.46f, 65), out(p, CUT2) + jag(p, 73), 0.03f), out(p, END_) + jag(p, 75), 0.03f);
	return std::fmin(a, b);
}
static float broken(v3 p) { return 0.7f * step01(0.30f, 0.05f, std::fmin(std::fabs(out(p, CUT_)), std::fabs(out(p, CUT2)))) + 0.15f * step01(0.20f, 0.42f, gn(p * V(0.6f, 0.8f, 0.6f), 95)); }
static const shards S = shatter(V(0.0f, 0.3f, 0.0f), V(3.9f, 1.4f, 2.1f), LAY, 5, {V(2.8f, 1.0f, 1.5f), V(0.40f, 0.24f, 0.32f), 0.032f, 4.0f, 0.12f, 0.10f}, SEED, broken);
static const lumpq BITS[] = { knock({{1.55f, 1.14f, -0.35f}, {0.72f, 0.13f, 0.52f}, 0.5f, 0.12f, 0.30f, 41}), knock({{0.10f, -0.42f, 1.55f}, {0.36f, 0.20f, 0.28f}, 0.4f, 0.0f, 0.1f, 43}), knock({{-0.35f, -0.34f, -0.45f}, {0.24f, 0.22f, 0.26f}, 1.1f, 0.2f, 0.4f, 47}), knock({{2.30f, -0.34f, 1.75f}, {0.50f, 0.26f, 0.32f}, -0.3f, 0.0f, -0.15f, 51}) };
static float base(v3 p) {
	const v3 w = warped(p, 1.7f, 0.04f, 1);
	float d = cracked(w, S, form) + 0.030f * chips(p * V(1.0f, 0.6f, 1.0f), 0.85f, 21) + 0.018f * fbm(p * 0.8f, 2, 77);
	for (const lumpq& q : BITS) d = std::fmin(d, lump_d(w, q) + 0.018f * chips(p, 0.28f, 49));
	return smax(d, (p.x - 3.35f + 0.25f * p.y + 0.3f * (notches(p.y + 3.0f, 0.5f, 325) - 0.5f)) * 0.9f, 0.04f);
}
#define LULL(p) V(0.25f, 0.30f, 0.9f)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 0.4f, V(12.6f, 5.4f, 0), V(9.0f, 7.0f, 0), V(15.0f, 4.0f, 0), 4.4f, -18.0f, 0.95f, 0.58f, 0.13f); return c; }
#include "toe_end.hpp"
