// 塌石（封住去空寨坡的路，十一米宽、八米高，第一章底图 27 号）：上头崖上掉下来六大块石板，往不同方向歪着压在一起，后头还靠着一片没掉完的崖。
// 左边头一块立着，一张两米高的光脸正挡在人跟前；从它头上起，一条大斜线往右上去。最高的两块当中漏一条天，整堆里只有这一条亮。
// 一眼要看出来两件事：是塌下来的（每块的层理各朝各的），过不去（脸是立着的、光的，没有能踩的台阶）。照主美的小样 P3。
// 原点在人停下来的地方：第一章 x 186.1，路面 -0.87，路中线。左边那张脸从路面到一米八高在 x 0.1 到 0.4 之间（关卡策划要的：人停在 x 0，退远了会撞上一堵看不见的墙）。
#include "core.hpp"
#define FLOOR_Y -0.45f
static const box BOX = {{-1.05f, -0.45f, -6.00f}, {11.40f, 8.60f, 1.95f}};
#include "cliff.hpp"
#include "pile.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.05f, 1.0f, 0.03f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }

// 每块几层（见 pile.hpp）
static const leaf L_[] = {
	{-3.2f, -1.75f, 4, {{-1.75f, -3.0f, 3.7f, 0.74f}, {-0.35f, -3.0f, 4.5f, 0.96f}, {0.78f, -3.0f, 4.8f, 0.82f}, {1.40f, -3.0f, 4.4f, 0.92f}}, 401},
	{-0.80f, -1.2f, 4, {{-0.42f, -2.9f, 1.40f, 0.84f}, {0.12f, -2.9f, 2.66f, 1.05f}, {0.46f, -2.9f, 1.80f, 0.98f}, {0.80f, -2.9f, 0.50f, 0.90f}}, 411},      // 一厚两薄，厚的一层顶到头：三层一样厚、一样长，头挨头像个拳头      // 一层比一层短，断口一级一级退，最厚的一层顶到头：几层一样长，头挨头像个拳头；只剩一层，涂黑像根大拇指
	{-1.02f, -1.5f, 3, {{-0.42f, -1.95f, 2.8f, 1.18f}, {0.45f, -2.50f, 2.95f, 1.45f}, {1.02f, -2.15f, 2.35f, 1.26f}}, 421},
	{-1.9f, -1.7f, 4, {{-0.95f, -2.9f, 3.1f, 1.10f}, {0.25f, -2.75f, 3.0f, 1.36f}, {0.82f, -2.35f, 3.1f, 1.18f}, {1.12f, -1.0f, 2.9f, 1.0f}}, 431},
	{-2.4f, -2.0f, 4, {{-1.15f, -1.9f, 3.3f, 1.30f}, {0.05f, -2.40f, 3.3f, 1.56f}, {1.05f, -2.05f, 3.3f, 1.38f}, {1.78f, -1.15f, 3.3f, 1.12f}}, 441},
	{-0.8f, -0.9f, 2, {{0.12f, -1.45f, 1.62f, 0.62f}, {0.50f, -1.0f, 1.30f, 0.42f}}, 451},
};
// 再从大的断面上掰几刀：一块石板没有四个方角
static const plane Q_[] = {
	// 0 左脸在世界里立着（这几个面是按它自己的坐标写的：它往右上斜 36.9 度）
	thru(V(-0.80f, 0.615f, 0.09f), V(0.80f, 0.55f, 0.2f)), thru(V(-0.30f, 0.62f, 0.73f), V(1.9f, 1.36f, 0.55f)), thru(V(-0.42f, 0.44f, 0.80f), V(0.92f, 0.60f, 0.62f)),
	// 1
	side(0.75f, 0.66f, 0.02f, 2.62f), side(0.05f, 0.62f, 0.78f, 1.20f), side(0.90f, -0.42f, 0.08f, 2.30f),
	// 2
	side(-0.64f, -0.70f, 0.20f, 2.18f), side(-0.55f, 0.12f, 0.80f, 2.35f), side(-0.75f, 0.62f, 0.10f, 2.36f),
	// 3
	side(-0.52f, 0.78f, 0.24f, 2.10f), side(0.16f, 0.62f, 0.74f, 1.62f), side(0.45f, 0.10f, 0.88f, 2.35f),
	// 4
	side(-0.66f, 0.70f, 0.20f, 2.62f), side(-0.50f, -0.10f, 0.84f, 2.20f), side(0.10f, 0.58f, 0.80f, 2.12f),
	// 5
	side(-0.60f, 0.64f, 0.46f, 1.14f), side(0.66f, 0.40f, 0.60f, 1.40f), side(0.10f, 0.70f, 0.70f, 0.74f),
};
static const tumbled B_[] = {
	{V(0.0f, 0.0f, 0.0f), 0.0f, 0.0f, 0.6435f, 0, 3, 9.0f, 0.95f, 41, V(3.0f, 3.2f, 0.0f)},
	{V(3.12f, 2.98f, -3.20f), 0.10f, 0.05f, 0.907f, 3, 3, 3.8f, 0.80f, 43, V(-3.4f, 4.4f, 1.0f)},
	{V(8.05f, 4.40f, -3.00f), 0.06f, -0.08f, 0.42f, 6, 3, 3.9f, 0.95f, 45, V(-1.2f, 5.6f, -1.0f)},
	{V(5.45f, 1.50f, -1.75f), -0.08f, 0.06f, -0.245f, 9, 3, 4.2f, 0.95f, 47, V(5.0f, 2.6f, 0.6f)},
	{V(9.40f, 1.75f, -1.35f), 0.14f, 0.03f, 0.66f, 12, 3, 4.8f, 1.10f, 49, V(-6.0f, 1.2f, 0.0f)},
	{V(6.70f, 0.16f, 0.66f), -0.16f, 0.10f, 0.17f, 15, 3, 2.6f, 0.55f, 51, V(1.0f, 7.0f, 0.0f)},
};
static const int N_B = 6;
static float near_(float d) { return step01(0.55f, 0.05f, std::fabs(d)); }
static const shards S_[N_B] = {                             // 头一块正挡在人跟前，不许有张着的缝：两头尖、当中宽，看着像一只眼睛
	shatter(V(2.0f, -0.6f, -0.4f), V(3.4f, 2.6f, 1.9f), V(0.02f, 1, 0.05f), 4, {V(5.0f, 1.7f, 3.0f), V(0.44f, 0.30f, 0.34f), 0.045f, 3.5f, 0.0f, 0.10f}, 61, [](v3 p) { return 0.6f * near_(p.x - 4.2f); }),
	shatter(V(0, 0, 0), V(3.3f, 1.3f, 1.7f), V(0.02f, 1, 0.05f), 3, {V(4.0f, 1.0f, 2.4f), V(0.42f, 0.28f, 0.36f), 0.050f, 4.0f, 0.28f, 0.10f}, 67, [](v3 p) { return 0.7f * near_(p.x + p.y * 0.8f - 2.6f); }),
	shatter(V(0, 0, 0), V(3.4f, 1.5f, 2.0f), V(0.02f, 1, 0.05f), 6, {V(6.0f, 1.3f, 3.4f), V(0.40f, 0.26f, 0.36f), 0.045f, 4.0f, 0.28f, 0.10f}, 71, [](v3 p) { return 0.8f * near_(p.x + 2.3f); }),
	shatter(V(0, 0, 0), V(3.8f, 2.3f, 2.2f), V(-0.02f, 1, 0.08f), -7, {V(5.0f, 1.5f, 2.8f), V(0.40f, 0.30f, 0.34f), 0.050f, 5.0f, 0.25f, 0.10f}, 79, [](v3 p) { return 0.5f * near_(p.x + 2.5f); }),
	shatter(V(0, 0, 0), V(4.2f, 2.9f, 2.6f), V(0.03f, 1, 0.05f), 5, {V(5.0f, 2.2f, 3.0f), V(0.44f, 0.32f, 0.36f), 0.050f, 5.0f, 0.22f, 0.10f}, 83, [](v3 p) { return 0.5f * near_(p.x + 2.2f); }),
	shatter(V(0, 0, 0), V(2.2f, 1.1f, 1.3f), V(0.02f, 1, 0.05f), 8, {V(2.4f, 0.8f, 1.6f), V(0.34f, 0.24f, 0.30f), 0.050f, 5.0f, 0.25f, 0.10f}, 89, [](v3 p) { return 0.4f * near_(p.x + 1.2f); }),
};
static float one(v3 w, int i) {
	const tumbled& b = B_[i]; const v3 z = lie(w - b.at, b); const float l = i ? len(z) - b.far : std::fmax(z.x - 5.6f, z.z - 1.6f); if (l > 0.5f) return l;
	return cracked(z, S_[i], [&](v3 u) { return smax(leaf_d(u, L_[i]), inside(u, Q_ + b.from, b.n, 0.02f) + (i ? 0.0f : 0.15f * (notches(u.y + 20.0f, 0.46f, 407) - 0.5f)), 0.02f); }) + 0.030f * chips(z * V(1, 0.7f, 1), b.big, b.seed);
}
static inline v3 bow(v3 p) { return warped(p, 1.9f, 0.03f, 1); }
// 后头靠着的那片崖：没掉完的，左沿一折一折往右上退，出了画。点是照主美小样描的
static const v3 UP3 = norm(V(-0.42f, 0.90f, 0.05f));
static const float EDGE3[][2] = {{4.9f, -1.0f}, {5.30f, 1.6f}, {5.62f, 2.6f}, {5.42f, 3.6f}, {5.75f, 4.25f}, {6.55f, 4.75f}, {6.75f, 5.55f}, {7.35f, 6.30f}, {9.1f, 6.95f}, {10.2f, 7.95f}, {11.2f, 8.40f}, {13.0f, 9.2f}, {14.0f, 9.0f}, {14.0f, -1.0f}};
static float stand(v3 w) {
	const float s = dot(UP3, w) + 9.0f, a = 0.22f * (notches(s, 0.62f, 325) - 0.5f) + 0.07f * (notches(s, 0.19f, 326) - 0.5f);
	const float front = w.z + 4.35f - 0.30f * (notches(s, 0.95f, 329) - 0.5f) - 0.18f * (notches(w.x + 9.0f + 0.4f * w.y, 1.6f, 331) - 0.5f) - 0.05f * (w.x - 7.0f);
	return smax(poly_d(w.x + a, w.y - 0.5f * a, EDGE3, 14), front, 0.03f) * 0.88f;
}
// 小些的：卡在缝里的、滚到脚边陷进泥里的
static const lumpq BITS[] = { knock({{4.02f, 0.10f, 0.42f}, {0.62f, 0.44f, 0.46f}, 0.7f, -0.10f, 0.36f, 23}), knock({{4.72f, -0.02f, 0.86f}, {0.30f, 0.20f, 0.24f}, 1.4f, 0.0f, 0.2f, 31}), knock({{0.62f, -0.06f, 1.12f}, {0.30f, 0.17f, 0.22f}, -0.4f, 0.1f, -0.1f, 19}),
	knock({{2.55f, 2.95f, -1.95f}, {0.52f, 0.40f, 0.46f}, 0.4f, 0.2f, 0.7f, 37}), knock({{5.62f, 3.05f, -2.35f}, {0.44f, 0.30f, 0.50f}, 0.8f, 0.3f, 0.3f, 43}), knock({{8.62f, 0.05f, 1.02f}, {0.52f, 0.32f, 0.36f}, 0.4f, 0.0f, -0.2f, 53}), knock({{1.75f, -0.08f, 1.20f}, {0.20f, 0.13f, 0.17f}, -0.7f, 0.1f, 0.1f, 47}), knock({{9.9f, -0.03f, 1.10f}, {0.30f, 0.20f, 0.26f}, 1.1f, 0.1f, 0.2f, 59}) };
