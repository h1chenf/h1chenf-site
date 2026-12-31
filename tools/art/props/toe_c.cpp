// 近处的黑石头之二（崖脚后一间右下角，七米长，露出水面一米七）：从坡上滚下来的三大块，泡在水边。最大一块歪着立在画面右边，
// 一片厚石板靠在它左边，一头插进水里；再往左隔着一条水，还有半块露着头。整个从右往左低下去，没进水里。
// 压住画面右下角，把原来那颗圆溜溜的黑球换掉。没进水的只做二十公分。
// 原点：第一章 (156.0, -0.87, 3.7)，崖脚后试验间里就是 (14.0, 0, 3.7)。y 0 是路面，水面 -0.34。
#include "core.hpp"
#define FLOOR_Y -0.56f
static const box BOX = {{-4.00f, -0.56f, -2.00f}, {3.90f, 1.95f, 2.10f}};
#include "cliff.hpp"
#include "scan.hpp"
static const v3 LAY = norm(V(-0.30f, 1.0f, 0.10f));
static const int SEED = 17;
static const lumpq ROCK[] = {
	knock({{2.60f, 0.14f, -0.10f}, {1.62f, 1.30f, 1.32f}, 0.42f, 0.10f, 0.26f, 12}),          // 最大一块，歪着
	knock({{0.42f, -0.10f, 0.50f}, {1.46f, 0.40f, 0.96f}, -0.20f, 0.16f, 0.33f, 9}),          // 靠着它的厚石板
	knock({{-2.35f, -0.46f, 0.10f}, {0.85f, 0.38f, 0.66f}, 0.65f, 0.08f, -0.16f, 14}),       // 隔着一条水的半块
	knock({{1.55f, -0.42f, 0.10f}, {1.30f, 0.58f, 1.10f}, -0.5f, 0.0f, 0.10f, 21}),          // 垫在底下的，石板底下不许透亮
	knock({{2.30f, -0.44f, 1.42f}, {0.56f, 0.24f, 0.36f}, 0.9f, 0.1f, -0.12f, 27}),
	knock({{-1.10f, -0.50f, 1.15f}, {0.30f, 0.18f, 0.24f}, 0.3f, 0.0f, 0.10f, 33}),
	knock({{3.30f, 1.20f, 0.55f}, {0.62f, 0.34f, 0.50f}, 0.2f, 0.2f, 0.52f, 37}) };
static float form(v3 p) { float d = 9; for (const lumpq& q : ROCK) d = std::fmin(d, lump_d(p, q, 0.05f)); return d; }
static float broken(v3 p) { return 0.30f * step01(0.10f, 0.40f, gn(p * V(0.6f, 0.7f, 0.6f), 95)) + 0.5f * step01(0.45f, 0.10f, len(p - V(1.35f, 0.95f, 0.9f)) - 0.35f); }
static const shards S = shatter(V(0.0f, 0.3f, 0.0f), V(4.2f, 1.6f, 2.2f), LAY, 6, {V(2.4f, 1.3f, 1.5f), V(0.44f, 0.30f, 0.36f), 0.034f, 5.0f, 0.14f, 0.12f}, SEED, broken);
static float base(v3 p) {
	const v3 w = warped(p, 1.7f, 0.05f, 1);
	return cracked(w, S, form) + 0.045f * chips(p * V(1.0f, 0.7f, 1.0f), 0.85f, 21) + 0.022f * fbm(p * 0.8f, 2, 77);
}
#define LULL(p) V(0.40f, 0.40f, 0.9f)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 0.6f, V(34.0f, 5.0f, 0), V(38.0f, 5.0f, 0), V(30.5f, 5.0f, 0), 4.6f, 160.0f, 1.05f, 0.62f, 0.15f, 0.25f); return c; }          // 倒过来贴的：一道斜的长缝，两边是大块素的
#include "toe_end.hpp"
