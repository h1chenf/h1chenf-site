// 整块台（靠独木梯 zc_ladder_log 的，三米高）：一整块没有层的大石头，正面就两三个大断面，右下角整个崩掉了：一道斜沿往右上走，底下是个掏进去的豁口，崩下来的那块翻倒在前头，朝上的断面接着光。左边三分之一沿一道大斜缝劈开了，歪着往外滑。
// 右头的断面朝右转七十来度，整片接光。跟别的一层一层的崖站在一起，这一件最素。
// 独木梯放 (0.72, 0, 0)：梯头搭在石台沿上，沿在 x = 0、z 从 -0.4 到 0.4 那一段是直的。底下的石头都不碰着梯身。
#include "core.hpp"
#define FLOOR_Y -0.45f
static const box BOX = {{-7.10f, -0.45f, -2.70f}, {1.35f, 3.50f, 3.05f}};
#include "cliff.hpp"
#include "pile.hpp"
#define SIDE_U 0.42f
#include "scan.hpp"
static const float HIGH = 3.0f, BARE = -1.55f;
#define RIM(x) (0.28f * step01(-4.6f, -3.0f, x) * step01(-1.6f, -2.2f, x))
#include "ladder.hpp"

static const v3 LAY = norm(V(0.14f, 1.0f, 0.05f));
// 右边三分之二：两个大的正面、右头接光的断面、棱上再掰两刀
static const plane M_[] = { thru(V(-0.30f, 0.10f, 0.95f), V(-3.2f, 1.6f, 1.98f)), thru(V(0.20f, 0.17f, 0.965f), V(-2.0f, 1.6f, 2.02f)), thru(V(0.60f, 0.16f, 0.78f), V(-0.72f, 1.9f, 1.62f)), thru(V(0.10f, 0.62f, 0.78f), V(-1.9f, 2.62f, 1.84f)) };
static const plane FACE = thru(V(0.93f, 0.02f, 0.36f), V(0.0f, 3.0f, 0.0f));
static float face(v3 z) { return out(z, FACE) + 0.13f * step01(0.02f, -0.02f, z.y - 1.36f + 0.34f * z.z + 0.13f * (notches(z.z + 9.0f, 0.55f, 91) - 0.5f)) + 0.020f * std::fmax(chips(z * V(1.0f, 0.8f, 0.8f), 0.90f, 93), -0.4f); }      // 靠梯子的断面：下半截比上半截缩进去一拃，上半截的底沿斜着压过来，留一道黑影（反过来凸出来的话，坎上一片白，像粘了根骨头）
// 右后头的角整个崩掉了：剩一级一人来高的台，崩剩的一块还搁在上头。没有这一缺，涂黑了右边就是一条笔直的方头
static const plane GONE_[] = { thru(V(-0.30f, -0.94f, 0.12f), V(0.55f, 1.98f, -1.7f)), thru(V(-0.74f, -0.10f, 0.66f), V(0.24f, 2.5f, -0.98f)) };
static const plane TOE_[] = { thru(V(0.18f, 0.96f, 0.20f), V(-0.6f, 0.36f, 1.5f)), thru(V(0.10f, 0.08f, 0.99f), V(-1.0f, 0.3f, 2.16f)), thru(V(0.82f, 0.20f, 0.54f), V(0.12f, 0.2f, 1.5f)), thru(V(-0.85f, 0.35f, 0.4f), V(-2.6f, 0.3f, 1.8f)), thru(V(0.2f, 0.1f, -0.97f), V(-0.6f, 0.2f, 0.72f)) };      // 豁口底下剩的一级矮的
// 右下角崩掉的那一片：上头一道往右上走的沿，里头往后缩一米
static const plane LOST_[] = { thru(V(-0.44f, 0.89f, -0.14f), V(-0.9f, 1.28f, 1.7f)), thru(V(-0.50f, 0.17f, -0.85f), V(-1.1f, 0.8f, 0.92f)) };
// 崩下来的那块，翻倒在豁口前头
static const tumbled C_ = {V(-1.02f, 0.24f, 2.14f), 0.24f, 0.16f, -0.42f, 0, 0, 20.0f, 1.0f, 391, V(2.0f, 2.0f, 0.4f)};
static const plane W_[] = { side(0.06f, 1.0f, 0.05f, 0.30f), side(0.0f, -1.0f, 0.1f, 0.42f), side(0.10f, 0.12f, 0.99f, 0.36f), side(-0.1f, 0.0f, -0.99f, 0.50f), side(0.90f, 0.35f, 0.25f, 0.70f), side(-0.72f, 0.55f, 0.42f, 0.66f), side(-0.95f, -0.2f, 0.1f, 0.82f), side(0.55f, 0.10f, 0.83f, 0.62f) };
// 左边劈开的那一块：自己歪着
static const tumbled B_ = {V(-5.0f, 1.25f, 0.45f), -0.16f, 0.09f, 0.255f, 0, 0, 20.0f, 1.1f, 371, V(-1.2f, -0.3f, 0.6f)};
static const plane V_[] = { side(0.05f, 0.12f, 0.99f, 1.52f), side(-0.52f, 0.10f, 0.85f, 1.86f), side(-0.94f, -0.10f, 0.32f, 1.92f), side(0.10f, 0.99f, -0.02f, 1.76f), side(-0.45f, 0.72f, 0.52f, 1.86f), side(0.80f, 0.10f, 0.60f, 1.62f) };
static inline float split_x(v3 p) { return p.x + 3.62f + 0.40f * (p.y - 1.5f) + 0.16f * p.z + 0.07f * gn(V(1.0f, p.y * 1.1f, p.z * 0.7f), 33) + 0.13f * (notches(p.y + 5.0f, 0.85f, 35) - 0.5f); }
static const shards S = shatter(V(-2.4f, 1.4f, 0.0f), V(3.6f, 2.6f, 3.4f), LAY, 12, {V(4.6f, 3.6f, 3.0f), V(0.46f, 0.36f, 0.36f), 0.050f, 4.0f, 0.10f, 0.12f}, 381, [](v3 p) { return 0.8f * step01(0.60f, 0.10f, std::fabs(out(p, LOST_[0]))) * step01(0.3f, 1.0f, p.z); });
static const shards S2 = shatter(V(0, 0, 0), V(3.0f, 3.0f, 2.6f), norm(V(0.62f, 0.78f, 0.10f)), -14, {V(4.4f, 3.0f, 2.8f), V(0.42f, 0.32f, 0.34f), 0.050f, 5.0f, 0.12f, 0.12f}, 383, [](v3 p) { return 0.6f * step01(0.7f, 1.2f, p.y) * step01(0.2f, 0.9f, -p.x); });
static float main_(v3 w) { return cracked(w, S, [](v3 z) { return std::fmin(smax(smax(smax(inside(z, M_, 4, 0.03f), face(z), 0.02f), std::fmax(0.035f - split_x(z), -inside(z, GONE_, 2, 0.02f) - 0.07f * (notches(z.y + 9.0f + 0.4f * z.z, 0.42f, 95) - 0.5f)), 0.02f), -inside(z, LOST_, 2, 0.02f), 0.025f), inside(z, TOE_, 5, 0.03f)); }); }
static float fell_(v3 w) { return inside(lie(w - C_.at, C_), W_, 8, 0.025f) + 0.03f * chips(w, 0.5f, 47); }
static float wedge_(v3 w) { const v3 q = lie(w - B_.at, B_); return cracked(q, S2, [](v3 z) { return inside(z, V_, 6, 0.03f); }); }
static float left_(v3 w) { return std::fmax(wedge_(w), split_x(w) + 0.05f + 0.05f * step01(0.4f, 2.6f, w.y)); }
static float back_(v3 w) { return std::fmax(std::fmax(w.z + 0.35f, w.x + 1.2f), 0.75f * (w.y - 2.5f)); }                      // 两块当中、后头垫实的，不然看得穿
static inline v3 bow(v3 p) { return mix(p, warped(p, 1.9f, 0.09f, 3), step01(-0.7f, -1.8f, p.x)); }
static const lumpq BITS[] = { knock({{0.46f, 2.12f, -1.72f}, {0.26f, 0.17f, 0.24f}, 0.7f, 0.12f, -0.20f, 61}), knock({{-2.75f, 0.03f, 2.26f}, {0.38f, 0.23f, 0.28f}, 0.5f, 0.1f, 0.24f, 37}), knock({{0.02f, -0.05f, 2.18f}, {0.20f, 0.13f, 0.17f}, 1.3f, 0.0f, -0.1f, 43}), knock({{-3.42f, 0.02f, 2.36f}, {0.26f, 0.17f, 0.21f}, -0.3f, 0.1f, -0.2f, 53}), knock({{-2.12f, -0.03f, 2.46f}, {0.20f, 0.13f, 0.16f}, 0.8f, 0.1f, 0.1f, 59}) };
static float base(v3 p) {
	const v3 w = bow(p); const float still = step01(-0.7f, -1.8f, p.x);
	float d = std::fmin(std::fmin(main_(w), left_(w)), back_(w)) + (0.07f * chips(p * V(1.0f, 0.75f, 1.0f), 1.45f, 41) + 0.05f * fbm(p * 0.55f, 2, 79)) * mix(0.25f, 1.0f, still);
	d = std::fmin(d, fell_(p));
	d = smax(d, std::fmax(-6.95f - p.x, -2.55f - p.z), 0.03f);
	d = smax(d, roof(p), 0.03f);
	for (const lumpq& q : BITS) d = smin(d, lump_d(p, q) + 0.014f * chips(p, 0.22f, 49), 0.010f);
	return smin(d, foot(p - V(0.45f, 0, 0), 2.15f), 0.03f);
}
static const field& APART(); static const field& FELL();
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) { if (FELL().at(p) < 0) { n = lie(n, C_); return lie(p - C_.at, C_) + C_.slide; } if (APART().at(p) >= 0) return p; n = lie(n, B_); return lie(p - B_.at, B_) + B_.slide; }
static float fresh(v3 p) { return 0; }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }
#define LULL_ALL
#define LULL(p) (V(mix(0.5f, 1.0f, step01(-1.0f, -1.7f, (p).x)), std::fmax(step01(2.36f, 1.9f, (p).y), 0.6f * step01(-1.75f, -1.95f, (p).z)), 1) * step01(0.05f, 0.35f, foot((p) - V(0.45f, 0, 0), 2.15f)))      // 梯头搭着的沿、台面、泥上不许起伏
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 1.5f, V(42.0f, 7.6f, 0), V(40.0f, 7.8f, 0), V(43.0f, 7.5f, 0), 6.0f, 0.0f, 1.45f, 0.85f, 0.20f); return c; }
static const field& APART() { static const field f = whose([](v3 p) { const v3 w = bow(p); return left_(w) - std::fmin(main_(w), back_(w)); }); return f; }
static const field& FELL() { static const field f = whose([](v3 p) { const v3 w = bow(p); return fell_(p) - std::fmin(std::fmin(main_(w), left_(w)), back_(w)); }); return f; }
extern "C" void prepare() {
	SHUT = 0.10f; EDGE = 0.8f;
	hew(BOX, {0.028f, 0.0110f, 2.6f, 460, 0.0010f, 0.090f, 1.4f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p) * step01(HIGH - 0.75f, HIGH - 1.1f, p.y) * mix(0.05f, 1.0f, step01(0.12f, 0.40f, -out(p, FACE))); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 120.0f, 0.2f, 0.5f, 0.8f, 0.3f); return c; }
static const float TONE = 0.90f;
static float lip(v3 p) { return std::fmax(HIGH - 0.6f - p.y, 0.0f); }
static float wetfoot(v3 p) { return step01(0.7f, 0.05f, p.y); }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
