// 石棱之三（栈道后头，下宽上窄，比头一件粗）：脚下八米宽，越往上越收，左边从半腰往上断掉一条，断面斜着收上去，一直伸出画外；
// 断下来的那块掉在脚边，斜靠在崖脚上，中间一道三角的缝。右边是一级一级放下来的长坡。
// 原点在正面、桥板那么高：y 从 -4.2 到 11.8；z = 0 是最靠前的棱，往后三米插进山里。摆的时候放在 z = -2.6，开影子。
#include "core.hpp"
#define FLOOR_Y -4.20f
static const box BOX = {{-6.95f, -4.20f, -3.00f}, {6.90f, 11.80f, 1.10f}};
#define SIDE_U 0.42f
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.145f, 1.0f, -0.12f));
static float bed(v3 p) { return dot(LAY, p) + 0.07f * gn(p * 0.6f, 71) + 0.015f * gn(p * 2.4f, 72); }
static const plane LEFT = thru(V(-0.990f, 0.060f, 0.16f), V(-2.95f, 0.0f, 0.0f)), RIGHT = thru(V(0.955f, 0.235f, 0.20f), V(2.95f, 5.0f, -0.3f));
static const plane FRONT_[] = { thru(V(-0.30f, 0.040f, 0.95f), V(-0.05f, 3.0f, 0.0f)), thru(V(0.36f, 0.050f, 0.93f), V(-0.05f, 3.0f, 0.0f)) };
// 左上头断掉一条：断面斜着往右收，一直到顶；底下只留半米多宽一个往外斜的平台。平台宽了，影子就成了一个人的肩膀和脖子，或者一座带烟囱的房子
static const plane GAP_[] = { thru(V(0.977f, -0.189f, -0.10f), V(-2.05f, 3.2f, 0.0f)), thru(V(0.24f, -0.96f, 0.10f), V(-2.3f, 2.75f, 0.0f)) };
// 右边三级坎
static const plane S1_[] = { thru(V(0.92f, 0.16f, 0.30f), V(4.05f, 2.6f, -0.5f)), thru(V(0.26f, 1.0f, 0.14f), V(3.3f, 4.05f, -0.8f)), thru(V(0.12f, 0.05f, 0.985f), V(2.4f, 2.6f, -0.40f)) };
static const plane S2_[] = { thru(V(0.93f, 0.20f, 0.28f), V(5.05f, 1.0f, -0.6f)), thru(V(0.30f, 1.0f, 0.18f), V(4.4f, 2.35f, -0.9f)), thru(V(0.20f, 0.06f, 0.975f), V(3.6f, 1.0f, -0.18f)) };
static const plane S3_[] = { thru(V(0.92f, 0.26f, 0.26f), V(6.05f, -0.4f, -0.7f)), thru(V(0.24f, 1.0f, 0.22f), V(5.5f, 0.78f, -0.9f)), thru(V(0.26f, 0.08f, 0.96f), V(4.6f, 0.0f, -0.05f)) };
static float mass(v3 z) {
	float a = smax(smax(out(z, FRONT_[0]), out(z, FRONT_[1]), 0.05f), smax(out(z, LEFT) + 0.34f * (notches(dot(LAY, z) + 9.0f, 1.9f, 241) - 0.45f), out(z, RIGHT) + 0.40f * (notches(dot(LAY, z) + 9.0f, 1.6f, 251) - 0.45f), 0.03f), 0.03f);
	a = carve(a, smax(out(z, GAP_[0]) + 0.62f * (notches(dot(LAY, z) + 9.0f, 1.3f, 261) - 0.45f), out(z, GAP_[1]), 0.02f), 0.02f);
	const float l = 0.02f; float b = smax(inside(z, S1_, 3, 0.03f), 1.0f - z.x, l), c = smax(inside(z, S2_, 3, 0.03f), 2.0f - z.x, l), e = smax(inside(z, S3_, 3, 0.03f), 3.1f - z.x, l);
	return std::fmin(std::fmin(a, b), std::fmin(c, e));
}
static float broken(v3 p) {
	float g = std::fabs(inside(p, GAP_, 2)) + sat(p.x - 0.4f);
	g = std::fmin(g, std::fabs(out(p, LEFT)) + 0.10f); g = std::fmin(g, std::fabs(out(p, RIGHT)) + 0.10f + sat(4.4f - p.y));
	g = std::fmin(g, std::fmin(std::fabs(out(p, S1_[1])) + sat(2.0f - p.x), std::fmin(std::fabs(out(p, S2_[1])) + sat(3.2f - p.x), std::fabs(out(p, S3_[1])) + sat(4.4f - p.x))));
	return sat(step01(0.75f, 0.08f, g) + 0.15f * step01(0.20f, 0.42f, gn(p * 0.45f + V(9, 0, 7), 95)));
}
static const shards S = shatter(V(0.4f, 3.8f, -1.2f), V(6.4f, 8.6f, 2.6f), LAY, 6, {V(4.4f, 3.6f, 1.6f), V(0.44f, 0.36f, 0.34f), 0.060f, 5.0f, 0.18f, 0.16f}, 151, broken);
// 断下来的那块：两米七长，脚在外头，头往右靠在崖脚上，歪三十来度
static const v3 LAIN = V(-4.18f, 0.62f, -0.30f);
static inline v3 lie(v3 p) { return into(p, 0.24f, 0.08f, -0.53f); }
static const plane BIT[] = { side(1.0f, 0.06f, 0.10f, 0.78f), side(-1.0f, 0.10f, 0.05f, 0.80f), side(0.10f, 0.05f, 1.0f, 0.80f), side(0.0f, 0.0f, -1.0f, 0.90f), side(0.34f, 1.0f, 0.10f, 1.22f), side(-0.12f, -1.0f, 0.0f, 3.1f), side(-0.80f, 0.60f, 0.2f, 1.12f), side(0.70f, -0.20f, 0.70f, 0.86f) };
static const shards S2 = shatter(V(0, 0, 0), V(1.1f, 3.3f, 1.3f), V(0.10f, 1, 0.03f), 5, {V(2.4f, 1.9f, 2.0f), V(0.34f, 0.28f, 0.30f), 0.050f, 4.0f, 0.35f, 0.08f}, 63, [](v3 p) { return 0.6f * step01(0.40f, 0.05f, std::fabs(p.y - 1.4f)); });
static float bit(v3 w) { v3 q = lie(w - LAIN); const float l = len(q) - 3.4f; return l > 0.4f ? l : cracked(q, S2, [](v3 z) { return inside(z, BIT, 8, 0.03f); }) + 0.05f * chips(q * V(1, 0.7f, 1), 0.70f, 41); }
static const field& APART();                                 // 负的地方是断下来的那块
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) { if (APART().at(p) >= 0) return p; n = lie(n); return lie(p - LAIN) + V(2.6f, 8.0f, 0.9f); }

