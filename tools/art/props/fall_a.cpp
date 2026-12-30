// 塌石（封住去空寨坡的路，十一米宽、八米高，第一章底图 27 号）：上头崖上掉下来六大块石板，往不同方向歪着压在一起，后头还靠着一片没掉完的崖。
// 左边头一块立着，一张两米高的光脸正挡在人跟前；从它头上起，一条大斜线往右上去。最高的两块当中漏一条天，整堆里只有这一条亮。
// 一眼要看出来两件事：是塌下来的（每块的层理各朝各的），过不去（脸是立着的、光的，没有能踩的台阶）。照主美的小样 P3。
// 原点在人停下来的地方：第一章 x 186.1，路面 -0.87，路中线。左边那张脸从路面到一米八高在 x 0.1 到 0.4 之间（关卡策划要的：人停在 x 0，退远了会撞上一堵看不见的墙）。
#include "core.hpp"
#define FLOOR_Y -0.45f
static const box BOX = {{-1.05f, -0.45f, -6.00f}, {11.40f, 8.60f, 1.95f}};
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.05f, 1.0f, 0.03f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }

struct tumbled { v3 at; float yaw, pitch, roll; int from, n; float far, big; int seed; v3 slide; };      // 躺成什么样；用哪几个面围；多大；崩口多大；真崖上取哪一段
static inline v3 lie(v3 p, const tumbled& b) { return into(p, b.yaw, b.pitch, b.roll); }
// 每块自己的坐标：x 顺着石板，y 是层理朝上，z 朝镜头
static const plane Q_[] = {
	// 0 挡在跟前的那一块：左脸立着，顶顺着层理往右上斜（在世界里摆，不歪）
	thru(V(-1.0f, 0.035f, 0.10f), V(0.33f, 0.9f, 0.3f)), thru(V(-0.60f, 0.80f, 0.05f), V(0.38f, 2.00f, 0.2f)), thru(V(0.10f, 0.10f, 0.99f), V(1.6f, 1.0f, 0.86f)), thru(V(0.96f, 0.20f, 0.20f), V(3.55f, 1.4f, 0.0f)), thru(V(0.0f, 0.06f, -1.0f), V(1.5f, 1.0f, -1.75f)), thru(V(-0.62f, 0.18f, 0.76f), V(0.42f, 0.9f, 0.62f)), thru(V(0.30f, 0.52f, 0.80f), V(2.75f, 2.95f, 0.45f)),
	// 1 当中立着往右歪的长石板，头是斜着断的
	side(1.0f, -0.16f, 0.10f, 2.86f), side(-1.0f, 0.0f, 0.0f, 2.9f), side(0.0f, 1.0f, 0.04f, 0.68f), side(0.03f, -1.0f, 0.03f, 0.66f), side(0.03f, 0.04f, 1.0f, 1.05f), side(0.0f, 0.0f, -1.0f, 1.2f), side(0.62f, 0.76f, 0.16f, 2.10f), side(0.02f, 0.60f, 0.80f, 1.13f),
	// 2 右上头那块厚的，往右抬
	side(1.0f, 0.0f, 0.1f, 2.75f), side(-1.0f, 0.22f, 0.10f, 2.42f), side(0.02f, 1.0f, 0.05f, 1.02f), side(-0.03f, -1.0f, 0.05f, 1.00f), side(0.05f, 0.08f, 1.0f, 1.45f), side(0.0f, 0.0f, -1.0f, 1.5f), side(-0.64f, -0.70f, 0.20f, 2.12f), side(-0.55f, 0.12f, 0.80f, 2.35f),
	// 3 横在底下的大块，往右沉
	side(1.0f, 0.0f, 0.1f, 3.1f), side(-1.0f, 0.12f, 0.12f, 2.75f), side(0.03f, 1.0f, 0.05f, 1.12f), side(0.0f, -1.0f, 0.0f, 1.9f), side(-0.06f, 0.10f, 1.0f, 1.35f), side(0.0f, 0.0f, -1.0f, 1.7f), side(-0.52f, 0.78f, 0.24f, 2.02f), side(0.16f, 0.62f, 0.74f, 1.52f),
	// 4 右边底下最大的一块
	side(1.0f, 0.0f, 0.0f, 3.2f), side(-1.0f, 0.16f, 0.12f, 2.35f), side(0.0f, 1.0f, 0.08f, 1.78f), side(0.0f, -1.0f, 0.0f, 2.4f), side(0.04f, 0.06f, 1.0f, 1.55f), side(0.0f, 0.0f, -1.0f, 2.0f), side(-0.66f, 0.70f, 0.20f, 2.52f), side(-0.50f, -0.10f, 0.84f, 2.10f),
	// 5 前头矮的一块，平躺着，陷在泥里
	side(1.0f, 0.1f, 0.1f, 1.62f), side(-1.0f, 0.2f, 0.16f, 1.38f), side(0.02f, 1.0f, 0.10f, 0.50f), side(0.0f, -1.0f, 0.0f, 0.8f), side(0.08f, 0.16f, 1.0f, 0.62f), side(0.0f, 0.0f, -1.0f, 0.9f), side(-0.60f, 0.64f, 0.46f, 1.10f), side(0.66f, 0.40f, 0.60f, 1.36f),
};
static const tumbled B_[] = {
	{V(0.0f, 0.0f, 0.0f), 0.0f, 0.0f, 0.0f, 0, 7, 9.0f, 0.95f, 41, V(3.0f, 3.2f, 0.0f)},
	{V(3.28f, 2.95f, -3.20f), 0.10f, 0.05f, 0.907f, 7, 8, 3.5f, 0.80f, 43, V(-3.4f, 4.4f, 1.0f)},
	{V(7.85f, 4.35f, -3.00f), 0.06f, -0.08f, 0.42f, 15, 8, 3.6f, 0.95f, 45, V(-1.2f, 5.6f, -1.0f)},
	{V(5.45f, 1.50f, -1.75f), -0.08f, 0.06f, -0.245f, 23, 8, 4.0f, 0.95f, 47, V(5.0f, 2.6f, 0.6f)},
	{V(9.40f, 1.75f, -1.35f), 0.14f, 0.03f, 0.66f, 31, 8, 4.6f, 1.10f, 49, V(-6.0f, 1.2f, 0.0f)},
	{V(6.70f, 0.16f, 0.66f), -0.16f, 0.10f, 0.17f, 39, 8, 2.4f, 0.55f, 51, V(1.0f, 7.0f, 0.0f)},
};
static const int N_B = 6;
static float near_(float d) { return step01(0.55f, 0.05f, std::fabs(d)); }
static const shards S_[N_B] = {
	shatter(V(1.8f, 1.6f, -0.4f), V(2.4f, 2.4f, 1.9f), V(-0.54f, 0.84f, 0.05f), 4, {V(5.0f, 1.7f, 3.0f), V(0.44f, 0.30f, 0.34f), 0.045f, 3.5f, 0.22f, 0.10f}, 61, [](v3 p) { return 0.6f * near_(p.x - 3.3f); }),
	shatter(V(0, 0, 0), V(3.3f, 1.3f, 1.7f), V(0.02f, 1, 0.05f), 3, {V(4.0f, 1.0f, 2.4f), V(0.42f, 0.28f, 0.36f), 0.050f, 4.0f, 0.28f, 0.10f}, 67, [](v3 p) { return 0.7f * near_(p.x + p.y * 0.8f - 2.6f); }),
	shatter(V(0, 0, 0), V(3.4f, 1.5f, 2.0f), V(0.02f, 1, 0.05f), 6, {V(6.0f, 1.3f, 3.4f), V(0.40f, 0.26f, 0.36f), 0.045f, 4.0f, 0.28f, 0.10f}, 71, [](v3 p) { return 0.8f * near_(p.x + 2.3f); }),
	shatter(V(0, 0, 0), V(3.8f, 2.3f, 2.2f), V(-0.02f, 1, 0.08f), -7, {V(5.0f, 1.5f, 2.8f), V(0.40f, 0.30f, 0.34f), 0.050f, 5.0f, 0.25f, 0.10f}, 79, [](v3 p) { return 0.5f * near_(p.x + 2.5f); }),
	shatter(V(0, 0, 0), V(4.2f, 2.9f, 2.6f), V(0.03f, 1, 0.05f), 5, {V(5.0f, 2.2f, 3.0f), V(0.44f, 0.32f, 0.36f), 0.050f, 5.0f, 0.22f, 0.10f}, 83, [](v3 p) { return 0.5f * near_(p.x + 2.2f); }),
	shatter(V(0, 0, 0), V(2.2f, 1.1f, 1.3f), V(0.02f, 1, 0.05f), 8, {V(2.4f, 0.8f, 1.6f), V(0.34f, 0.24f, 0.30f), 0.050f, 5.0f, 0.25f, 0.10f}, 89, [](v3 p) { return 0.4f * near_(p.x + 1.2f); }),
};
static float one(v3 w, int i) {
	const tumbled& b = B_[i]; const v3 z = lie(w - b.at, b); const float l = i ? len(z) - b.far : std::fmax(z.x - 4.2f, z.z - 1.6f); if (l > 0.5f) return l;
	return cracked(z, S_[i], [&](v3 u) { return inside(u, Q_ + b.from, b.n, 0.03f); }) + 0.045f * chips(z * V(1, 0.7f, 1), b.big, b.seed);
}
static inline v3 bow(v3 p) { return warped(p, 1.9f, 0.03f, 1); }
// 后头靠着的那片崖：没掉完的，左沿一级一级往右上退，出了画
static const v3 UP3 = norm(V(-0.42f, 0.90f, 0.05f));
static float stand(v3 w) {
	const float s = dot(UP3, w), left = 6.05f + 0.75f * step01(4.3f, 4.7f, w.y) + 1.15f * step01(5.3f, 5.7f, w.y) + 0.5f * (notches(s + 9.0f, 0.75f, 325) - 0.45f);
	const float top = w.y - 5.95f - 0.46f * (w.x - 7.4f) - 0.4f * (notches(w.x + 3.0f, 1.3f, 327) - 0.4f), front = w.z + 4.35f - 0.22f * (notches(s + 5.0f, 1.2f, 329) - 0.4f) - 0.05f * (w.x - 7.0f);
	return smax(smax(left - w.x, top * 0.9f, 0.04f), front, 0.04f) * 0.93f;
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
// 这一点归哪块管：真崖的起伏跟着那块一起歪。0 = 站着的崖、泥、小石头
struct whom { v3 o; float h = 0.08f; int nx = 0, ny = 0, nz = 0; std::vector<uint8_t> a;
	int at(v3 p) const { const v3 q = (p - o) * (1.0f / h); return a[((size_t)clampi((int)(q.z + 0.5f), 0, nz - 1) * ny + clampi((int)(q.y + 0.5f), 0, ny - 1)) * nx + clampi((int)(q.x + 0.5f), 0, nx - 1)]; } };
static const whom& WHO() {
	static const whom f = [] {
		whom g; g.o = BOX.lo - V(0.4f, 0.4f, 0.4f); const v3 s = BOX.hi + V(0.4f, 0.4f, 0.4f) - g.o; g.nx = (int)(s.x / g.h) + 2; g.ny = (int)(s.y / g.h) + 2; g.nz = (int)(s.z / g.h) + 2; g.a.assign((size_t)g.nx * g.ny * g.nz, 0);
		#pragma omp parallel for schedule(dynamic, 1)
		for (int k = 0; k < g.nz; k++) for (int j = 0; j < g.ny; j++) for (int i = 0; i < g.nx; i++) {
			const v3 p = g.o + V((float)i, (float)j, (float)k) * g.h, w = bow(p); float m = std::fmin(std::fmin(stand(w), mud(p)), bits(p)); int w_ = 0;
			for (int b = 0; b < N_B; b++) { const float d = one(w, b); if (d < m) m = d, w_ = b + 1; }
			g.a[((size_t)k * g.ny + j) * g.nx + i] = (uint8_t)w_;
		}
		return g;
	}();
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

#define LULL(p) (V(0.25f, 0.25f, 1.0f) * step01(0.05f, 0.35f, mud(p)))                                               // 泥上不贴崖的起伏；侧面、顶面少贴点，棱才是直着断的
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
