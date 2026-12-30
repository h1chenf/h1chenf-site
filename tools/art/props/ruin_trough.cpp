// 断了的石槽：一整块石头掏出来的水槽，两头各架在一块垫石上，给牲口喝水的。槽当中断了，断口落在地上，两半往当中塌成一个“人”字倒过来的样子。
// 左半截横着，槽口往镜头这边栽；右半截断口朝着镜头，看得见里头是空的，光从背后漫进来，照着里头那一侧和槽底。
// 前沿让牲口的脖子磨得一凹一凹，那一头有个豁口，水满了从那儿淌出去。槽里积着泥。
#include "core.hpp"
static const box BOX = {{-1.52f, -0.14f, -1.12f}, {1.50f, 0.98f, 0.98f}};
#ifndef CELL
#define CELL 0.0046f
#endif
#include "erode.hpp"
#define MARKS
#define NICKS 130
#include "rubble.hpp"

enum { TROUGH = 9501 };
static const float LL = 0.90f, HH = 0.235f, WW = 0.365f;                                              // 半长、半高、半宽
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != TROUGH) return d;
	d = std::fmax(d, smax(std::fabs(q.x) - LL + 0.012f, std::fabs(q.z) - WW + 0.012f, 0.080f) + 0.010f * gn(u * 4.0f, 561) + 0.0065f * chips(u, 0.060f, 564) * step01(HH - 0.02f, HH - 0.10f, q.y));      // 外头没磨平，留着一凿一凿的坑；四个角磕圆了
	const float up = sat((q.y + HH) / (2 * HH)), hx = LL - 0.175f + 0.022f * up, hz = WW - 0.150f + 0.028f * up;      // 掏空的那一块：上头宽、底下窄，底是圆的
	const float in = smax(smax(std::fabs(q.x) - hx, std::fabs(q.z) - hz, 0.095f), -HH + 0.170f - q.y, 0.080f) + 0.004f * chips(u, 0.050f, 562);
	d = std::fmax(d, -in);
	float dip = 0.0f;                                                                                       // 槽沿磨凹的地方
	static const float DIP[][3] = {{-0.52f, 0.10f, 0.020f}, {-0.20f, 0.08f, 0.013f}, {0.34f, 0.12f, 0.022f}};
	for (const float* k : DIP) dip += k[2] * std::exp(-sqr((q.x - k[0]) / k[1]));
	d = smax(d, q.y - HH + dip * step01(-0.12f, 0.08f, q.z) + 0.007f * gn(u * 6.0f, 563), 0.012f);
	if (q.x > LL - 0.28f) d = smax(d, -(std::hypot((q.y - HH - 0.010f) * 0.8f, q.z - 0.03f) - 0.058f), 0.012f);                               // 溢水的豁口
	return d;
}
// 把石头自己身上的一点 a 放到 to 那儿
static void pin(ash& s, v3 a, v3 to) { s.at = to - (s.ax * a.x + s.ay * a.y + s.az * a.z); }
static void lay() {
	// 垫石
	crag(V(-0.92f, 0.075f, -0.02f), V(0.20f, 0.155f, 0.33f), {{V(0.10f, 1, 0.04f), 0.150f}, {V(0, -1, 0), 0.15f}, {V(1, 0.12f, 0.05f), 0.185f}, {V(-1, 0.10f, 0.1f), 0.19f}, {V(0.05f, 0.10f, 1), 0.31f}, {V(0, 0.1f, -1), 0.31f}}, 9601, 6.0f);
	crag(V(0.83f, 0.085f, -0.62f), V(0.33f, 0.160f, 0.19f), {{V(-0.05f, 1, 0.12f), 0.152f}, {V(0, -1, 0), 0.15f}, {V(1, 0.12f, 0.05f), 0.31f}, {V(-1, 0.10f, 0.1f), 0.31f}, {V(0.05f, 0.10f, 1), 0.178f}, {V(0, 0.1f, -1), 0.18f}}, 9602, -12.0f);
	// 两半：同一个断面
	const v3 n = norm(V(1.0f, 0.16f, 0.24f)); const float off = 0.035f;
	auto half = [&](float yaw, float pitch, float roll, float side) -> ash& { ash& s = put(V(0, 0, 0), V(LL, HH, WW), TROUGH, yaw, pitch, roll); s.show = 63; s.mud = 0; s.face = s.flake = 0; s.wear = 0.014f; s.tone = 0.86f; s.grime = 0.45f; s.old = 0.55f; s.rough = 0.85f; snap(s, n * side, off * side, side); return s; };
	{ ash& s = half(-9.0f, 13.0f, -19.0f, 1.0f); pin(s, V(-LL + 0.17f, -HH, 0), V(-0.93f, 0.222f, -0.03f)); }
	{ ash& s = half(-68.0f, -4.0f, 17.0f, -1.0f); pin(s, V(LL - 0.17f, -HH, 0), V(0.80f, 0.235f, -0.58f)); }
	{ const ash b = STONES[STONES.size() - 2]; ash s = b; s.kind = 4; s.cuts = 0; s.r = V(0.34f, 0.050f, 0.200f); pin(s, V(0.40f, HH - 0.195f, 0), b.at); s.seed = 9611; STONES.push_back(s); }      // 左半截里积的泥
	// 断开时崩下来的
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.40f + 0.75f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.30f + 0.07f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.2f + 0.5f * rnd1(i, seed + 3)), r * (0.50f + 0.25f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 50.0f * (rnd1(i, seed + 6) - 0.5f), 0); } };
	drop(9, -0.22f, 0.24f, 0.10f, 0.62f, 0.105f, 9700);
	drop(6, -1.20f, -0.55f, 0.36f, 0.62f, 0.085f, 9740);
#ifndef UNSETTLED
	#include "settled/ruin_trough.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.5f) return 9.0f;
	static const float M[][5] = {{-0.95f, 0.02f, 0.56f, 0.60f, 0.060f}, {-0.15f, 0.08f, 0.66f, 0.58f, 0.075f}, {0.62f, 0.12f, 0.60f, 0.62f, 0.060f}, {0.92f, -0.55f, 0.56f, 0.46f, 0.055f}};
	return mound(p, M);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.35f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
