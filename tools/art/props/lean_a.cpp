// 斜压石（崖脚，第一章底图 21 号）：上头掉下来的一块大石板，左低右高斜着压在碎石头上，左头悬在外头，底下空出一个黑口子，以后往下走的路从这儿进去。
// 一眼先看见那块斜着的大黑板，再看见它底下的黑洞。洞不是凿出来的：上沿是石板一层一层断开的锯齿，左边是山脚的土石坡，右边是垫着它的另一块石头。照主美的小样 C1。
// 口子净宽两米四（x -3.6 到 -1.2，第一章 125.4 到 127.8）、净高两米，往里三米半收死，正面看不透天。后头那面山脚上裂了一道缝，朝着光来的方向，漏进来一条光落在口子里的湿泥地上：不然是一块死黑（主美要的“留一点水光”）。
// 原点在底边正中、最前头那张脸上：第一章 x 129，路面 -0.87，z -3.8。埋到地底下 45 厘米。
#include "core.hpp"
#define FLOOR_Y -0.45f
static const box BOX = {{-6.10f, -0.45f, -4.70f}, {6.60f, 8.30f, 1.55f}};
#include "cliff.hpp"
#include "pile.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(-0.10f, 1.0f, 0.04f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }

static const leaf L_[] = {
	// 0 斜压着的那一块：底下的层一层比一层缩得靠右，仰着看是一排锯齿，每个齿尖都在两米往上
	{-1.55f, -2.6f, 4, {{-0.42f, 0.35f, 4.8f, 0.30f}, {0.52f, -1.40f, 5.0f, 0.62f}, {1.28f, -2.58f, 5.0f, 0.44f}, {1.92f, -3.62f, 4.6f, 0.66f}}, 501},
	// 1 压在它背上的第二块，斜得平一些，靠后
	{-1.10f, -2.4f, 3, {{0.30f, -3.35f, 4.4f, 0.32f}, {0.98f, -2.72f, 4.5f, 0.56f}, {1.43f, -2.12f, 4.3f, 0.30f}}, 511},
	// 2 垫在底下的，往里沉
	{-1.8f, -2.2f, 3, {{-0.35f, -2.75f, 4.2f, 0.60f}, {0.62f, -3.02f, 4.3f, 0.82f}, {1.25f, -2.45f, 4.0f, 0.55f}}, 521},
	// 3 右头滚下来的一块
	{-1.2f, -1.1f, 2, {{0.25f, -1.35f, 1.55f, 0.75f}, {0.85f, -0.95f, 1.30f, 0.50f}}, 531},
};
static const plane Q_[] = {
	// 0
	side(-0.70f, 0.70f, 0.16f, 3.62f), side(0.04f, 0.66f, 0.75f, 1.66f), side(-0.62f, -0.10f, 0.78f, 2.62f),
	// 1
	side(-0.66f, 0.72f, 0.20f, 2.62f), side(0.02f, 0.60f, 0.80f, 1.22f), side(-0.60f, 0.0f, 0.80f, 2.30f),
	// 2
	side(-0.60f, 0.70f, 0.38f, 2.38f), side(0.10f, 0.66f, 0.74f, 1.34f), side(-0.58f, -0.05f, 0.81f, 2.20f),
	// 3
	side(-0.58f, 0.66f, 0.48f, 1.20f), side(0.62f, 0.52f, 0.58f, 1.35f), side(0.05f, 0.72f, 0.69f, 0.98f),
};
static const tumbled B_[] = {
	{V(0.0f, 3.0f, -0.10f), 0.05f, 0.03f, 0.576f, 0, 3, 5.4f, 1.00f, 141, V(2.0f, 2.0f, 0.0f)},
	{V(2.4f, 5.20f, -0.75f), -0.07f, -0.05f, 0.366f, 3, 3, 4.9f, 0.95f, 143, V(-3.6f, 1.0f, 0.5f)},
	{V(1.88f, 1.15f, -0.25f), 0.06f, 0.05f, -0.14f, 6, 3, 4.8f, 0.95f, 147, V(-1.0f, 5.2f, 0.0f)},
	{V(4.55f, 0.42f, 0.42f), -0.35f, 0.08f, 0.30f, 9, 3, 2.3f, 0.60f, 151, V(4.0f, 4.0f, 0.0f)},
};
static const int N_B = 4;
static float near_(float d) { return step01(0.55f, 0.05f, std::fabs(d)); }
static const shards S_[N_B] = {
	shatter(V(0.6f, 0.2f, -0.8f), V(4.7f, 2.0f, 2.0f), V(0.02f, 1, 0.05f), 4, {V(6.0f, 1.8f, 3.0f), V(0.46f, 0.30f, 0.34f), 0.045f, 3.5f, 0.22f, 0.10f}, 161, [](v3 p) { return 0.7f * near_(p.x + 3.2f); }),
	shatter(V(0.6f, 0.0f, -0.8f), V(4.2f, 1.7f, 2.0f), V(0.02f, 1, 0.05f), 6, {V(5.0f, 1.4f, 3.0f), V(0.42f, 0.28f, 0.36f), 0.045f, 4.0f, 0.26f, 0.10f}, 167, [](v3 p) { return 0.6f * near_(p.x + 2.6f); }),
	shatter(V(0.6f, -0.2f, -0.6f), V(4.0f, 1.9f, 2.0f), V(-0.02f, 1, 0.08f), -7, {V(5.0f, 1.5f, 2.8f), V(0.40f, 0.30f, 0.34f), 0.050f, 5.0f, 0.25f, 0.10f}, 173, [](v3 p) { return 0.6f * near_(p.x + 2.8f); }),
	shatter(V(0, 0, 0), V(2.0f, 1.4f, 1.5f), V(0.02f, 1, 0.05f), 8, {V(2.6f, 1.0f, 1.8f), V(0.34f, 0.24f, 0.30f), 0.050f, 5.0f, 0.25f, 0.10f}, 179, [](v3 p) { return 0.4f * near_(p.x + 1.1f); }),
};
static float one(v3 w, int i) {
	const tumbled& b = B_[i]; const v3 z = lie(w - b.at, b); const float l = len(z) - b.far; if (l > 0.5f) return l;
	return cracked(z, S_[i], [&](v3 u) { return smax(leaf_d(u, L_[i]), inside(u, Q_ + b.from, b.n, 0.02f), 0.02f); }) + 0.030f * chips(z * V(1, 0.7f, 1), b.big, b.seed);
}
static inline v3 bow(v3 p) { return warped(p, 1.9f, 0.03f, 1); }
// 后头的山脚：左边一条往右上去的土石坡，右边高出画。洞就掏在它里头
static const v3 UP3 = norm(V(0.30f, 0.95f, 0.05f));
static const float EDGE3[][2] = {{-5.75f, -1.0f}, {-5.45f, 0.15f}, {-5.05f, 0.62f}, {-4.72f, 1.38f}, {-4.30f, 1.85f}, {-4.02f, 2.55f}, {-3.1f, 3.0f}, {-1.4f, 3.7f}, {0.1f, 4.9f}, {2.8f, 6.1f}, {5.2f, 6.9f}, {6.1f, 7.1f}, {6.3f, -1.0f}};
static float stand(v3 w) {
	const float s = dot(UP3, w) + 9.0f, a = 0.42f * (notches(s, 0.46f, 625) - 0.5f) + 0.10f * (notches(s, 0.15f, 626) - 0.5f) + 0.14f * (notches(w.z + 9.0f, 0.8f, 627) - 0.5f);
	const float front = w.z + 0.92f - 0.30f * (notches(s, 0.46f, 629) - 0.5f) - 0.20f * (notches(w.x + 9.0f + 0.4f * w.y, 1.4f, 631) - 0.5f) + 0.10f * std::fmax(w.y - 1.0f, 0.0f);
	return smax(smax(poly_d(w.x + a, w.y - 0.5f * a, EDGE3, 13), front, 0.03f), -4.55f - w.z, 0.03f) * 0.86f;
}
// 口子：山脚上掏进去的一间空，比看得见的口子大，所以上沿是石板的锯齿、右沿是垫着的那块石头，只有左沿是山脚自己的斜边。底往里低，越往里越窄
static const float HOLE[][2] = {{-3.98f, -1.2f}, {-3.84f, 0.10f}, {-3.64f, 0.62f}, {-3.72f, 0.98f}, {-3.52f, 1.55f}, {-3.22f, 1.98f}, {-2.60f, 2.55f}, {-1.60f, 3.05f}, {-0.55f, 2.95f}, {-0.45f, -1.2f}};
static float mouth(v3 p) {
	const float in_ = -p.z, t = sat((in_ - 0.8f) / 2.7f), s = p.y + 20.0f + 0.22f * in_ + 0.16f * p.x, low = -0.06f - 0.60f * t;
	// 左墙斜着看进去，平了就是一片拉长的花纹：一层厚的缩进去、一层薄的探出来，每层又断成几截，一截比一截深
	const float b = notches(s, 0.52f, 645), a = 0.52f * (b - 0.35f) + 0.12f * (notches(s, 0.15f, 646) - 0.5f) + 0.34f * (notches(in_ + 9.0f + 2.6f * b, 0.85f, 647) - 0.45f) * step01(0.2f, 0.9f, in_);
	const float x = (p.x + 2.4f) / (1.0f - 0.38f * t * t) - 2.4f + a * step01(-1.9f, -2.7f, p.x), y = (p.y + 0.16f * (b - 0.5f)) / (1.0f - 0.16f * t * t);
	return smax(poly_d(x, y, HOLE, 10) * 0.60f, std::fmax(low - p.y, in_ - 3.55f + 0.45f * (notches(s + 3.0f, 0.60f, 649) - 0.5f)), 0.05f);
}
// 人要走过去的那一条，石板、垫石、碎石头都不许伸进来
static float pass_(v3 p) {                                   // 右边那块垫石也是一层一层断的，只许往外缩，不许往里探
	const float s = p.y + 20.0f - 0.10f * p.x, k = 0.30f * notches(s, 0.44f, 655) + 0.10f * notches(s, 0.14f, 656) + 0.22f * notches(9.0f - p.z + 1.7f * notches(s, 0.44f, 655), 0.8f, 657), dx = p.x + 2.4f;
	return smax(smax(std::fmax(-dx - 1.20f, dx - 1.17f - k * step01(0.1f, 0.5f, 2.3f - p.y)), p.y - 2.02f, 0.02f), 0.72f * (std::fabs(dx) + p.y) - 0.72f * 2.85f, 0.04f);
}
// 斜压石跟垫石当中那道缝：塞着一层碎石头，几乎跟脸齐平：缩深了，缝里一级一级的小台子全在漏光
static float wedge(v3 p) {
	const float s = p.x + 0.5f * p.y + 30.0f, d = smax(smax(std::fabs(p.x - 1.9f) - 2.9f, std::fabs(p.y - 2.45f - 0.30f * p.x) - 0.95f, 0.05f), smax(p.z + 0.12f + 0.14f * notches(s, 0.62f, 661) + 0.40f * step01(0.9f, 2.2f, p.x), -2.6f - p.z, 0.05f), 0.05f);
	return smax(d, 0.12f - pass_(p), 0.04f) * 0.85f;
}
// 漏光的那道缝：顺着光来的方向（右后上方）从口子里的地上穿到山脚背后，两拃宽、一臂高，边是毛的。进口高过口子的上沿，镜头里看不见，只看见落在地上那条光
static float gleam(v3 p) {
	static const v3 L = norm(V(0.45f, 0.55f, -0.70f)), A = norm(V(0.84f, 0.0f, 0.54f)), B = cross(L, A);
	const v3 q = p - V(-3.20f, -0.02f, -0.40f); const float t = dot(q, L), a = dot(q, A), b = dot(q, B);
	return std::fmax(std::fmax(std::fabs(a + 0.10f * (notches(b + 5.0f, 0.22f, 641) - 0.5f)) - 0.20f, std::fabs(b) - 0.24f + 0.5f * std::fabs(a)), 4.05f - t);
}
static const lumpq BITS[] = { knock({{-0.72f, 0.02f, 0.92f}, {0.34f, 0.22f, 0.26f}, 0.5f, 0.1f, 0.2f, 23}), knock({{-4.62f, 0.02f, -0.30f}, {0.36f, 0.24f, 0.28f}, 1.2f, 0.0f, 0.3f, 31}), knock({{-4.30f, -0.05f, 0.10f}, {0.19f, 0.13f, 0.16f}, -0.4f, 0.1f, -0.1f, 19}),
	knock({{1.55f, 0.02f, 1.02f}, {0.42f, 0.27f, 0.30f}, 0.7f, 0.1f, -0.2f, 37}), knock({{2.45f, -0.06f, 1.10f}, {0.21f, 0.14f, 0.18f}, 1.4f, 0.1f, 0.1f, 43}), knock({{5.95f, 0.05f, 0.75f}, {0.40f, 0.30f, 0.32f}, 0.3f, 0.1f, 0.3f, 53}), knock({{-5.35f, -0.05f, -0.75f}, {0.24f, 0.16f, 0.20f}, 0.9f, 0.0f, 0.1f, 59}) };
