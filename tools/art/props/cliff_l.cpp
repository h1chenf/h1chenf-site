// 刀切崖（钉铁梯 zc_ladder_iron 的，四米高）：一层一层往右下斜的厚石板，到右头齐刷刷断开，一面从地上直到台面，像刀切的。离断面一米五又裂开一道缝，从顶上张着口往下合：
// 钉着铁梯的这一大片自己也快要掉了，已经往下沉了半拃，石层在缝两边错开。硬的层探着，软的层缩进去，成几道斜着的黑缝。
// 铁梯放 (0, 0, -0.15)，朝右转 77 度：z 从 -0.95 到 0.35 那一条是平的，差不到五厘米；前后的石头都不比这一面探得更出去。
#include "core.hpp"
#define FLOOR_Y -0.45f
static const box BOX = {{-6.95f, -0.45f, -2.70f}, {0.95f, 4.20f, 2.85f}};
#include "cliff.hpp"
#include "pile.hpp"
#define SIDE_U 0.36f
#include "scan.hpp"
static const float HIGH = 4.0f, BARE = -1.50f;
#include "ladder.hpp"

static const plane RIGHT = thru(V(0.974f, 0.0f, 0.225f), V(0.0f, 0.0f, -0.15f)), LEFT = thru(V(-0.90f, 0.10f, 0.42f), V(-6.05f, 2.0f, 1.7f));
static const leaf L_ = {-4.6f, -2.6f, 7, {{-2.45f, -9, 9, 1.98f}, {-1.95f, -9, 9, 1.46f}, {-0.52f, -9, 9, 2.06f}, {-0.30f, -9, 9, 1.62f}, {1.12f, -9, 9, 1.90f}, {1.58f, -9, 9, 1.40f}, {4.4f, -9, 9, 1.78f}}, 701};
static const tumbled B_ = {V(-3.0f, 2.0f, 0.0f), 0.0f, 0.0f, -0.262f, 0, 0, 20.0f, 1.1f, 341, V(0, 0, 0)};
static inline float crack_x(v3 p) { return p.x + 1.50f + 0.095f * (p.y - 2.0f) + 0.10f * p.z + 0.05f * gn(V(1.0f, p.y * 1.1f, p.z * 0.7f), 33) + 0.10f * (notches(p.y + 5.0f, 0.95f, 35) - 0.5f); }
static const shards S = shatter(V(0, 0, 0), V(5.6f, 5.0f, 3.4f), V(0.02f, 1, 0.05f), -6, {V(4.2f, 2.4f, 2.8f), V(0.42f, 0.28f, 0.32f), 0.050f, 4.0f, 0.16f, 0.12f}, 351, [](v3 z) { return 0.75f * step01(0.24f, 0.44f, gn(z * V(0.42f, 0.5f, 0.4f) + V(4, 0, 7), 95)) * step01(1.2f, 0.4f, z.x); });
static inline v3 bow(v3 p) { return mix(p, warped(p, 1.9f, 0.08f, 3), step01(-1.2f, -2.4f, p.x)); }
static inline v3 flat_(v3 w) { return lie(w - B_.at + V(0, 0.13f * (crack_x(w) > 0 ? 1.0f : 0.0f), 0), B_); }      // 裂开的那一片往下沉了半拃：石层跟着错开
static float mass(v3 w) { const v3 z = flat_(w); return cracked(z, S, [](v3 u) { return leaf_d(u, L_); }); }
static const lumpq BITS[] = { knock({{-3.62f, 0.02f, 2.20f}, {0.46f, 0.30f, 0.34f}, 0.5f, 0.1f, 0.22f, 37}), knock({{-2.86f, -0.05f, 2.38f}, {0.22f, 0.15f, 0.18f}, 1.3f, 0.0f, -0.1f, 43}), knock({{-5.35f, 0.0f, 2.25f}, {0.30f, 0.20f, 0.24f}, -0.3f, 0.1f, 0.1f, 53}) };
static float base(v3 p) {
	const v3 w = bow(p); const float still = step01(-1.2f, -2.4f, p.x);
	float d = mass(w) + 0.05f * chips(p * V(1.0f, 0.55f, 1.0f), 1.20f, 41) * mix(0.4f, 1.0f, still);
	const float s = p.y + 0.27f * p.x + 20.0f; d = smax(d, out(p, LEFT) + 0.50f * (notches(s, 1.15f, 25) - 0.4f) + 0.15f * (notches(s, 0.32f, 26) - 0.5f), 0.03f);
	d = smax(d, out(p, RIGHT) + 0.012f * gn(p * 1.4f, 44), 0.012f);                                                 // 断面最后切，棱是利的
	const float c = crack_x(p), wide = 0.010f + 0.024f * std::fmax(p.y - 0.5f, 0.0f);                                  // 裂开的那道缝：顶上两拃宽，往下合上
	d = carve(d, std::fmax(std::fmax(std::fabs(c) - wide, 0.5f - p.y), (0.9f - p.z) - 2.6f * step01(1.4f, 3.7f, p.y)), 0.008f);
	d = smax(d, roof(p) + 0.05f * step01(0.0f, 0.10f, c), 0.03f);
	for (const lumpq& q : BITS) d = smin(d, lump_d(p, q) + 0.014f * chips(p, 0.22f, 49), 0.010f);
	return smin(d, foot(p, 2.15f), 0.03f);
}
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) { n = lie(n, B_); return flat_(p); }
static float fresh(v3 p) { return 0; }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }
#define LULL_ALL
#define LULL(p) (V(mix(0.35f, 1.0f, step01(-1.4f, -2.2f, (p).x)), step01(3.36f, 2.9f, (p).y), 1) * step01(0.05f, 0.35f, foot(p, 2.15f)))      // 靠梯子的面、台面、泥上不许起伏
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", 0.0f, V(12.5f, 3.4f, 0), V(9.0f, 3.4f, 0), V(24.0f, 6.0f, 0), 5.0f, 0.0f, 1.10f, 0.70f, 0.20f); return c; }
extern "C" void prepare() {
	SHUT = 0.10f; EDGE = 0.7f;
	hew(BOX, {0.028f, 0.0110f, 2.6f, 460, 0.0010f, 0.090f, 1.4f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p) * step01(HIGH - 0.75f, HIGH - 1.1f, p.y); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 35.0f, 0.3f, 0.8f, 0.8f, 0.3f); return c; }
static const float TONE = 0.70f;
static float lip(v3 p) { return std::fmax(HIGH - 0.6f - p.y, 0.0f); }
static float wetfoot(v3 p) { return step01(0.7f, 0.05f, p.y); }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
