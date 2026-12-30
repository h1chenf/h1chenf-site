// 井圈：一块大石头当中掏空了，里头圆、外头还是原来那几个歪面，有的地方厚有的地方薄。左边裂掉一大牙，断口空着，看得见后头；
// 掉下来的摔成两块：大的仰面躺在左边泥里，磨光的里壁朝着天，小的翻在前头。井台铺的乱石板朝左塌进去一角，就是它把井圈扯裂的。
// 圈口里沿让绳子勒出几道深槽，都挤在后头那一段，前头也有两道：打水的人总站在那儿。
// 井口里头是圆的，直径 0.84 米，正中在 MID，底下能接 zc_well_shaft；从平时的镜头看进去是黑的。
#include "core.hpp"
static const box BOX = {{-1.86f, -0.14f, -1.20f}, {1.46f, 0.86f, 1.34f}};
#ifndef CELL
#define CELL 0.0045f
#endif
#include "erode.hpp"
#define MARKS
#define NICKS 40
#define NICK_AT(s, q) step01(0.49f, 0.56f, std::hypot((q).x, (q).z))                          // 里沿是绳子和手磨圆的，不崩
#include "rubble.hpp"

enum { RING = 9101, ARC = 9102, BIT = 9103 };
static const v3 MID = {0.26f, 0.0f, 0.0f};
#ifndef NOD
#define NOD 10.0f                    // 往镜头这边栽下去几度：前头的井台陷了，圈口跟着露出来，朝天的那一圈正好迎着光
#define SUNK 0.040f                  // 圈底离地多高（正中）
#endif
static const float RO = 0.740f, RI = 0.420f, RH = 0.250f;                                             // 外半径（最厚的地方）、里半径、半高
static const float SIDE[][3] = {{4, 0.655f, 0.10f}, {47, 0.600f, 0.30f}, {92, 0.675f, 0.09f}, {131, 0.605f, 0.24f}, {176, 0.665f, 0.14f}, {221, 0.625f, 0.08f}, {268, 0.690f, 0.17f}, {318, 0.610f, 0.12f}};      // 外头那几个面：朝哪边、离正中多远、越往上越往里收多少
// 绳槽：朝哪边（0 右，90 镜头）、勒进去多深、半宽、往外勒了多远（米）
static const float ROPE[][4] = {{266.0f, 0.050f, 0.0125f, 0.10f}, {271.5f, 0.078f, 0.0150f, 0.17f}, {277.0f, 0.040f, 0.0110f, 0.08f}, {284.5f, 0.066f, 0.0140f, 0.14f}, {63.0f, 0.052f, 0.0150f, 0.235f}, {71.0f, 0.030f, 0.0120f, 0.12f}, {143.0f, 0.056f, 0.0150f, 0.17f}, {135.0f, 0.036f, 0.0125f, 0.11f}};
// 裂口：绕着圈走，断到多高（度，离正中多高）。两头各留一级断阶
static const float SPLIT_AT[][2] = {{101, 0.60f}, {105, 0.13f}, {113, 0.045f}, {119, 0.060f}, {128, -0.105f}, {150, -0.170f}, {183, -0.150f}, {199, -0.085f}, {207, -0.095f}, {221, 0.035f}, {229, 0.075f}, {235, 0.60f}};
static float split_d(float a, float y) {                    // 负的在底下（留在圈上的），正的在上头（掉下来的）
	if (a < 0) a += 360;
	const float R = 0.52f * 0.01745329f, x = a * R;
	float d = 9.0f, h = 9.0f;
	for (int i = 0; i < 11; i++) {
		const float x0 = SPLIT_AT[i][0] * R, y0 = SPLIT_AT[i][1], ex = SPLIT_AT[i + 1][0] * R - x0, ey = SPLIT_AT[i + 1][1] - y0, t = sat(((x - x0) * ex + (y - y0) * ey) / (ex * ex + ey * ey));
		d = std::fmin(d, std::hypot(x - x0 - ex * t, y - y0 - ey * t));
		if (x >= x0 && x < x0 + ex) h = y0 + ey * (x - x0) / ex;
	}
	return y < h ? -d : d;
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != RING && s.seed != ARC && s.seed != BIT) return d;
	const float k = std::sqrt(q.x * q.x + q.z * q.z), a = std::atan2(q.z, q.x) * 57.29578f;
	// 外头：几个歪面，棱钝，面上还有大的凹凸
	float o = -9.0f;
	for (auto& f : SIDE) { const float g = f[0] * 0.01745329f, t = 1.0f / std::sqrt(1.0f + f[2] * f[2]); o = smax(o, (q.x * std::cos(g) + q.z * std::sin(g) + (q.y + 0.10f) * f[2] - f[1]) * t, 0.030f); }
	o += 0.013f * gn(u * V(2.6f, 1.7f, 2.6f), 554) + 0.006f * facets(u, 0.16f, 555);
	d = smax(d, o, 0.010f);
	// 圈口高高低低，右边高、左边低；外沿崩过几大口，里沿磨圆了
	const float top = q.y - RH + 0.030f - 0.050f * q.x + 0.018f * q.z + 0.017f * gn(V(q.x * 2.7f, 0.5f, q.z * 2.7f), 556);
	d = smax(d, top, 0.012f);
	d = smax(d, (o + top) * 0.7071f + 0.014f + 0.080f * step01(0.14f, 0.42f, gn(V(q.x * 4.3f, 0.5f, q.z * 4.3f), 557)) + 0.010f * chips(u, 0.05f, 558), 0.008f);
	d = smax(d, (o + (-q.y - RH)) * 0.7071f + 0.020f + 0.022f * step01(0.0f, 0.42f, gn(V(q.x * 3.7f, 5.5f, q.z * 3.7f), 559)), 0.008f);
	d = smax(d, ((RI + 0.034f - k) + (top + 0.034f)) * 0.7071f, 0.034f);
	// 绳子从井里上来，翻过里沿往外拖：槽在里沿最深，往外、往下都慢慢浅
	for (auto& r : ROPE) {
		float da = a - r[0]; if (da < -180) da += 360; if (da > 180) da -= 360;
		if (std::fabs(da) > 24.0f) continue;
		const float side = da * 0.01745329f * k + 0.008f * gn(V(q.y * 7.0f, r[0], 0), 551), out = (k - RI) / r[3], down = (-top) / 0.30f;      // 往外走了几成、往下走了几成
		const float bed_ = std::fmax(top + r[1] * std::fmax(1.0f - out * out, 0.0f), (RI + r[1] * 0.75f * std::fmax(1.0f - down, 0.0f)) - k);
		if (out > 1.0f || down > 1.0f) continue;
		// 槽底是圆的：离槽底那条线多远
		const float in = std::fmin(std::fmax(top + r[1] * (1.0f - out * out), -0.2f), std::fmax((k - RI) - r[1] * 0.75f * (1.0f - down), -0.2f));
		(void)bed_;
		d = smax(d, r[2] - std::hypot(side, std::fmin(in, 0.0f)), 0.005f);
	}
	{ const float x = s.seed == BIT ? -0.02f - q.y + broke(u, 1.0f) : split_d(a, q.y) + broke(u, 1.0f); TORN = std::fabs(x); d = smax(d, s.seed == RING || s.seed == BIT ? x : 0.004f - x, 0.004f); }
	// 凿子一道道斜着打的外壁，下半截还看得见
	if (o > -0.03f && q.y < 0.10f) { float t = std::fabs(std::fmod(std::fabs(a * 0.01745329f * k * 0.8f + q.y * 0.75f + 9.0f + 0.010f * gn(u * 5.0f, 552)), 0.030f) - 0.015f); d += 0.0040f * step01(0.0085f, 0.002f, t) * step01(0.02f, 0.40f, gn(u * 2.1f, 553) + 0.10f - 0.5f * q.y); }
	return d;
}