static float bits(v3 p) { float d = 9; for (const lumpq& q : BITS) d = std::fmin(d, lump_d(p, q)); return d + 0.016f * chips(p, 0.22f, 149); }
static float mud(v3 p) {                                     // 脚边的泥：口子跟前是踩得进去的平地，两边稍微堆一点，边上低到地底下
	const float r = std::hypot(std::fmax(std::fabs(p.x - 0.2f) - 5.0f, 0.0f), std::fmax(p.z - 0.70f, 0.0f)) + 0.14f * gn(p * V(0.9f, 0, 0.9f), 183), way = step01(1.7f, 1.1f, std::fabs(p.x + 2.4f));
	const float h = mix(0.10f + 0.12f * gn(p * V(0.7f, 0, 0.9f), 181), -0.05f - 0.16f * std::fmax(-p.z - 0.6f, 0.0f), way) + 0.035f * gn(p * V(2.4f, 0, 2.4f), 182) - 0.90f * step01(0.20f, 0.90f, r);
	return (p.y - h) * 0.93f;
}
static const whom& WHO() {
	static const whom f = owned(BOX, 0.08f, [](v3 p) {
		const v3 w = bow(p); float m = std::fmin(std::fmin(std::fmin(std::fmax(stand(w), -mouth(p)), wedge(w)), mud(p)), bits(p)); int w_ = 0;
		for (int b = 0; b < N_B; b++) { const float d = one(w, b); if (d < m) m = d, w_ = b + 1; }
		return w_;
	});
	return f;
}
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) { const int i = WHO().at(p); if (!i) return p; const tumbled& b = B_[i - 1]; n = lie(n, b); return lie(p - b.at, b) + b.slide; }
static float base(v3 p) {
	const v3 w = bow(p);
	float d = 9; for (int i = 0; i < N_B; i++) d = std::fmin(d, one(w, i));
	d = std::fmin(smax(std::fmin(d, wedge(w)), -pass_(p), 0.02f), smax(smax(stand(w), -mouth(p), 0.03f), -gleam(p), 0.02f));
	d = smin(d, bits(p), 0.010f);
	return smin(d, mud(p), 0.03f) + 0.020f * fbm(p * 0.7f, 2, 77);
}
static float fresh(v3 p) { const v3 z = lie(p - B_[0].at, B_[0]); return step01(-3.0f, -3.4f, z.x) * step01(-0.5f, 0.1f, gn(p * 0.8f, 91)); }      // 悬着的那一头是断口
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }

#define LULL(p) (V(0.25f, 0.25f, 1.0f) * (step01(0.05f, 0.35f, mud(p)) * step01(0.0f, 0.25f, pass_(p)) * step01(0.0f, 0.2f, gleam(p))))                  // 泥上、洞里不贴崖的起伏，净宽净高留得住
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 3.4f, V(86.5f, 5.2f, 0), V(83.0f, 7.0f, 0), V(89.0f, 3.4f, 0), 6.5f, 0.0f, 1.30f, 0.60f, 0.17f); return c; }
extern "C" void prepare() {
	SHUT = 0.12f; EDGE = 0.8f; SLIM = 0.13f;
	hew(BOX, {0.034f, 0.0130f, 2.4f, 420, 0.0011f, 0.100f, 1.5f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 75.0f, 0.5f, 0.4f, 0.8f, 0.3f); return c; }
static const float TONE = 0.72f;
static float lip(v3 p) { return 99.0f; }
static float inside_(v3 p) { return step01(0.55f, 1.7f, -p.z) * step01(0.16f, 0.05f, mouth(p)) * step01(0.05f, 0.25f, mud(p)); }
static float wetfoot(v3 p) { return step01(0.9f, 0.1f, p.y) * (1.0f - 0.7f * inside_(p)); }
// 口子里：越往里、越靠顶越黑，底下半截淡一点（以后有水汽和漏进来的光），不然是平平一面墙，看不出是个洞
// 漏光那道缝自己的墙：光是贴着墙擦过去的，扫描的高低把它擦成一片碎亮点。墙涂黑，只留落在地上那条光
static float slot_(v3 p) { static const v3 L = norm(V(0.45f, 0.55f, -0.70f)); const v3 q = p - V(-3.20f, -0.02f, -0.40f); const float t = dot(q, L); return step01(0.62f, 0.45f, len(q - L * t)) * step01(3.6f, 4.0f, t); }
#define SHADE(p) mix(mix(1.0f, mix(0.13f, 1.7f, step01(1.45f, 0.0f, p.y)), inside_(p)), 0.06f, slot_(p))
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
