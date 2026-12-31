// 旧地面只剩这一墩：从前的地面比现在高出两米半，一口井就挖在那上头。年年发大水，地一层一层叫水掏走，井筒子没了土护着，光着身子戳在外头，前脚底下也掏空了，往左、往前歪；井圈朝着人，圈里那个黑窟窿看得见，才认得出是井；
// 右边还剩一墩老土没冲走，顶上留着当年井台铺的几块石板和草皮，草皮底下吊着须根；右头又滑下来一大块，草皮斜着朝天，搭在半腰。
// 影子靠三样：井筒子和土墩子当中一道越往上越宽的亮缝；井圈往左滑出去半掌，悬着；井筒左脚底下透亮。
// 井筒子只空上头一米，再往下填黑，看不穿；真的井口用 zc_ruin_well。
#include "core.hpp"
static const box BOX = {{-2.60f, -0.14f, -1.10f}, {2.90f, 3.02f, 1.66f}};
#ifndef CELL
#define CELL 0.0085f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define EXTRA
#define ROUND
#define NICKS 60
#include "rubble.hpp"

enum { RING = 9751, ARC = 9752 };
static const v3 MID = {-0.86f, 0.0f, 0.02f};
static const float IN = 0.40f, OUT = 0.62f, TOP = 2.44f;                                              // 井筒子里半径、外半径、垒到多高
static const float LEAN = 8.0f, TIP = 15.0f;                                                            // 往左歪几度、往前栽几度
static const v3 HEEL = {-0.40f, 0.0f, -0.10f};                                                         // 绕着右后脚底歪
static const float RO = 0.76f, RI = 0.41f, RH = 0.115f;                                                // 井圈
static float gone(float a) {                                                                           // 左脚底下掏空到多高（a：度，0 右，90 朝镜头，180 左）
	const float k = std::fabs(a - 182.0f); return 0.84f * step01(100.0f, 58.0f, k) + 0.10f * gn(V(a * 0.045f, 0.4f, 0.7f), 21);
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != RING && s.seed != ARC) return d;
	const float k = std::hypot(q.x, q.z);
	d = std::fmax(d, k - RO + 0.020f + 0.030f * gn(V(q.x / k * 1.7f, 0.5f, q.z / k * 1.7f + s.seed), 577) + 0.008f * chips(u, 0.075f, 578));
	const float top = q.y - RH + 0.012f + 0.012f * gn(V(q.x * 2.7f, 0.5f, q.z * 2.7f), 556);
	d = smax(d, top, 0.012f); d = smax(d, ((RI + 0.030f - k) + (top + 0.030f)) * 0.7071f, 0.030f);
	const float a = std::atan2(q.z, q.x);
	for (int i = 0; i < 6; i++) {                                                                       // 绳子在里沿勒出来的深槽
		static const float G[6][3] = {{2.02f, 0.050f, 0.016f}, {2.16f, 0.085f, 0.019f}, {2.29f, 0.060f, 0.015f}, {2.50f, 0.075f, 0.018f}, {5.10f, 0.050f, 0.016f}, {5.32f, 0.070f, 0.018f}};
		float da = std::fabs(a - G[i][0]); da = std::fmin(da, 6.2831853f - da); if (da > 0.3f) continue;
		d = smax(d, G[i][2] - std::hypot(da * k, std::fmin(std::fmax(top + G[i][1] * (1.0f - sqr((k - RI) / 0.20f)), -0.2f), 0.0f)), 0.006f);
	}
	// 断口：圈上左前头缺一大牙，掉在底下的就是它
	const float at = 2.20f, w = 0.62f; float e = a - at; if (e < -3.1415927f) e += 6.2831853f; if (e > 3.1415927f) e -= 6.2831853f;
	const float in = (w - std::fabs(e)) * k + 0.030f * facets(u, 0.20f, 583) + 0.010f * chips(u, 0.06f, 584); TORN = std::fmin(TORN, std::fabs(in));
	return smax(d, s.seed == RING ? in : -in + 0.010f, 0.005f);
}
static void tip(size_t from) { shove(from, HEEL, 0, TIP, LEAN, V(0, 0, 0)); }
static float turf(float x, float z) { const float e = x - 0.80f - 0.10f * z - 0.10f * gn(V(z * 2.4f, 0.2f, 0.9f), 13); return 2.40f - 0.075f * x + 0.055f * gn(V(x * 1.9f, 0.3f, z * 1.9f), 12) + 0.020f * gn(V(x * 6.0f, 0.3f, z * 6.0f), 14) - 0.38f * step01(-0.06f, 0.16f, e) - 0.22f * std::fmax(e, 0.0f); }      // 老地面多高
static void lay() {
	// 井筒子：先垒成一面直的，再卷起来。从前埋在土里，外头没人修过，石头尾巴长长短短地支棱着
	const float R = 0.5f * (IN + OUT), L = 6.2831853f * R;
	auto ang = [&](float u) { float a = 270.0f - u / R * 57.29578f; return a < 0 ? a + 360.0f : a; };
	auto keep = [&](float u, float y, float h) { return y + 0.42f * h < TOP && y - 0.42f * h > gone(ang(u)) && u > 0.0f && u < L; };
	auto face = [&](float u, float y) { return 0.5f * (OUT - IN) + 0.050f * (1.0f - y / TOP) + 0.055f * std::fmax(gn(V(u * 3.1f, y * 3.1f, 0.2f), 31), -0.2f); };
	std::vector<cellstone> F = dry(0.0f, L, 0.0f, TOP, keep, face, 1.0f, 0.215f, 9715);
	pins(F, keep, face, 1.0f, 0.12f, 9735);
	curl(0, MID, R, 0.0f, 270.0f);
	tip(0);
	const size_t a = STONES.size();
	{ ash& s = put(MID + V(-0.13f, TOP + RH + 0.005f, 0.02f), V(RO, RH, RO), RING, 0, 2.0f, 4.0f); s.kind = 1; s.bore = RI; s.show = 63; s.mud = 0; s.wear = 0.012f; s.tone = 1.0f; s.old = 0.55f; s.grime = 0.3f; }
	tip(a);
	// 掉下来的那一牙：仰着陷在左前头的泥里，里沿的绳槽朝着人
	{ ash& s = put(V(0, 0, 0), V(RO, RH, RO), ARC); s.kind = 1; s.bore = RI; s.show = 63; s.mud = 0; s.wear = 0.012f; s.tone = 1.0f; s.old = 0.5f; s.grime = 0.4f;
	  const float c = std::cos(2.20f), t = std::sin(2.20f); const v3 out = norm(V(0.25f, -0.80f, -0.55f)), axis = norm(V(-0.35f, 0.45f, 0.82f) - out * dot(V(-0.35f, 0.45f, 0.82f), out)), w = cross(axis, out);
	  s.ay = axis; s.ax = out * c + w * t; s.az = out * t - w * c; s.at = V(-1.98f, 0.02f, 0.52f) - out * 0.62f; }
	// 老地面上铺的石板：左头一块探出来，底下已经空了；右头一块往下栽
	flag(V(-0.17f, turf(-0.10f, 0.10f) + 0.030f, 0.10f), 0.34f, 0.30f, 0.058f, 9761, 8.0f, 0.0f, 4.0f).mud = 0;
	flag(V(0.42f, turf(0.42f, 0.2f) + 0.014f, 0.20f), 0.24f, 0.34f, 0.050f, 9762, -10.0f, 0.0f, -3.0f);
	flag(V(1.08f, turf(1.08f, 0.16f) + 0.012f, 0.16f), 0.20f, 0.27f, 0.052f, 9763, 12.0f, 2.0f, -11.0f);
	flag(V(2.42f, 0.200f, 0.52f), 0.27f, 0.22f, 0.055f, 9764, 24.0f, 16.0f, -21.0f);
	// 土里夹的石头：上头一层拳头大的，底下几块大的
	for (int i = 0; i < 17; i++) {
		const float k = rnd1(i, 9771), x = -0.06f + 1.36f * k, r = 0.030f + 0.075f * sqr(rnd1(i, 9772)), y = 1.70f - 0.10f * k + 0.15f * (rnd1(i, 9779) - 0.5f);
		lump(V(x, y, 0.60f + 0.05f * rnd1(i, 9774)), V(r * (1.1f + 0.9f * rnd1(i, 9775)), r * 0.8f, r), 9780 + i, 360.0f * rnd1(i, 9776), 50.0f * (rnd1(i, 9777) - 0.5f), 50.0f * (rnd1(i, 9778) - 0.5f)).mud = 0;
	}
	auto rock = [](v3 at, v3 r, int seed, float yaw, float pitch, float roll) { crag(at, r, {{V(0.2f, 1, 0.3f), r.y * 0.85f}, {V(0, -1, 0.2f), r.y * 0.9f}}, seed, yaw, pitch, roll).mud = 0; };
	rock(V(0.30f, 0.98f, 0.70f), V(0.22f, 0.13f, 0.17f), 9801, 24.0f, 25.0f, -18.0f);
	rock(V(0.98f, 0.50f, 0.96f), V(0.21f, 0.13f, 0.17f), 9807, -34.0f, 12.0f, 9.0f);
	rock(V(-0.02f, 0.26f, 1.02f), V(0.20f, 0.13f, 0.17f), 9803, 40.0f, 10.0f, -12.0f);
	rock(V(0.86f, 1.26f, 0.62f), V(0.13f, 0.085f, 0.11f), 9804, 10.0f, 30.0f, 22.0f);
	// 井筒底下冲出来的，往左淌
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.42f + 0.75f * sqr(rnd1(i, seed))); freed(crag(V(mix(x0, x1, rnd1(i, seed + 1)), 0.28f + 0.07f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.25f + 0.4f * rnd1(i, seed + 3)), r * (0.62f + 0.25f * rnd1(i, seed + 4)), r), {{V(0.1f, 1, 0), r * 0.6f}, {V(0, -1, 0.1f), r * 0.6f}}, seed + 10 + i, 360.0f * rnd1(i, seed + 5))); } };
	drop(9, -2.30f, -1.62f, 0.00f, 0.75f, 0.140f, 9820);
	drop(6, 1.75f, 2.45f, 0.55f, 0.95f, 0.110f, 9850);
	guard(V(-0.2f, -0.2f, -0.9f), V(2.3f, 0.75f, 0.50f));
