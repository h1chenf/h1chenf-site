// 旧地面只剩这一墩：从前的地面比现在高出两米半，一口井就挖在那上头。年年发大水，地一层一层叫水掏走，井筒子没了土护着，光着身子戳在外头，前脚底下也掏空了；
// 井口朝人这边和右边一级一级塌下来，看得见筒子里头是空的；井圈只剩后头小半圈。口上还横着打水搭绳子的那根木头，绳子磨出来几道深槽：一头搁在井圈上，一头还插在右边没冲走的老土里。
// 老土顶上留着当年井台铺的几块石板和草皮，草皮底下吊着须根；右头又滑下来一大块，草皮斜着朝天，搭在半腰。
// 影子靠三样：横在井口上的那根木头，底下透着亮；井筒子左高右低塌成几级；井筒子和土墩子当中一道亮缝，上宽下窄，半腰就合上了：一直亮到地上就像一扇门。
// 井筒子别歪过六度，口沿别留一整圈：斜着的圆筒子头上翻一圈边，涂黑了就是一门翘着的炮。井筒子只空上头一米，再往下填黑，看不穿；真的井口用 zc_ruin_well。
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
static const float IN = 0.40f, OUT = 0.62f, TOP = 2.05f;                                              // 井筒子里半径、外半径、垒到多高
static const float LEAN = 5.0f, TIP = 4.0f;                                                             // 往左歪几度、往前栽几度
static const v3 HEEL = {-0.40f, 0.0f, -0.10f};                                                         // 绕着右后脚底歪
static const float RO = 0.76f, RI = 0.41f, RH = 0.115f;                                                // 井圈
static float gone(float a) {                                                                           // 左脚底下掏空到多高（a：度，0 右，90 朝镜头，180 左）
	const float k = std::fabs(a - 182.0f); return 0.84f * step01(100.0f, 58.0f, k) + 0.10f * gn(V(a * 0.045f, 0.4f, 0.7f), 21);
}
static float rim(float a) {                                                                            // 井口塌剩多高：左后头还是原来的，往右、往前一级一级矮下去，看得见筒子里头
	float k = std::fabs(a - 205.0f); k = std::fmin(k, 360.0f - k); const float front = a < 180.0f ? 1.0f : 0.0f;
	return TOP - 0.22f * step01(66.0f, 72.0f, k) - (0.24f + 0.10f * front) * step01(94.0f, 101.0f, k) - 0.26f * step01(122.0f, 130.0f, k) - 0.14f * step01(152.0f, 160.0f, k);
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != RING && s.seed != ARC) return d;
	const float k = std::hypot(q.x, q.z);
	d = std::fmax(d, k - RO + 0.020f + 0.030f * gn(V(q.x / k * 1.7f, 0.5f, q.z / k * 1.7f + s.seed), 577) + 0.008f * chips(u, 0.075f, 578));
	const float top = q.y - RH + 0.012f + 0.012f * gn(V(q.x * 2.7f, 0.5f, q.z * 2.7f), 556);
	d = smax(d, top, 0.012f); d = smax(d, ((RI + 0.030f - k) + (top + 0.030f)) * 0.7071f, 0.030f);
	const float a = std::atan2(q.z, q.x);
	for (int i = 0; i < 6; i++) {                                                                       // 绳子在里沿勒出来的深槽
		static const float G[6][3] = {{1.28f, 0.060f, 0.016f}, {2.86f, 0.050f, 0.015f}, {3.42f, 0.055f, 0.015f}, {3.58f, 0.090f, 0.019f}, {3.76f, 0.060f, 0.016f}, {4.16f, 0.070f, 0.018f}};      // 掉下来那一牙上只留一道，多了像一排牙
		float da = std::fabs(a - G[i][0]); da = std::fmin(da, 6.2831853f - da); if (da > 0.3f) continue;
		d = smax(d, G[i][2] - std::hypot(da * k, std::fmin(std::fmax(top + G[i][1] * (1.0f - sqr((k - RI) / 0.20f)), -0.2f), 0.0f)), 0.006f);
	}
	// 井圈只剩后头小半圈，里壁朝着人；掉在底下的是右前头那一截
	const float at = s.seed == RING ? 3.52f : 1.15f, w = s.seed == RING ? 1.02f : 0.52f; float e = a - at; if (e < -3.1415927f) e += 6.2831853f; if (e > 3.1415927f) e -= 6.2831853f;
	const float out = (std::fabs(e) - w) * k + 0.034f * facets(u, 0.20f, 583) + 0.010f * chips(u, 0.06f, 584); TORN = std::fmin(TORN, std::fabs(out));
	return smax(d, out, 0.005f);
}
static void tip(size_t from) { shove(from, HEEL, 0, TIP, LEAN, V(0, 0, 0)); }
static float turf(float x, float z) { const float e = x - 0.80f - 0.10f * z - 0.10f * gn(V(z * 2.4f, 0.2f, 0.9f), 13); return 2.52f - 0.075f * x + 0.055f * gn(V(x * 1.9f, 0.3f, z * 1.9f), 12) + 0.020f * gn(V(x * 6.0f, 0.3f, z * 6.0f), 14) - 0.38f * step01(-0.06f, 0.16f, e) - 0.22f * std::fmax(e, 0.0f); }      // 老地面多高
static void lay() {
	// 井筒子：先垒成一面直的，再卷起来。从前埋在土里，外头没人修过，石头尾巴长长短短地支棱着
	const float R = 0.5f * (IN + OUT), L = 6.2831853f * R;
	auto ang = [&](float u) { float a = 270.0f - u / R * 57.29578f; return a < 0 ? a + 360.0f : a; };
	auto keep = [&](float u, float y, float h) { const float a = ang(u); return y + 0.42f * h < rim(a) + (a > 140.0f && a < 262.0f ? 0.055f : 0.0f) && y - 0.42f * h > gone(a) && u > 0.0f && u < L; };      // 垫着井圈的那半边，石头顶到井圈底下
	auto face = [&](float u, float y) { return 0.5f * (OUT - IN) + 0.050f * (1.0f - y / TOP) + 0.055f * std::fmax(gn(V(u * 3.1f, y * 3.1f, 0.2f), 31), -0.2f); };
	std::vector<cellstone> F = dry(0.0f, L, 0.0f, TOP, keep, face, 1.0f, 0.215f, 9715);
	pins(F, keep, face, 1.0f, 0.12f, 9735);
	// 里头那面：从塌掉的前沿看得见的那半圈，一圈一圈绕过去，看一眼就知道是井
	auto keep_in = [&](float u, float y, float h) { const float a = ang(u); return y + 0.42f * h < rim(a) + (a > 140.0f && a < 262.0f ? 0.03f : -0.02f) && y > 0.86f && a > 132.0f && a < 352.0f && u > 0.0f && u < L; };
	auto face_in = [&](float u, float y) { return -0.5f * (OUT - IN) - 0.018f * gn(V(u * 3.7f, y * 3.7f, 0.7f), 33); };
	dry(0.0f, L, 0.0f, TOP, keep_in, face_in, -1.0f, 0.165f, 9721, true);
	curl(0, MID, R, 0.0f, 270.0f);
	tip(0);
	const size_t a = STONES.size();
	{ ash& s = put(MID + V(-0.13f, TOP + RH - 0.015f, 0.02f), V(RO, RH, RO), RING); s.kind = 1; s.bore = RI; s.show = 63; s.mud = 0; s.wear = 0.012f; s.tone = 1.0f; s.old = 0.55f; s.grime = 0.3f; }
	tip(a);
	// 掉下来的那一牙：仰着陷在左前头的泥里，里沿的绳槽朝着人
	{ ash& s = put(V(0, 0, 0), V(RO, RH, RO), ARC); s.kind = 1; s.bore = RI; s.show = 63; s.mud = 0; s.wear = 0.012f; s.tone = 1.0f; s.old = 0.5f; s.grime = 0.4f;
	  const float c = std::cos(1.15f), t = std::sin(1.15f); const v3 out = norm(V(0.25f, -0.80f, -0.55f)), axis = norm(V(-0.35f, 0.45f, 0.82f) - out * dot(V(-0.35f, 0.45f, 0.82f), out)), w = cross(axis, out);
	  s.ay = axis; s.ax = out * c + w * t; s.az = out * t - w * c; s.at = V(-1.98f, 0.02f, 0.52f) - out * 0.62f; }
	// 老地面上铺的石板：别探到木头上头去，两道横的叠着，涂黑了是一张嘴；右头一块往下栽
	flag(V(0.08f, turf(0.08f, 0.16f) + 0.012f, 0.16f), 0.21f, 0.30f, 0.050f, 9761, 14.0f, 0.0f, 3.0f).mud = 0;
	flag(V(0.55f, turf(0.55f, 0.2f) + 0.008f, 0.20f), 0.24f, 0.32f, 0.050f, 9762, -10.0f, 0.0f, -4.0f);
	flag(V(1.08f, turf(1.08f, 0.16f) + 0.012f, 0.16f), 0.20f, 0.27f, 0.052f, 9763, 12.0f, 2.0f, -11.0f);
	flag(V(2.42f, 0.200f, 0.52f), 0.27f, 0.22f, 0.055f, 9764, 24.0f, 16.0f, -21.0f);
	// 土里夹的石头：上头一层拳头大的，底下几块大的
	{ auto on = [](float x, float y) { float z = 1.25f; for (int k = 0; k < 90; k++) { const float d = soil(V(x, y, z)); if (d < 0.003f) break; z -= 0.8f * d; } return z; };      // 这一点的土面在哪个 z
	  std::vector<v3> G;
	  for (int i = 0; i < 340 && G.size() < 66; i++) {                                                  // 先大后小地撒，谁也不压着谁；挤成一片就像撕下来的纸边
		const float k = rnd1(i, 9771), x = mix(-0.03f, 1.34f, k), r = i < 40 ? 0.034f + 0.024f * rnd1(i, 9772) : 0.013f + 0.014f * rnd1(i, 9773), y = 1.80f - 0.17f * k * k + (i < 40 ? 0.10f : 0.24f) * (rnd1(i, 9779) - 0.5f);
		if (i < 40 && G.size() > 8) continue;
		bool ok = true; for (const v3& g : G) if (sqr((g.x - x) / 1.25f) + sqr(g.y - y) < sqr(1.06f * (g.z + r))) { ok = false; break; }
		if (!ok) continue;
		G.push_back(V(x, y, r));
		lump(V(x, y, on(x, y) - 0.22f * r), V(r * (1.15f + 0.35f * rnd1(i, 9775)), r * 0.82f, r * 1.1f), 9910 + i, 360.0f * rnd1(i, 9776), 50.0f * (rnd1(i, 9777) - 0.5f), 50.0f * (rnd1(i, 9778) - 0.5f)).mud = 0;
	  } }
	auto rock = [](v3 at, v3 r, int seed, float yaw, float pitch, float roll) { crag(at, r, {{V(0.2f, 1, 0.3f), r.y * 0.85f}, {V(0, -1, 0.2f), r.y * 0.9f}}, seed, yaw, pitch, roll).mud = 0; };
	rock(V(-0.12f, 0.12f, 0.90f), V(0.13f, 0.11f, 0.12f), 9811, 24.0f, 14.0f, -18.0f);
	rock(V(0.20f, 0.10f, 1.02f), V(0.10f, 0.08f, 0.10f), 9812, -35.0f, 8.0f, 22.0f);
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
	static const float M[][5] = {{0.70f, 0.10f, 1.90f, 1.25f, 0.18f}, {0.08f, -0.12f, 0.50f, 0.74f, 1.04f}, {-1.55f, 0.30f, 0.95f, 0.75f, 0.07f}, {2.10f, 0.25f, 0.85f, 0.95f, 0.30f}, {1.50f, 0.10f, 0.42f, 0.85f, 0.98f}, {2.26f, 0.12f, 0.50f, 0.88f, 0.70f}};
	float d = p.y < 1.3f ? mound(p, M) : 9.0f;
	// 井筒子两层石头当中的泥，里头一直黑到底
	{ static const ash f = []() { ash f; aim(f, 0, TIP, LEAN); return f; }(); const v3 v = p - HEEL; const float X = HEEL.x + dot(v, f.ax) - MID.x, y = dot(v, f.ay), Z = HEEL.z + dot(v, f.az) - MID.z, k = std::hypot(X, Z); float a = std::atan2(Z, X) * 57.29578f; if (a < 0) a += 360.0f;
	  const float full = smax(smax(k - OUT + 0.10f + 0.4f * w, y - rim(a) + 0.05f, 0.03f), gone(a) + 0.05f - y, 0.05f), hollow = smax(k - IN - 0.060f + 0.4f * w, TOP - 1.25f - y, 0.06f);
	  d = smin(d, smax(full, -hollow, 0.03f) * 0.9f, 0.03f); }
	// 剩下的老土：顶上一层草皮往外探，底下软的那层掏进去。左边从上到下只往里退一回，底下别再胖出来：上头探、下头也探，就是一张朝左张着的嘴
	{ const float T = turf(p.x, p.z), h = T - p.y, lip = step01(0.27f, 0.17f, h + 0.5f * w), soft = std::exp(-sqr((h - 0.62f) / 0.36f)), foot = step01(1.00f, 2.40f, h);
	  const float left = -0.12f - 0.12f * lip + 0.19f * step01(0.22f, 0.62f, h) - 0.05f * foot, right = 1.24f + 0.16f * step01(0.02f, 0.45f, h) + 0.62f * step01(0.35f, 1.90f, h), front = 0.66f + 0.11f * lip - 0.10f * soft + 0.42f * foot + 0.10f * p.x * (1.0f - p.x);
	  const float bed = 0.034f * strata(h + 0.14f * gn(V(p.x * 0.8f, 0.3f, p.z * 0.8f), 92), p, 0.17f, 91, 0.7f) * step01(0.30f, 0.42f, h) * step01(2.3f, 1.7f, h);      // 土是一层一层积起来的
	  float b = smax(smax(left - p.x, p.x - right, 0.06f), smax(p.z - front, -0.82f - p.z, 0.06f), 0.16f) + w + run * (1.0f - lip) - bed;
	  d = smin(d, smax(b, p.y - T, 0.04f) * 0.72f, 0.06f); }
	// 右头滑下来的一大块，草皮还在上头，往右斜着；底下松了，散成一摊
	{ const float r = 34.0f * 0.01745329f, c = std::cos(r), s = std::sin(r), x = p.x - 1.84f, y = p.y - 0.84f, X = c * x - s * y, Y = s * x + c * y, lip = step01(0.04f, 0.13f, Y), edge = 0.10f * gn(V(p.z * 2.1f, 0.3f, 0.2f), 16);
	  float b = smax(std::fabs(X) - 0.47f - edge - 0.04f * lip + 0.10f * step01(0.05f, -0.45f, Y), std::fabs(p.z - 0.05f - 0.16f * X) - 0.60f - 0.05f * lip + 0.10f * step01(0.0f, -0.4f, Y), 0.18f) + 1.3f * w + run * (1.0f - lip);
	  d = smin(d, smax(b, smax(Y - 0.25f + 0.08f * gn(V(X * 2.0f, 0.4f, p.z * 2.0f), 15) + 0.02f * gn(V(X * 7.0f, 0.4f, p.z * 7.0f), 17), -Y - 1.15f, 0.05f), 0.06f) * 0.72f, 0.14f); }
	return std::fmax(d, -p.z - 1.05f);
}
// ---------------- 草皮底下吊着的须根 ----------------
static const float PITH[2] = {0.004f, -0.003f};
static const float RINGW = 0.0100f, RELIEF = 0.0030f;
static const knot KNOT[] = {{0, 0, 0}};
static const split SPLIT[] = {{75.0f, 21.45f, 22.5f, 0.0080f, 0.060f, 1}, {250.0f, 19.98f, 20.55f, 0.0080f, 0.060f, 2}};
#include "poles.hpp"
#include "limbs.hpp"
// 横在井口上搭绳子的那根：左头搁在井圈上，右头插在老土里、石板底下；井筒子往左歪了，左头跟着往下坐，所以木头左低右高，跟井圈贴着。绳子磨出来的槽在井口正上头
static const v3 BEAM[2] = {{-1.94f, 2.232f, 0.16f}, {0.55f, 2.356f, 0.18f}};
static const float SAG = 0.060f;                                                                     // 当中往下坠：压了多少年
static const std::vector<pole>& poles() { static const std::vector<pole> P = {{BEAM[0], BEAM[1], 0.104f, 0.094f, 0.0f, 20.0f, 0, 9870, true, V(-0.95f, 0.26f, 0.18f), V(0, 0, 0), SAG}}; return P; }
static float worn(v3 p, const tim& q) {                                                               // 绳子磨出来的槽：一道深的、两道浅的，隔得有宽有窄，不然像一串珠子；上头半圈深，两边浅
	if (q.t < 20.0f) return 0.0f;
	static const float AT[3][3] = {{0.68f, 0.120f, 0.098f}, {0.93f, 0.046f, 0.050f}, {1.33f, 0.072f, 0.066f}};
	const float m = sat((q.t - 20.0f) / 2.49f), up = p.y - mix(BEAM[0].y, BEAM[1].y, m) + SAG * 4.0f * m * (1.0f - m); float c = 0.0f;
	for (auto& g : AT) { const float e = std::fabs(q.t - 20.0f - g[0] - 0.10f * q.a) / g[2]; if (e < 1.0f) c = smax(c, g[1] * (0.5f + 0.5f * std::cos(3.1416f * e)), 0.010f); }
	return c * step01(-0.050f, 0.085f, up);
}
static const std::vector<limb>& limbs() {
	static const std::vector<limb> B = []() {
		std::vector<limb> B;
		auto root = [&](float x, float y, float z, v3 to, float l, float r, int seed) {
			const float a = l * (0.16f + 0.16f * rnd1(seed, 1)), b = l * (0.30f * (rnd1(seed, 2) - 0.5f));
			B.push_back(grow({{x, y, z, r}, {x + to.x * a, y - 0.24f * l, z + to.z * a, r * 0.84f}, {x + to.x * a * 1.1f + b, y - 0.62f * l, z + to.z * a * 1.1f, r * 0.66f}, {x + to.x * a * 0.5f - 0.6f * b, y - l, z + to.z * a * 0.8f, r * 0.52f}}, seed, 3.0f + seed % 17, 0.012f, 1, 0.034f, 0.10f, 0.0f, 0.55f));
		};
		static const float AT[][5] = {{0.10f, 2.27f, 0.60f, 0.0185f, 0.9f}, {0.35f, 2.26f, 0.20f, 0.0135f, -0.8f}, {0.63f, 2.24f, 0.42f, 0.0160f, -1.1f}, {0.76f, 2.23f, 0.17f, 0.0130f, 0.7f}, {1.02f, 1.83f, 0.34f, 0.0160f, 1.0f}};
		for (int i = 0; i < 5; i++) root(AT[i][0], AT[i][1], 0.69f, V(AT[i][4], 0, 0.5f), AT[i][2], AT[i][3], 9870 + i);
		static const float L[][4] = {{-0.18f, 0.40f, 0.62f, 0.0190f}, {-0.20f, 0.06f, 0.40f, 0.0160f}, {-0.16f, -0.22f, 0.22f, 0.0140f}};      // 吊在亮缝里的：两长一短
		for (int i = 0; i < 3; i++) root(L[i][0], 2.31f, L[i][1], V(-0.5f + 0.5f * i, 0, 0.1f), L[i][2], L[i][3], 9890 + i);
		return B;
	}();
	return B;
}
static float extra(v3 p, float d, tim* q) { tim t{}; const float w = limbs_near(p, 9.0f, &t); if (w < d) { if (q) *q = t; return w; } return d; }
static float damp_at(v3 p, const tim&) { return clampf(0.45f + 0.10f * gn(p * 5.0f, 42), 0.22f, 0.60f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.05f ? d : cracks(d + 0.0040f * gullies(q) + worn(p, q), q); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.30f, 0.10f, 0.95f)), 0.30f, 0.030f, 0.9f, 441}};
static const seam SEAM[] = {{0.05f, 0.012f, 0.014f, 471}, {0.55f, 0.010f, 0.012f, 477}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define OWN_SOIL
static float fibre(v3 p) {                                                                             // 须根是黑的；木头让绳子磨了多少年的槽里油亮，发白
	tim t{}; if (limbs_near(p, 9.0f, &t) < 0.012f) return 0.24f;
	tim q; float d; which(p, &q, &d); return 0.52f + 0.30f * step01(0.012f, 0.050f, worn(p, q));
}
#define WOODTONE fibre(p)
#include "masonry_skin.hpp"
// 土的断面。离老地面多深定它是哪一层：上头一掌多是黑土，缠满草根；往下黄土，当中夹一层碎石子；一米往下是硬土，干湿来回，裂成一块一块。脚下还是平常的泥
static float under(v3 p) { return turf(p.x, p.z) - p.y + 0.07f * gn(V(p.x * 2.1f, 0.3f, p.z * 2.1f), 861) + 0.02f * gn(p * 9.0f, 862); }
static float bank(v3 p) { return step01(0.18f, 0.42f, p.y) * step01(1.75f, 1.45f, p.x + 0.12f * gn(p * 3.0f, 863)); }
static float roots(v3 p, float h) {                                                                    // 草根：头发丝粗细，往下垂着缠在一起
	const v3 q = p + V(gn(p * 7.0f, 871), 0, gn(p * 7.0f, 872)) * 0.030f; const float a = std::fabs(gn(q * V(46.0f, 5.0f, 46.0f), 873)), b = std::fabs(gn((q + V(0.3f * p.y, 0, -0.2f * p.y)) * V(70.0f, 8.0f, 70.0f), 874));
	return std::fmax(step01(0.055f, 0.0f, a), 0.7f * step01(0.050f, 0.0f, b)) * step01(0.42f, 0.10f, h);
}
static float cracked(v3 p, float h, uint32_t* id) {                                                    // 硬土上的裂缝，粗的一圈里头再裂细的
	const v3 q = p + V(gn(p * 6.0f, 875), gn(p * 6.0f, 876), gn(p * 6.0f, 877)) * 0.045f; const cell a = worley(q * V(5.2f, 4.2f, 5.2f), 878, 0.9f), b = worley(q * V(13.0f, 11.0f, 13.0f), 879, 0.9f); *id = a.id;
	return std::fmax(step01(0.085f, 0.0f, a.f2 - a.f1), 0.45f * step01(0.090f, 0.0f, b.f2 - b.f1)) * step01(0.85f, 1.25f, h) * step01(-0.35f, 0.05f, gn(p * 1.7f, 880));
}
static float own_soil(v3 p, float d, float r) {
	const float on = bank(p), h = under(p); if (on < 0.01f) return r;
	uint32_t id; const float c = cracked(p, h, &id), rill = std::fabs(gn(V(p.x * 13.0f, p.y * 1.1f, p.z * 13.0f), 881));
	return r + on * (0.0100f * c - 0.0035f * roots(p, h) + 0.0060f * step01(0.10f, 0.0f, rill) * step01(0.35f, 0.70f, h) + 0.0050f * facets(p, 0.085f, 882) * step01(0.30f, 0.60f, h));
}
static void own_soil_paint(v3 p, v3 n, float cave, float edge, Paint& c) {
	const float on = bank(p), h = under(p); if (on < 0.01f) return;
	uint32_t id; const float k = cracked(p, h, &id), black = step01(0.36f, 0.20f, h), gravel = std::exp(-sqr((h - 0.70f) / 0.10f)), hard = step01(0.85f, 1.25f, h);
	v3 a = c.alb * mix(1.0f, 0.62f, black); a = a * mix(1.0f, 1.22f, gravel); a = mix(a, a * (1.22f + 0.30f * (rnd(id) - 0.5f)), hard);
	a = a * mix(1.0f, 0.42f, k); const float hair = roots(p, h) * (n.y < 0.75f ? 1.0f : 0.3f); a = mix(a, V(0.150f, 0.135f, 0.105f) * mix(1.0f, 0.55f, cave), 0.62f * hair);
	c.alb = mix(c.alb, a, on); c.rough = mix(c.rough, 0.96f, on);
}
