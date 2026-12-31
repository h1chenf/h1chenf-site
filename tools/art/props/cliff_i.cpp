// 石棱之二（栈道后头，往右歪，比头一件细一半）：两片石板并着往右歪十四度。右边那片宽，一直伸出画外，右边沿一层一层错着往外探；
// 左边那片薄，歪得少一点，到五米多高齐着断了，两片中间张开一道口子，越往上越宽，看得见后头的雾。
// 原点在正面、桥板那么高：y 从 -4.2 到 11.8；z = 0 是最靠前的棱，往后三米插进山里。摆的时候放在 z = -2.6，开影子：影子斜着落在左前方的桥板上。
#include "core.hpp"
#define FLOOR_Y -4.20f
static const box BOX = {{-3.60f, -4.20f, -3.00f}, {5.55f, 11.80f, 0.98f}};
#define SIDE_U 0.42f
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.145f, 1.0f, -0.12f));
static float bed(v3 p) { return dot(LAY, p) + 0.07f * gn(p * 0.6f, 71) + 0.015f * gn(p * 2.4f, 72); }
// 右边那片：左脸是一整面光溜的，右脸一层一层出头
static const plane A_[] = { thru(V(-0.962f, 0.262f, 0.06f), V(-0.80f, 0.0f, 0.0f)), thru(V(-0.26f, 0.0f, 0.965f), V(0.55f, 2.0f, 0.0f)), thru(V(0.42f, -0.02f, 0.905f), V(0.55f, 2.0f, 0.0f)) };
static const plane TEETH = thru(V(0.965f, -0.205f, 0.17f), V(1.90f, 0.0f, 0.0f));
// 左边那片：薄，往里退三十公分，顶上斜着断掉
static const plane B_[] = { thru(V(-0.975f, 0.120f, 0.18f), V(-1.95f, 0.0f, -0.3f)), thru(V(0.985f, -0.045f, 0.03f), V(-0.84f, 0.0f, -0.4f)), thru(V(-0.16f, 0.02f, 0.985f), V(-1.3f, 2.0f, -0.36f)), thru(V(-0.26f, 0.96f, 0.10f), V(-0.90f, 4.70f, -0.8f)) };
static const plane B2_[] = { thru(V(-0.975f, 0.090f, 0.18f), V(-2.62f, 0.0f, -0.7f)), thru(V(-0.20f, 0.05f, 0.975f), V(-2.2f, 1.0f, -0.62f)), thru(V(-0.60f, 0.78f, 0.18f), V(-2.30f, 1.95f, -0.9f)) };      // 再往左一小级，只到膝盖上头两米
static const plane FOOT_[] = { thru(V(-0.955f, 0.24f, 0.16f), V(-2.75f, -0.6f, -0.4f)), thru(V(0.93f, 0.30f, 0.20f), V(2.35f, -0.6f, -0.4f)), thru(V(0.03f, 0.16f, 0.985f), V(0.0f, -1.0f, 0.02f)), thru(V(0.10f, 1.0f, 0.12f), V(0.0f, -0.35f, -0.4f)) };      // 脚：桥板底下并成一整块
static float mass(v3 z) {
	float a = smax(inside(z, A_, 3, 0.02f), out(z, TEETH) + 0.60f * (notches(dot(LAY, z) + 9.0f, 1.45f, 223) - 0.45f), 0.03f);
	float b = inside(z, B_, 4, 0.03f), c = smax(inside(z, B2_, 3, 0.03f), z.x + 1.2f, 0.03f), f = inside(z, FOOT_, 4, 0.05f);
	return std::fmin(std::fmin(a, b), std::fmin(c, f));
}
static float broken(v3 p) {                                  // 碎在影子的边上：右边那条、断了的顶、左边两级
	float g = std::fabs(out(p, TEETH));
	g = std::fmin(g, std::fabs(out(p, B_[3])) + 2.0f * sat(p.x - 0.6f)); g = std::fmin(g, std::fabs(out(p, B_[0])) + 0.12f + sat(p.y - 5.6f)); g = std::fmin(g, std::fabs(out(p, B2_[2])) + 2.0f * sat(p.x + 1.7f));
	return sat(step01(0.75f, 0.08f, g) + 0.15f * step01(0.20f, 0.42f, gn(p * 0.45f + V(4, 0, 7), 95)));
}
static const shards S = shatter(V(1.0f, 3.8f, -1.2f), V(5.0f, 8.6f, 2.6f), LAY, -4, {V(4.4f, 3.4f, 1.6f), V(0.42f, 0.34f, 0.34f), 0.060f, 5.0f, 0.18f, 0.16f}, 131, broken);
static float base(v3 p) {
	v3 w = warped(p, 2.4f, 0.13f, 5);
	float d = cracked(w, S, mass);
	static const fan F1 = {-1.9f, -0.9f, 3, 1, 0.13f, 2.4f, 0.12f, 141};
	if (d < 0.8f && d > -0.8f) d += fan_d(w.x, -out(w, B_[3]), F1);
	d += 0.10f * chips(p * V(1.0f, 0.55f, 1.0f), 1.50f, 27) + 0.08f * fbm(p * 0.5f, 2, 79);
	return d;
}
static float fresh(v3 p) { return 0.0f; }
static float zone(v3 p) { return 0.08f + 0.92f * step01(0.04f, 0.28f, gn(V(p.x * 0.6f, p.y * 0.08f, p.z * 0.3f + 9.0f), 87)); }

#define LULL(p) V(0.42f, 1, 1)                                // 朝左朝右的立面压平：起伏给足了一道道竖着流下来，像木头、像蜡
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", 3.8f, V(69.0f, 4.4f, 0), V(67.0f, 5.0f, 0), V(47.0f, 5.0f, 0), 4.6f, 5.0f, 2.00f, 0.60f, 0.32f); return c; }
extern "C" void prepare() {
	SHUT = 0.18f; EDGE = 0.8f; SLIM = 0.16f;
	hew(BOX, {0.040f, 0.0165f, 1.8f, 260, 0.0012f, 0.140f, 2.0f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * (1 - 0.92f * step01(0.40f, 0.70f, n.y)) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.30f, 1.0f, 65.0f, 0.2f, 0.7f, 0.8f, 0.3f); return c; }
static const float TONE = 0.80f;
static float lip(v3 p) { return std::fmax(-out(p, B_[3]) + 9.0f * step01(0.2f, 0.6f, p.x), 0.0f); }
static float wetfoot(v3) { return 0.0f; }
#define CALM 0.65f
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