static float whole(v3 w) { return cracked(w, S, mass); }
static float base(v3 p) {
	v3 w = warped(p, 2.4f, 0.13f, 9);
	float d = whole(w);
	static const fan F1 = {3.0f, 4.1f, 3, 1, 0.16f, 2.4f, 0.10f, 141}, F2 = {4.3f, 5.3f, 3, 0, 0.16f, 2.2f, 0.10f, 147};
	if (d < 0.8f && d > -0.8f) d += fan_d(w.x, -out(w, S1_[1]), F1) + fan_d(w.x, -out(w, S2_[1]), F2);
	d += 0.10f * chips(p * V(1.0f, 0.55f, 1.0f), 1.50f, 33) + 0.08f * fbm(p * 0.5f, 2, 81);
	return smin(d, bit(w), 0.015f);
}
static float fresh(v3 p) { return step01(0.14f, 0.02f, std::fabs(inside(p, GAP_, 2))) * step01(-0.5f, 0.1f, gn(p * 0.8f, 91)); }
static float zone(v3 p) { return 0.08f + 0.92f * step01(0.04f, 0.28f, gn(V(p.x * 0.6f, p.y * 0.08f, p.z * 0.3f + 13.0f), 87)); }

#define LULL(p) V(0.42f, 1, 1)                                // 朝左朝右的立面压平：起伏给足了一道道竖着流下来，像木头、像蜡
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", 3.8f, V(48.4f, 4.4f, 0), V(51.0f, 5.0f, 0), V(47.0f, 5.0f, 0), 5.2f, 5.0f, 2.30f, 0.55f, 0.34f); return c; }
static const field& APART() { static const field f = whose([](v3 p) { const v3 w = warped(p, 2.4f, 0.13f, 9); return bit(w) - whole(w); }); return f; }
extern "C" void prepare() {
	SHUT = 0.18f; EDGE = 0.8f; SLIM = 0.16f;
	hew(BOX, {0.040f, 0.0165f, 1.8f, 260, 0.0012f, 0.140f, 2.0f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * (1 - 0.92f * step01(0.40f, 0.70f, n.y)) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.30f, 1.0f, 95.0f, 0.6f, 0.3f, 0.8f, 0.3f); return c; }
static const float TONE = 0.80f;
static float lip(v3 p) { return std::fmax(-std::fmin(out(p, S1_[1]) + 9.0f * step01(1.8f, 1.4f, p.x), std::fmin(out(p, S2_[1]) + 9.0f * step01(3.0f, 2.6f, p.x), out(p, S3_[1]) + 9.0f * step01(4.2f, 3.8f, p.x))), 0.0f); }
static float wetfoot(v3) { return 0.0f; }
#define CALM 0.65f
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