#ifndef UNSETTLED
	#include "settled/ruin_shaft.inc"
#endif
}
static float soil(v3 p) {
	const float w = 0.085f * gn(p * V(1.5f, 1.2f, 1.5f), 65) + 0.045f * gn(p * 3.1f, 66) + 0.020f * gn(p * V(8.0f, 4.0f, 8.0f), 67), run = 0.055f * std::fabs(gn(p * V(4.6f, 0.5f, 4.6f), 68)) - 0.014f;      // 面上的大起伏、雨水冲出来的竖沟
	static const float M[][5] = {{0.70f, 0.10f, 1.90f, 1.25f, 0.18f}, {-1.55f, 0.30f, 0.95f, 0.75f, 0.07f}, {2.10f, 0.25f, 0.85f, 0.95f, 0.30f}, {1.50f, 0.10f, 0.42f, 0.85f, 0.98f}, {2.26f, 0.12f, 0.50f, 0.88f, 0.70f}};
	float d = p.y < 1.3f ? mound(p, M) : 9.0f;
	// 井筒子两层石头当中的泥，里头一直黑到底
	{ static const ash f = []() { ash f; aim(f, 0, TIP, LEAN); return f; }(); const v3 v = p - HEEL; const float X = HEEL.x + dot(v, f.ax) - MID.x, y = dot(v, f.ay), Z = HEEL.z + dot(v, f.az) - MID.z, k = std::hypot(X, Z); float a = std::atan2(Z, X) * 57.29578f; if (a < 0) a += 360.0f;
	  const float full = smax(smax(k - OUT + 0.10f + 0.4f * w, y - TOP + 0.04f, 0.03f), gone(a) + 0.05f - y, 0.05f), hollow = smax(k - IN - 0.02f + 0.5f * w, TOP - 1.0f - y, 0.06f);
	  d = smin(d, smax(full, -hollow, 0.03f) * 0.9f, 0.03f); }
	// 剩下的老土：顶上一层草皮往外探，底下软的那层掏进去，再底下又胖出来
	{ const float T = turf(p.x, p.z), h = T - p.y, lip = step01(0.27f, 0.17f, h + 0.5f * w), soft = std::exp(-sqr((h - 0.62f) / 0.36f)), foot = step01(1.00f, 2.40f, h);
	  const float left = -0.12f - 0.12f * lip + 0.20f * soft - 0.26f * foot, right = 1.24f + 0.16f * step01(0.02f, 0.45f, h) + 0.62f * step01(0.35f, 1.90f, h), front = 0.66f + 0.11f * lip - 0.10f * soft + 0.42f * foot + 0.10f * p.x * (1.0f - p.x);
	  float b = smax(smax(left - p.x, p.x - right, 0.06f), smax(p.z - front, -0.82f - p.z, 0.06f), 0.16f) + w + run * (1.0f - lip);
	  d = smin(d, smax(b, p.y - T, 0.04f) * 0.72f, 0.06f); }
	// 右头滑下来的一大块，草皮还在上头，往右斜着；底下松了，散成一摊
	{ const float r = 34.0f * 0.01745329f, c = std::cos(r), s = std::sin(r), x = p.x - 1.84f, y = p.y - 0.84f, X = c * x - s * y, Y = s * x + c * y, lip = step01(0.04f, 0.13f, Y), edge = 0.10f * gn(V(p.z * 2.1f, 0.3f, 0.2f), 16);
	  float b = smax(std::fabs(X) - 0.47f - edge - 0.04f * lip + 0.10f * step01(0.05f, -0.45f, Y), std::fabs(p.z - 0.05f - 0.16f * X) - 0.60f - 0.05f * lip + 0.10f * step01(0.0f, -0.4f, Y), 0.18f) + 1.3f * w + run * (1.0f - lip);
	  d = smin(d, smax(b, smax(Y - 0.25f + 0.08f * gn(V(X * 2.0f, 0.4f, p.z * 2.0f), 15) + 0.02f * gn(V(X * 7.0f, 0.4f, p.z * 7.0f), 17), -Y - 1.15f, 0.05f), 0.06f) * 0.72f, 0.14f); }
	return std::fmax(d, -p.z - 1.05f);
}
// ---------------- 草皮底下吊着的须根 ----------------
static const float PITH[2] = {0.004f, -0.003f};
static const float RINGW = 0.0085f, RELIEF = 0.0020f;
static const knot KNOT[] = {{0, 0, 0}};
static const split SPLIT[] = {{0, 0, 0, 0, 0, 0}};
#include "poles.hpp"
#include "limbs.hpp"
static const std::vector<pole>& poles() { static const std::vector<pole> P = {}; return P; }
static const std::vector<limb>& limbs() {
	static const std::vector<limb> B = []() {
		std::vector<limb> B;
		auto root = [&](float x, float y, float z, v3 to, float l, float r, int seed) {
			const float a = l * (0.10f + 0.12f * rnd1(seed, 1)), b = l * (0.16f * (rnd1(seed, 2) - 0.5f));
			B.push_back(grow({{x, y, z, r}, {x + to.x * a, y - 0.30f * l, z + to.z * a, r * 0.82f}, {x + to.x * a * 1.2f + b, y - 0.68f * l, z + to.z * a * 1.1f, r * 0.62f}, {x + to.x * a * 0.7f - b, y - l, z + to.z * a * 0.8f, r * 0.50f}}, seed, 3.0f + seed % 17, 0.012f, 1, 0.020f, 0.05f, 0.0f, 0.4f));
		};
		static const float AT[][4] = {{0.04f, 2.17f, 0.34f, 0.0150f}, {0.11f, 2.12f, 0.58f, 0.0210f}, {0.34f, 2.16f, 0.26f, 0.0140f}, {0.58f, 2.10f, 0.46f, 0.0170f}, {0.63f, 2.13f, 0.24f, 0.0140f}, {1.02f, 1.70f, 0.40f, 0.0180f}};
		for (int i = 0; i < 6; i++) root(AT[i][0], AT[i][1], 0.70f, V(1.2f * (rnd1(i, 9862) - 0.5f), 0, 0.8f), AT[i][2], AT[i][3], 9870 + i);
		for (int i = 0; i < 4; i++) root(-0.20f, 2.20f, 0.45f - 0.28f * i, V(-0.6f, 0, 0.1f), 0.28f + 0.44f * rnd1(i, 9865), 0.0150f + 0.006f * rnd1(i, 9866), 9890 + i);
		// 一根粗的从土里伸出来，搭在井筒上，又断了
		B.push_back(grow({{0.10f, 1.72f, 0.28f, 0.040f}, {-0.14f, 1.68f, 0.30f, 0.034f}, {-0.38f, 1.52f, 0.36f, 0.027f}, {-0.52f, 1.22f, 0.42f, 0.020f}}, 9899, 41.0f, 0.02f, 1, 0.034f, 0.08f, 1.0f, 0.5f));
		return B;
	}();
	return B;
}
static float extra(v3 p, float d, tim* q) { tim t{}; const float w = limbs_near(p, 9.0f, &t); if (w < d) { if (q) *q = t; return w; } return d; }
static float damp_at(v3 p, const tim&) { return clampf(0.45f + 0.10f * gn(p * 5.0f, 42), 0.22f, 0.60f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.05f ? d : cracks(d + 0.0040f * gullies(q), q); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.30f, 0.10f, 0.95f)), 0.30f, 0.030f, 0.9f, 441}};
static const seam SEAM[] = {{0.05f, 0.012f, 0.014f, 471}, {0.55f, 0.010f, 0.012f, 477}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
