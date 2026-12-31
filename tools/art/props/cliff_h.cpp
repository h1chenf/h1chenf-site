// 石棱（栈道后头，从石层背后一直往上长出画面，上头四米宽、底下六米、十六米高）：一道往外突的崖棱，左边一条陡边，越往上越往外探，右边一级一级往外放，像山的骨头。
// 整道崖往左上歪十二三度，压在路上头：侧面的画面天生一条一条横着，靠它斜着穿过去。
// 它是给画面撑住的那一道灰：左右两边的影子就是全部。左边一层一层错着出头，越高的探得越远；右边两级肩膀朝天，接着一线光。
// 原点在正面、桥板那么高：y 从 -4.2 到 11.8，上下都伸出画外；z = 0 是最靠前的棱，往后三米插进山里。摆的时候放在 z = -2.6，关掉影子（不然桥板照不到光）。
#include "core.hpp"
#define FLOOR_Y -4.20f
static const box BOX = {{-4.95f, -4.20f, -3.00f}, {5.45f, 11.80f, 0.62f}};
#define SIDE_U 0.42f
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.145f, 1.0f, -0.12f));
static float bed(v3 p) { return dot(LAY, p) + 0.07f * gn(p * 0.6f, 71) + 0.015f * gn(p * 2.4f, 72); }
// 三条石头并着站：中间那条到顶，右边两条一条比一条矮、一条比一条往外
static const plane LEFT = thru(V(-0.950f, -0.215f, 0.20f), V(-2.02f, 2.0f, 0.0f));
static const plane A_[] = { thru(V(-0.34f, 0.0f, 0.94f), V(-0.75f, 4.0f, 0.0f)), thru(V(0.40f, 0.165f, 0.90f), V(-0.75f, 4.0f, 0.0f)), thru(V(0.92f, 0.245f, 0.28f), V(1.62f, 6.0f, -0.4f)) };
static const plane B_[] = { thru(V(0.10f, 0.060f, 0.99f), V(2.0f, 3.0f, -0.62f)), thru(V(0.91f, 0.27f, 0.30f), V(2.95f, 3.0f, -0.8f)), thru(V(0.21f, 1.0f, 0.10f), V(2.3f, 5.05f, -1.0f)) };
static const plane D_[] = { thru(V(0.24f, 0.080f, 0.96f), V(3.0f, 0.5f, -0.30f)), thru(V(0.92f, 0.28f, 0.26f), V(4.10f, 0.5f, -0.8f)), thru(V(0.30f, 1.0f, 0.16f), V(3.4f, 2.35f, -0.9f)) };
static const plane BL = thru(V(-0.91f, -0.27f, 0.30f), V(0.25f, 3.0f, -0.5f)), DL = thru(V(-0.86f, -0.34f, 0.38f), V(1.05f, 1.2f, -0.3f));      // 后两条石头的左边：跟着一起歪，不许直上直下
static float mass(v3 z) {
	float a = smax(inside(z, A_, 3), out(z, LEFT) + 0.62f * (notches(dot(LAY, z) + 9.0f, 1.75f, 209) - 0.45f), 0.03f), b = inside(z, B_, 3, 0.03f), c = inside(z, D_, 3, 0.03f);
	return std::fmin(a, std::fmin(smax(b, out(z, BL), 0.05f), smax(c, out(z, DL), 0.05f)));
}
static float broken(v3 p) {                                  // 碎在影子的边上：左边那条、三道右边、两级肩膀
	float g = std::fabs(out(p, LEFT));
	g = std::fmin(g, std::hypot(std::fmax(-out(p, B_[2]), 0.0f) < 0.05f ? 0.0f : 0.05f, std::fabs(out(p, A_[2]))));
	g = std::fmin(g, std::fabs(out(p, B_[1])) + 0.5f * std::fmax(out(p, B_[2]), 0.0f)); g = std::fmin(g, std::fabs(out(p, D_[1])) + 0.5f * std::fmax(out(p, D_[2]), 0.0f));
	g = std::fmin(g, std::fmin(std::fabs(out(p, B_[2])) + sat(1.4f - p.x), std::fabs(out(p, D_[2])) + sat(2.4f - p.x)));
	return sat(step01(0.80f, 0.08f, g) + 0.15f * step01(0.20f, 0.42f, gn(p * 0.45f + V(1, 0, 7), 95)));
}
static const shards S = shatter(V(0.8f, 3.8f, -1.2f), V(4.6f, 8.6f, 2.6f), LAY, 5, {V(4.4f, 3.6f, 1.6f), V(0.44f, 0.36f, 0.34f), 0.060f, 5.0f, 0.18f, 0.16f}, 117, broken);
static const plane SPUR = thru(V(0.90f, 0.02f, 0.30f), V(3.86f, 1.4f, -0.8f));      // 两级肩膀当中那块不许比底下的再往右悬出去，悬出去在影子上是一根尖刺
static float base(v3 p) {
	v3 w = warped(p, 2.4f, 0.13f, 1);
	float d = cracked(w, S, mass);
	d = smax(d, out(p, SPUR) - 2.0f * step01(0.85f, 0.45f, p.y) - 2.0f * step01(2.6f, 3.0f, p.y), 0.04f);
	static const fan F1 = {1.9f, 2.9f, 3, 1, 0.16f, 2.4f, 0.05f, 141}, F2 = {2.9f, 4.0f, 3, 0, 0.17f, 2.6f, 0.05f, 147};
	if (d < 0.8f && d > -0.8f) d += fan_d(w.x, -out(w, B_[2]), F1) + fan_d(w.x, -out(w, D_[2]), F2);
	d += 0.10f * chips(p * V(1.0f, 0.55f, 1.0f), 1.50f, 21) + 0.08f * fbm(p * 0.5f, 2, 77);
	return d;
}
static float fresh(v3 p) { return 0.0f; }
static float zone(v3 p) { return 0.08f + 0.92f * step01(0.04f, 0.28f, gn(V(p.x * 0.6f, p.y * 0.08f, p.z * 0.3f + 5.0f), 87)); }

#define LULL(p) V(0.42f, 1, 1)                                // 朝左朝右的立面压平：起伏给足了一道道竖着流下来，像木头、像蜡
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", 3.8f, V(75.6f, 4.4f, 0), V(27.0f, 6.4f, 0), V(47.0f, 5.0f, 0), 5.5f, 5.0f, 2.10f, 0.60f, 0.34f); return c; }
extern "C" void prepare() {
	SHUT = 0.18f; EDGE = 0.8f; SLIM = 0.16f;
	hew(BOX, {0.040f, 0.0165f, 1.8f, 260, 0.0012f, 0.140f, 2.0f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * (1 - 0.92f * step01(0.40f, 0.70f, n.y)) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.30f, 1.0f, 35.0f, 0.9f, 0.2f, 0.8f, 0.3f); return c; }
static const float TONE = 0.80f;
static float lip(v3 p) { return std::fmax(-std::fmin(out(p, B_[2]) + 9.0f * step01(1.2f, 1.0f, p.x), out(p, D_[2]) + 9.0f * step01(2.4f, 2.2f, p.x)), 0.0f); }
static float wetfoot(v3) { return 0.0f; }
#define CALM 0.65f
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
