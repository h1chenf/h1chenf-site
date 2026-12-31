// 雾里的剥皮石山（崖脚后一间后头左边，五十米宽、三十米高、七米厚）：一整块大石头的光山头，像洋葱一样一层一层往下剥皮。
// 剥到一半：外头那层只剩左上一大片，边上翘着断成弧形的沿；当中那层再短一截；最里头是新露出来的光面，雨水从上头冲下来几道黑印子。
// 轮廓是鼓的，到半腰往里一收，底下一摊剥下来的石板，往右低进雾里。跟断墙那道往右上的斜线夹出一个口子，天从当中亮出来。
// 原点：第一章 (142, -0.87, -34)，崖脚后试验间里就是 (0, 0, -34)。一薄片，不用再压扁。
#include "core.hpp"
#define FLOOR_Y -7.0f
#define BIG 4.0f                                          // 底下的数都照小的写，出来乘四
static const box BOX = {{-46.0f, -7.0f, -5.0f}, {4.0f, 24.0f, 4.6f}};
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.62f, 1.0f, 0.30f));
// 轮廓：鼓着往右下弯，半腰收进去一级，再慢慢低下去
static const float RIDGE[][2] = {{-11.40f, -2.20f}, {-11.40f, 6.30f}, {-9.40f, 6.05f}, {-7.90f, 5.62f}, {-6.70f, 5.05f}, {-5.75f, 4.42f}, {-5.10f, 3.86f}, {-4.66f, 3.40f}, {-4.74f, 3.26f}, {-4.24f, 2.66f}, {-3.86f, 2.06f}, {-3.66f, 1.62f}, {-3.71f, 1.52f}, {-3.46f, 0.98f}, {-3.05f, 0.66f}, {-2.45f, 0.38f}, {-1.60f, 0.08f}, {-0.60f, -0.30f}, {0.60f, -0.80f}, {0.80f, -2.20f}};      // 肩膀一路鼓着往右下弯，越往下越陡，两层皮断掉的地方各低一级；到脚底下才一收，低低地伸出去
// 山身：边上圆圆地鼓过来，不是纸板剪的
static float dome(v3 q) {
	const float t = -poly_d(q.x + 0.05f * gn(q * 0.6f, 3) + 0.05f * (notches(q.y + 0.35f * q.x + 20.0f, 0.47f, 5) - 0.5f), q.y + 0.05f * gn(q * 0.6f, 4), RIDGE, 20), T = 1.9f, R = 1.05f, zb = -0.75f + 0.045f * (q.y - 2.0f) * 0;
	const float k = std::fmax(T - t, 0.0f) * (R / T), h = std::fmax(q.z - zb, 0.0f); return (std::sqrt(k * k + h * h) - R) * 0.86f;
}
// 剥皮的边：弧形的沿，一段一段折着断
static float rim(v3 q, float cx, float cy, float r, float squash, float rag, int s) {
	const float a = std::atan2((q.y - cy) * squash, q.x - cx), rr = std::hypot(q.x - cx, (q.y - cy) * squash);
	return rr - r - rag * (notches(a * r + 40.0f, 0.62f, s) - 0.5f) - 0.4f * rag * (notches(a * r + 40.0f, 0.21f, s + 1) - 0.5f);
}
static float shell1(v3 q) { return smax(rim(q, -8.9f, 5.5f, 3.45f, 1.05f, 0.16f, 11), 0.0f - 9.0f, 0.02f); }          // 最外头一层：左上一大片
static float shell2(v3 q) { return smin(rim(q, -8.0f, 4.4f, 4.05f, 1.12f, 0.20f, 13), rim(q, -3.9f, 1.45f, 0.62f, 0.8f, 0.10f, 17), 0.02f); }      // 当中一层，右下另外剩一小片
static const lumpq BITS[] = { knock({{-3.30f, 0.60f, 0.42f}, {0.40f, 0.11f, 0.28f}, 0.3f, 0.2f, -0.55f, 31}), knock({{-5.10f, 0.72f, 0.90f}, {0.62f, 0.17f, 0.36f}, 0.6f, 0.4f, -0.30f, 41}), knock({{-1.55f, 0.18f, 0.30f}, {0.20f, 0.09f, 0.17f}, 0.9f, 0.0f, 0.22f, 43}) };
static float form(v3 q) {
	float o = dome(q + V(0, 0, 0.30f));                                                                                  // 最里头新露出来的光面
	o = std::fmin(o, smax(dome(q + V(0, 0, 0.13f)), shell2(q), 0.012f)); o = std::fmin(o, smax(dome(q), shell1(q), 0.012f));
	const float foot = 0.62f - 0.24f * (q.x + 3.4f) + 0.10f * gn(q * 1.1f, 9) - 0.80f * std::fmax(q.z - 0.1f, 0.0f);          // 山脚剥下来的一摊，低低的，藏在雾里
	o = smin(o, smax((q.y - foot) * 0.75f, dome(q - V(0, 0, 0.35f)), 0.05f), 0.05f);
	for (const lumpq& b : BITS) o = std::fmin(o, lump_d(q, b));
	// 两道斜着的大裂缝
	o = carve(o, std::fmax(std::fabs(q.x + 6.55f + 0.42f * (q.y - 3.0f) + 0.10f * gn(V(q.y * 1.3f, 1, 0), 51)) - 0.020f, 1.6f - q.y), 0.012f);
	return smax(o, -1.20f - q.z, 0.02f);
}
static float broken(v3 q) { return step01(0.12f, 0.55f, -poly_d(q.x, q.y, RIDGE, 20)) * 0.9f * step01(0.20f, 0.03f, std::fmin(std::fabs(shell1(q)), std::fabs(shell2(q)))); }      // 轮廓上不许碎：碎了隔着雾像一丛树
static const int SEED = 9;
static const shards S = shatter(V(-5.6f, 2.0f, -0.2f), V(6.2f, 4.4f, 1.4f), LAY, 20, {V(5.0f, 3.6f, 1.6f), V(0.34f, 0.26f, 0.26f), 0.030f, 6.0f, 0.10f, 0.20f}, SEED, broken);
static float base(v3 p) {
	const v3 q = p * (1.0f / BIG), w = warped(q, 1.9f, 0.03f, 1);
	return (cracked(w, S, form) + 0.018f * chips(q * V(1.0f, 0.7f, 1.0f), 0.60f, 21) + 0.012f * fbm(q * 0.9f, 2, 77)) * BIG;
}
static float fresh(v3 p) { return 0.0f; }
#define LULL(p) V(0.30f, 0.20f, 0.55f)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", 9.0f, V(26.0f, 5.0f, 0), V(30.0f, 5.0f, 0), V(24.0f, 4.8f, 0), 9.0f, 34.0f, 2.8f, 0.50f, 0.40f); return c; }
extern "C" void prepare() {
	SHUT = 0.30f; EDGE = 0.0f; SLIM = 0.40f;
	hew(BOX, {0.17f, 0.070f, 2.3f, 26, 0.0032f, 0.36f, 5.0f}, base, [](v3 p, v3 n) { return n.y > -0.25f ? 0.7f : 0.0f; });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 1.2f, 1.0f, 75.0f, 0.5f, 0.4f, 0.8f, 0.3f); return c; }
static const float TONE = 0.85f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
static float tint(v3 p) {                                    // 隔着雾看：外头那层老皮深，新露出来的光面浅，水冲下来的黑印子一道一道；朝天的面压住，不然像积雪
	const v3 q = p * (1.0f / BIG), n = MID.up(p, 0.45f); const float lit = step01(-0.05f, 0.25f, dot(G.up(p, 0.14f), SUN)), in = step01(-0.06f, 0.06f, std::fmin(shell1(q), shell2(q)));
	const float x = q.x + 0.25f * (q.y - 3.0f) + 0.12f * gn(V(q.x, q.y * 0.35f, 0), 61), run = step01(0.10f, 0.42f, gn(V(x * 2.4f, q.y * 0.16f, 3.0f), 63) + 0.4f * gn(V(x * 6.0f, q.y * 0.2f, 5.0f), 64));
	return mix(0.72f, 1.10f, in) * (1.0f - 0.45f * run * step01(4.9f, 3.6f, q.y)) * (1.0f - 0.25f * step01(0.10f, 0.65f, -n.x)) * mix(1.0f, 0.42f, lit) * mix(0.45f, 1.0f, step01(-0.55f, 0.30f, jut(G, p, 0.9f)));
}
#define SHADE(p) tint(p)
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
