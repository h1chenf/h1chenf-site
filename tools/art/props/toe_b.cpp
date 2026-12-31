// 近处的黑石头之一（崖脚后一间左下角，七米长，露出水面一米八）：一条鼓着背的光石头，跟这间后头那座剥皮石山是一种石头。
// 外头那层壳断在半道上，一下低三十公分；断下来的一大片斜着滑到水边，压着另一片。从画面左边一路低下来，没进水里。
// 压住画面左下角；镜头横移的时候从跟前扫过去。人的脚在它右边，石头顶到那儿已经低过路面。没进水的只做二十公分，再深会倒映出一大块黑。
// 原点：第一章 (128.0, -0.87, 3.7)，崖脚后试验间里就是 (-14.0, 0, 3.7)。y 0 是路面，水面 -0.34。
#include "core.hpp"
#define FLOOR_Y -0.56f
static const box BOX = {{-4.10f, -0.56f, -2.00f}, {3.45f, 1.95f, 2.30f}};
#include "cliff.hpp"
#include "scan.hpp"
static const v3 LAY = norm(V(0.42f, 1.0f, 0.20f));
static const int SEED = 11;
static const float TOP_[][2] = {{-4.3f, 1.62f}, {-3.3f, 1.70f}, {-2.4f, 1.62f}, {-1.6f, 1.40f}, {-0.8f, 1.03f}, {0.0f, 0.58f}, {0.7f, 0.16f}, {1.3f, -0.18f}, {2.0f, -0.48f}, {3.6f, -0.95f}};
static float back_(v3 p) {                                    // 鼓着的背：前脸陡，后头缓
	int k = 0; while (k < 8 && p.x > TOP_[k + 1][0]) k++;
	const float t = sat((p.x - TOP_[k][0]) / (TOP_[k + 1][0] - TOP_[k][0])), h = mix(TOP_[k][1], TOP_[k + 1][1], t * t * (3 - 2 * t) * 0.35f + t * 0.65f);
	const float z = p.z + 0.25f + 0.12f * p.x, w = z > 0 ? 1.75f + 0.10f * p.x : 2.0f, q = std::fabs(z) / w;
	return (p.y - (h + 0.75f - (h + 1.35f) * 0.62f * std::pow(q, z > 0 ? 2.6f : 2.0f) - 0.75f + 0.07f * gn(p * V(0.7f, 0, 0.8f), 5))) * 0.72f;
}
static float rim(v3 p) { return p.x + 0.55f + 0.34f * (p.z - 0.2f) + 0.34f * (notches(p.z + 20.0f, 0.95f, 31) - 0.5f) + 0.07f * (notches(p.z + 20.0f, 0.31f, 32) - 0.5f); }      // 外头那层壳断在哪儿
static float rim2(v3 p) { return p.x - 0.95f - 0.30f * p.z + 0.26f * (notches(p.z + 20.0f, 0.8f, 33) - 0.5f) + 0.9f * step01(0.9f, 1.3f, p.z); }
static const lumpq SHEET[] = { knock({{0.62f, 0.12f, 0.98f}, {0.88f, 0.135f, 0.55f}, 0.30f, 0.26f, -0.62f, 41}), knock({{1.55f, -0.30f, 1.35f}, {0.46f, 0.11f, 0.36f}, 1.05f, 0.12f, -0.12f, 43}), knock({{2.45f, -0.36f, 0.20f}, {0.62f, 0.15f, 0.44f}, -0.35f, -0.05f, 0.14f, 47}), knock({{-1.35f, -0.46f, 1.72f}, {0.52f, 0.20f, 0.30f}, 0.5f, 0.25f, 0.16f, 53}) };
static float form(v3 p) {
	const float d = back_(p); float o = d + 0.42f;                                    // 最里头
	o = std::fmin(o, smax(d + 0.27f, rim2(p), 0.02f)); o = std::fmin(o, smax(d, rim(p), 0.02f));
	return o;
}
static float broken(v3 p) { return 0.45f * step01(0.30f, 0.04f, std::fmin(std::fabs(rim(p)), std::fabs(rim2(p)) + 0.05f)) + 0.12f * step01(0.24f, 0.44f, gn(p * V(0.6f, 0.8f, 0.6f), 95)); }
static const shards S = shatter(V(-0.3f, 0.4f, 0.2f), V(4.2f, 1.6f, 2.4f), LAY, 8, {V(3.4f, 1.6f, 1.8f), V(0.42f, 0.28f, 0.34f), 0.030f, 4.0f, 0.10f, 0.10f}, SEED, broken);
static float base(v3 p) {
	const v3 w = warped(p, 1.7f, 0.05f, 1);
	float d = cracked(w, S, form) + 0.020f * chips(p * V(1.0f, 0.6f, 1.0f), 0.95f, 21) + 0.020f * fbm(p * 0.8f, 2, 77);
	for (const lumpq& q : SHEET) d = std::fmin(d, lump_d(w, q) + 0.018f * chips(p, 0.30f, 49));
	const float s = p.y + 3.0f;
	return smax(d, (-3.72f - p.x + 0.35f * p.y + 0.24f * (notches(s, 0.95f, 325) - 0.4f) + 0.16f * (notches(p.z + 9.0f, 0.8f, 327) - 0.5f)) * 0.85f, 0.04f);
}
#define LULL(p) V(0.30f, 0.40f, 0.85f)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("namaqualand_cliff_02", 0.6f, V(6.0f, 3.6f, 0), V(9.0f, 3.6f, 0), V(13.0f, 3.6f, 0), 4.6f, 24.0f, 1.20f, 0.55f, 0.13f); return c; }
#define TOE_SHUT 0.16f                                         // 竖沟里雨水一路冲出一串坑，像拉链：沟填浅，雨也小一半
#define TOE_RAIN 180
#include "toe_end.hpp"
