// 倒挂崖（靠绳梯 zc_ladder_rope 的，六米高）：两道厚石檐往外探，一道比一道出得多，底下整片掏空，越往下越往里缩，到脚边又斜着出来一截。
// 檐是平着断开的大石板，板底下挂着断茬。左边是一整片素的厚崖，一道斜的大裂缝从檐根一直劈到地。
// 绳梯放 (0, 6, 0)：绳子搭在沿上，沿在 x = 0、z 从 -0.5 到 0.6 那一段是直的，底下六米全是空的。
#include "core.hpp"
#define FLOOR_Y -0.45f
static const box BOX = {{-7.10f, -0.45f, -2.70f}, {1.05f, 6.20f, 2.95f}};
#include "cliff.hpp"
#include "pile.hpp"
#define SIDE_U 0.40f
#include "scan.hpp"
static const float HIGH = 6.0f, BARE = -1.55f;
#include "ladder.hpp"

static const tumbled B_ = {V(0.0f, 5.0f, 0.0f), 0.0f, 0.0f, -0.075f, 0, 0, 20.0f, 1.1f, 471, V(0, 0, 0)}, L_ = {V(-4.0f, 4.05f, 0.14f), 0.05f, 0.02f, -0.205f, 0, 0, 20.0f, 1.1f, 473, V(0, 0, 0)};              // 石层往右低四度多
// 一层一层：顶到多高（顺着层量，沿口那儿是 0 线）、右头断在哪儿（z = 0 处的 x）、前脸 z、断面往前每米往左多少
struct slab_ { float top, x, z, turn; int seed; };
static const slab_ T_[] = { {-3.95f, -1.10f, 2.10f, 0.36f, 1}, {-2.62f, -2.30f, 1.72f, 0.38f, 2}, {-1.52f, -1.72f, 1.60f, 0.34f, 3}, {-1.30f, -2.15f, 1.18f, 0.30f, 4}, {-0.62f, -0.82f, 1.86f, 0.31f, 5}, {-0.50f, -1.20f, 1.40f, 0.30f, 6}, {3.0f, 0.03f, 2.04f, 0.30f, 7} };
static float form(v3 z) {                                    // z 是放平以后的：y 是第几层，0 = 沿口上头一米
	float d = 9, last = -9.0f;
	for (const slab_& t : T_) {
		const float blk = notches(z.z + 9.0f + 0.37f * t.seed + (0.62f * rnd1(t.seed, 78) - 0.22f) * z.y, 0.95f + 0.65f * rnd1(t.seed, 77), 520 + t.seed) - 0.5f, loose = t.seed == 7 ? step01(0.46f, 0.80f, std::fabs(z.z)) : 1.0f;      // 断面往里也是一块一块错开的，各断各的；只有绳子搭着的那一截沿是直的
		const float s = z.y + 20.0f + 2.9f * blk * loose, a = notches(s, 0.46f, 500 + t.seed) - 0.5f, b = notches(s, 0.14f, 510 + t.seed) - 0.5f, w = 0.05f * gn(V(z.x * 0.6f, t.seed * 7.0f, z.z * 0.8f), 73);
		const float lean = t.seed <= 3 ? 0.34f * clampf(z.y - t.top, -1.6f, 0.0f) : 0.0f;                                    // 掏空的那一片越往下越往里收；最底下一层往外出
		const float r = (z.x - t.x + t.turn * z.z + (t.seed == 1 ? lean : -lean * 0.5f) + 0.16f * a + 0.05f * b + (t.seed == 7 ? 0.17f * (blk + 0.5f) : 0.36f * blk) * loose + 0.10f * gn(V(1.0f, z.y * 0.5f, z.z * 1.6f), 74 + t.seed) * loose) / std::sqrt(1 + t.turn * t.turn);
		const float f = z.z - t.z - 0.22f * (notches(z.x + 40.0f + 0.35f * z.y, 2.3f, 530 + t.seed) - 0.5f) - 0.06f * a;
		d = std::fmin(d, smax(smax(r, f, 0.02f), std::fmax(z.y - t.top - w, last - 0.05f - z.y), 0.02f)); last = t.top;
	}
	return d;
}
static const plane LEFT = thru(V(-0.88f, 0.05f, 0.46f), V(-6.30f, 3.0f, 1.7f));
static inline float split_x(v3 p) { return p.x + 4.05f - 0.30f * (p.y - 3.0f) + 0.14f * p.z + 0.10f * gn(V(1.0f, p.y * 0.8f, p.z * 0.7f), 33) + 0.22f * (notches(p.y + 5.0f, 1.15f, 35) - 0.5f); }
static const shards S = shatter(V(-3.0f, 3.0f, 0.0f), V(4.6f, 4.2f, 3.4f), V(0.07f, 1, 0.04f), -8, {V(5.0f, 3.6f, 3.2f), V(0.44f, 0.30f, 0.34f), 0.045f, 3.5f, 0.12f, 0.12f}, 477, [](v3 p) { return 0.8f * step01(0.22f, 0.44f, gn(p * V(0.38f, 0.42f, 0.4f) + V(9, 0, 7), 95)) * step01(-1.2f, -2.2f, p.x); });
static inline v3 bow(v3 p) { return mix(p, warped(p, 2.3f, 0.10f, 3), step01(-0.9f, -2.2f, p.x)); }
static const lumpq BITS[] = { knock({{-1.35f, 0.12f, 2.05f}, {0.55f, 0.32f, 0.38f}, 0.5f, 0.1f, 0.26f, 37}), knock({{-0.52f, -0.04f, 2.22f}, {0.24f, 0.16f, 0.19f}, 1.3f, 0.0f, -0.1f, 43}), knock({{-4.35f, 0.05f, 2.28f}, {0.42f, 0.27f, 0.32f}, -0.3f, 0.1f, 0.1f, 53}) };
static float base(v3 p) {
	const v3 w = bow(p); const float still = step01(-0.9f, -2.2f, p.x), c = split_x(w);
	const v3 q = c < 0 ? lie(w - L_.at, L_) + V(-4.0f, -0.35f, 0) : lie(w - B_.at, B_);                                    // 裂缝左边那一半自己歪着，石层比右边陡，也沉下去一截
	float d = cracked(w, S, [&](v3 z) { return form(q + (z - w)); }) + 0.07f * chips(p * V(1.0f, 0.55f, 1.0f), 1.45f, 41) * mix(0.35f, 1.0f, still);
	const float s = p.y + 0.1f * p.x + 20.0f; d = smax(d, out(p, LEFT) + 0.5f * (notches(s, 1.35f, 25) - 0.4f) + 0.16f * (notches(s, 0.36f, 26) - 0.5f), 0.03f);
	d = std::fmax(d, -2.55f - p.z);
	const float wide = 0.016f + 0.045f * step01(0.2f, 4.6f, p.y);
	d = carve(d, std::fmax(std::fmax(std::fabs(c) - wide, 0.25f - p.y), 0.9f - p.z), 0.008f);
	d = smax(d, roof(p), 0.03f);
	for (const lumpq& b : BITS) d = smin(d, lump_d(p, b) + 0.014f * chips(p, 0.22f, 49), 0.010f);
	return smin(d, foot(p, 2.15f), 0.03f);
}
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) { if (split_x(p) < 0) { n = lie(n, L_); return lie(p - L_.at, L_) + L_.at; } n = lie(n, B_); return lie(p - B_.at, B_) + B_.at; }
static float fresh(v3 p) { return 0; }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.65f, p.y * 0.09f, p.z * 0.4f + 5.0f), 87)); }
#define LULL_ALL
#define LULL(p) (V(mix(0.45f, 1.0f, step01(-0.9f, -1.7f, (p).x)), step01(HIGH - 0.64f, HIGH - 1.1f, (p).y), 1) * step01(0.05f, 0.35f, foot(p, 2.15f)))      // 绳子搭着的沿、台面、泥上不许起伏
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 3.0f, V(70.0f, 6.3f, 0), V(66.5f, 7.0f, 0), V(72.0f, 6.5f, 0), 6.5f, 0.0f, 1.25f, 0.85f, 0.24f); return c; }
extern "C" void prepare() {
	SHUT = 0.10f; EDGE = 0.7f;
	hew(BOX, {0.030f, 0.0115f, 2.6f, 460, 0.0010f, 0.090f, 1.6f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p) * step01(HIGH - 0.75f, HIGH - 1.2f, p.y); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 60.0f, 0.6f, 0.1f, 0.8f, 0.3f); return c; }
static const float TONE = 0.72f;
static float lip(v3 p) { return std::fmax(HIGH - 0.6f - p.y, 0.0f); }
static float wetfoot(v3 p) { return step01(0.8f, 0.05f, p.y); }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
