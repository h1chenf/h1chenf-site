// 石阶底下的崖身之二：三大块。左边一整块大石头平平地立着；当中一条窄的自己掉下去一米，上头留一个黑口子；右边一块最大，肚子以下掏空了，探着。
// 掉下来的一块斜搁在左脚的台子上。石头方方正正地裂，每一刀都歪一点，没有两道缝平行。
#include "core.hpp"
#define FLOOR_Y -10.60f
static const box BOX = {{-4.62f, -10.60f, -1.80f}, {4.62f, 3.95f, 3.90f}};
#include "cliff.hpp"
#include "scan.hpp"
#include "rise.hpp"
static const v3 LAY = norm(V(0.20f, 1.0f, 0.10f));                                                                     // 石头裂的方向跟路反着，往右低十来度：横平竖直地裂，看着就是砌的墙
static const int SEED = 11;
#define TURN_ 17
static const plane FL = thru(V(-0.13f, 0.085f, 0.985f), V(-2.4f, -0.5f, 1.48f)), FR = thru(V(0.10f, -0.035f, 0.99f), V(2.3f, 1.0f, 1.92f)), FM = thru(V(0.03f, 0.10f, 0.99f), V(-0.2f, -2.0f, 0.98f));
static const plane CUT1 = thru(V(0.965f, 0.21f, 0.14f), V(-0.92f, -1.0f, 1.5f)), CUT2 = thru(V(-0.975f, -0.13f, 0.18f), V(0.55f, -0.5f, 1.6f)), DROP = thru(V(0.24f, 1.0f, 0.12f), V(-0.2f, -0.02f, 0.9f));
static const plane HOLLOW[] = { thru(V(0.21f, 1.0f, 0.30f), V(2.2f, -2.05f, 1.9f)), thru(V(-0.95f, -0.30f, 0.10f), V(-0.35f, -3.4f, 1.6f)), thru(V(0.05f, 0.10f, -1.0f), V(2.4f, -3.8f, 0.62f)), thru(V(-0.05f, -1.0f, -0.22f), V(2.4f, -5.15f, 1.6f)) };
static const plane BENCH[] = { thru(V(-0.16f, 1.0f, 0.16f), V(-2.4f, -4.35f, 1.9f)), thru(V(-0.10f, 0.04f, 0.99f), V(-2.4f, -5.2f, 2.50f)), thru(V(0.90f, 0.10f, 0.40f), V(0.15f, -5.2f, 2.4f)) };
static const plane FOOT = thru(V(0.12f, 0.14f, 0.98f), V(2.5f, -5.9f, 1.95f));
static const plane BASE[] = { thru(V(-0.13f, 1.0f, 0.20f), V(-0.5f, -7.75f, 2.4f)), thru(V(0.05f, 0.05f, 0.99f), V(0.0f, -8.8f, 2.86f)) };       // 最底下的宽石台
static const plane LEFT = thru(V(-0.92f, 0.03f, 0.39f), V(-3.58f, -2.0f, 1.62f)), RIGHT = thru(V(0.95f, 0.04f, 0.31f), V(3.60f, 1.0f, 1.90f));
static float form(v3 z) {
	const float k = 0.03f;
	float a = smax(out(z, FL), out(z, CUT1) + 0.16f * (notches(z.y + 9.0f, 1.3f, 211) - 0.5f), k);
	float m = smax(out(z, FM), out(z, DROP), k);
	float r = smax(out(z, FR), out(z, CUT2) + 0.20f * (notches(z.y + 9.0f, 1.6f, 213) - 0.5f), k);
	r = carve(r, inside(z, HOLLOW, 4, 0.05f), k);
	r = std::fmin(r, smax(out(z, FOOT), z.y + 5.0f - 0.10f * z.x, k));
	float back = z.z - 0.30f;                                   // 三块后头垫实
	float d = std::fmin(std::fmin(a, m), std::fmin(r, back));
	d = std::fmin(d, inside(z, BENCH, 3, 0.05f));
	const float g = smax(out(z, BASE[0]) + 0.14f * (notches(z.x + 21.0f, 2.2f, 217) - 0.5f), out(z, BASE[1]) + 0.18f * (notches(z.x + 11.0f, 2.7f, 219) - 0.5f), k);
	d = std::fmin(d, carve(g, slit(z, V(1.35f, -9.0f, 2.6f), V(0.96f, -0.24f, 0.06f), 0.030f, 0.24f, 215), 0.02f));
	return smax(d, ends(z, LEFT, RIGHT, 25), 0.03f);
}
static float broken(v3 p) {
	float g = std::fmin(std::fabs(inside(p, HOLLOW, 4)), std::fabs(ends(p, LEFT, RIGHT, 25)) + 0.15f);
	g = std::fmin(g, std::fabs(out(p, CUT1)) + 0.12f + sat(p.y - 1.0f)); g = std::fmin(g, std::fabs(out(p, CUT2)) + 0.16f);
	g = std::fmin(g, std::fabs(p.y - deck(p)) + 0.25f);
	return sat(step01(0.40f, 0.06f, g) + 0.25f * step01(0.22f, 0.42f, gn(p * V(0.5f, 0.7f, 0.5f) + V(4, 0, 9), 95)));
}
static const lumpq FALLEN = knock({{-1.15f, -3.86f, 2.18f}, {0.92f, 0.46f, 0.50f}, 0.25f, 0.10f, 0.46f, 17});
static const lumpq SMALL[] = { knock({{-2.62f, -4.40f, 2.36f}, {0.30f, 0.19f, 0.26f}, 0.7f, 0.1f, 0.2f, 23}), knock({{0.02f, -4.36f, 1.95f}, {0.24f, 0.15f, 0.22f}, -0.4f, 0.2f, -0.3f, 29}) };
static float rubble(v3 p, v3 w) { float d = lump_d(w, FALLEN, 0.02f) + 0.03f * chips(p, 0.45f, 41); for (const lumpq& q : SMALL) d = smin(d, lump_d(p, q) + 0.012f * chips(p, 0.20f, 43), 0.010f); return d; }
#define MORE rubble
#define CHOP {V(4.6f, 3.2f, 1.5f), V(0.38f, 0.24f, 0.28f), 0.050f, 9.0f, 0.14f, 0.18f}        // 要么很大一块要么很碎，中不溜的一格一格最像砌的
#include "rise_mid.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", -1.4f, V(57.5f, 5.2f, 0), V(57.5f, 6.1f, 0), V(57.5f, 4.3f, 0), 9.0f, 90.0f, 1.15f, 0.95f, 0.24f); return c; }      // 没有层的一大片，横过来贴：三大块自己裂成什么样看大形，石面只要素
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 35.0f, 0, 0, 0.8f, 0.3f); return c; }
#define FRESH(p) (step01(0.16f, 0.02f, inside(p, HOLLOW, 4)) * step01(-0.55f, 0.05f, gn(p * 0.9f, 91)))
#include "rise_end.hpp"