static float bits(v3 p) { float d = 9; for (const lumpq& q : BITS) d = std::fmin(d, lump_d(p, q)); return d + 0.018f * chips(p, 0.22f, 49); }
static float mud(v3 p) {                                     // 脚边挤起来的泥，把石头埋住一截；往前、往左低到路面底下去，不留一条切出来的边
	const float r = std::hypot(std::fmax(0.35f - p.x, 0.0f) * 1.6f, std::fmax(p.z - 0.75f, 0.0f)) + 0.16f * gn(p * V(0.9f, 0, 0.9f), 83);
	const float h = 0.12f + 0.12f * gn(p * V(0.7f, 0, 0.9f), 81) + 0.05f * gn(p * V(2.4f, 0, 2.4f), 82) + 0.10f * step01(3.0f, 6.0f, p.x) - 0.95f * step01(0.30f, 1.20f, r);
	return (p.y - h) * 0.93f;
}
static const whom& WHO() {
	static const whom f = owned(BOX, 0.08f, [](v3 p) {
		const v3 w = bow(p); float m = std::fmin(std::fmin(stand(w), mud(p)), bits(p)); int w_ = 0;
		for (int b = 0; b < N_B; b++) { const float d = one(w, b); if (d < m) m = d, w_ = b + 1; }
		return w_;
	});
	return f;
}
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) { const int i = WHO().at(p); if (!i) return p; const tumbled& b = B_[i - 1]; n = lie(n, b); return lie(p - b.at, b) + b.slide; }
static float base(v3 p) {
	const v3 w = bow(p);
	float d = stand(w); for (int i = 0; i < N_B; i++) d = std::fmin(d, one(w, i));
	d = smin(d, bits(p), 0.010f);
	return smin(d, mud(p), 0.03f) + 0.025f * fbm(p * 0.7f, 2, 77);
}
static float fresh(v3 p) { const v3 z = lie(p - B_[1].at, B_[1]); return step01(0.18f, 0.02f, std::fabs(out(z, Q_[13]))) * step01(-0.5f, 0.1f, gn(p * 0.8f, 91)); }      // 长石板的断头
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }

// 泥上不贴崖的起伏；侧面、顶面少贴点，棱才是直着断的
#define LULL(p) (V(0.25f, 0.25f, 1.0f) * step01(0.05f, 0.35f, mud(p)))
// 人停下来正对着的那一处（右边一米、齐眼高），头一块的两层在这儿错开十厘米。错口底下的朝向是歪的，真崖的起伏推不到位，鼓出一片两头尖的，中间夹一道黑，像一只眼睛。这一片一律当成朝前的推
static inline float eye_(v3 p) { return step01(0.85f, 0.55f, std::fabs(p.x * 0.8f + p.y * 0.6f - 1.95f)) * step01(0.40f, 0.22f, std::fabs(p.y * 0.8f - p.x * 0.6f - 0.79f)) * step01(0.0f, 0.3f, p.z); }
#define STEER(p, n) n = norm(mix(n, V(0, 0, 1), eye_(p)))
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 3.6f, V(12.0f, 5.0f, 0), V(5.0f, 7.4f, 0), V(15.5f, 3.4f, 0), 7.5f, 0.0f, 1.20f, 0.60f, 0.17f); return c; }
extern "C" void prepare() {
	SHUT = 0.13f; EDGE = 0.8f; SLIM = 0.13f;
	hew(BOX, {0.034f, 0.0130f, 2.4f, 420, 0.0011f, 0.100f, 1.5f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 75.0f, 0.5f, 0.4f, 0.8f, 0.3f); return c; }
static const float TONE = 0.72f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return step01(0.9f, 0.1f, p.y); }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