static void lay() {
	// 井台：乱石板拼的，先立着垒成一面，再放倒
	auto keep = [](float x, float y, float) { float k = std::hypot(x - MID.x, y); return k > 0.47f && k < 0.93f + 0.17f * gn(V(x * 1.7f, y * 1.7f, 0.4f), 21); };
	auto face = [](float, float) { return 0.088f; };
	dry(-1.1f, 1.6f, -1.25f, 1.25f, keep, face, 1.0f, 0.215f, 7103, true);
	shove(0, V(0, 0, 0), 0, -90.0f, 0, V(0, 0, 0));
	for (ash& s : STONES) {
		s.wear = 0.012f; s.show = 63;
		const float x = s.at.x - MID.x, t = step01(0.34f, 0.95f, -x + 0.30f * s.at.z);                     // 左边、朝镜头那一角塌下去
		const float r = rnd1(s.seed, 61) - 0.5f, e = rnd1(s.seed, 62) - 0.5f;
		swing(s, s.at, 0, 7.0f * e * (1 + t) + 5.0f * t, 5.0f * r + 16.0f * t, V(-0.03f * t, 0.055f + 0.018f * r - 0.150f * t, 0.02f * t));
	}
	// 井圈：剩大半圈，往前栽、稍稍往左歪；裂口从左前转到左后，没裂到底
	auto dir = [](float deg) { float a = deg * 0.01745329f; return V(std::cos(a), 0, std::sin(a)); };
	auto ring = [&](v3 at, int seed) -> ash& { ash& s = put(at, V(RO, RH, RO), seed); s.kind = 1; s.bore = RI; s.show = 63; s.mud = 0; s.wear = 0.012f; s.tone = 1.03f; s.old = 0.55f; s.grime = seed == RING ? 0.22f : 0.35f; return s; };
	aim(ring(MID + V(0, SUNK + RH, 0), RING), 0, NOD, 3.0f);
	// 掉下来的：自己的 (cos mid, 0, sin mid) 是那块的正中，转到 out；圈的轴转到 axis
	auto drop = [&](ash& s, float mid, v3 top, v3 out, v3 axis, float up) {
		const float c = std::cos(mid * 0.01745329f), t = std::sin(mid * 0.01745329f);
		out = norm(out); axis = norm(axis - out * dot(axis, out));
		const v3 w = cross(axis, out);
		s.ay = axis; s.ax = out * c + w * t; s.az = out * t - w * c;
		s.at = top - out * 0.60f - axis * up;                                                          // top：外皮正中在哪儿
	};
	{ ash& s = ring(V(0, 0, 0), ARC); snap(s, dir(172.0f + 90.0f) + V(0, 0.16f, 0), 0.0f, 1.0f); snap(s, dir(106.0f - 90.0f) + V(0, 0.10f, 0), 0.0f, 1.0f); drop(s, 139.0f, V(-1.04f, -0.030f, 0.36f), V(-0.19f, -0.95f, -0.25f), V(-0.40f, 0.0f, 1.0f), 0.07f); }
	{ ash& s = ring(V(0, 0, 0), BIT); snap(s, dir(238.0f + 90.0f), 0.0f, 1.0f); snap(s, dir(208.0f - 90.0f) + V(0, -0.2f, 0), 0.0f, 1.0f); drop(s, 223.0f, V(-0.50f, 0.045f, 1.02f), V(-0.15f, -0.25f, 0.95f), V(-0.30f, 0.90f, 0.1f), 0.10f); }
#ifndef UNSETTLED
	#include "settled/ruin_well.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.60f) return 9.0f;
	static const float M[][5] = {{0.16f, 0.0f, 1.10f, 1.04f, 0.030f}, {-0.72f, 0.28f, 0.80f, 0.74f, 0.030f}, {-1.08f, 0.36f, 0.66f, 0.62f, 0.045f}, {-1.36f, 0.40f, 0.34f, 0.40f, 0.060f}};
	float d = mound(p, M), k = std::hypot(p.x - MID.x, p.z);
	if (k < 0.60f) d = std::fmin(std::fmax(d, 0.50f - k), std::fmax(p.y - 0.045f, k - 0.50f));             // 圈里头：一片黑的底，看不出多深
	return d;
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.30f, 0.10f, 0.95f)), -0.30f, 0.030f, 0.9f, 441}};
static const seam SEAM[] = {{0.05f, 0.012f, 0.014f, 471}, {0.55f, 0.010f, 0.012f, 477}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
