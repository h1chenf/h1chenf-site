// 井圈：一块大石头当中掏空了，里头圆、外头还是原来那几个歪面，有的地方厚有的地方薄。右边裂掉一大牙，掉下来那牙扎在泥里、斜靠着断口。井台铺的乱石板朝右塌进去一角。
// 圈口里头让绳子勒出几道深沟，都挤在后头那一段：打水的人总站在那儿。
// 井口里头是圆的，直径 0.84 米，底下能接 zc_well_shaft；从平时的镜头看进去是黑的。
#include "core.hpp"
static const box BOX = {{-1.42f, -0.14f, -1.24f}, {1.62f, 1.06f, 1.36f}};
#ifndef CELL
#define CELL 0.0045f
#endif
#include "erode.hpp"
#define MARKS
#include "rubble.hpp"

enum { RING = 9101, ARC = 9102 };
static const v3 MID = {-0.12f, 0.0f, 0.0f};
static const float RO = 0.690f, RI = 0.420f, RH = 0.240f;                                             // 外半径（最厚的地方）、里半径、半高
static const float SIDE[][3] = {{4, 0.600f, 0.10f}, {49, 0.560f, 0.20f}, {92, 0.635f, 0.09f}, {131, 0.555f, 0.26f}, {176, 0.625f, 0.14f}, {221, 0.570f, 0.08f}, {268, 0.640f, 0.17f}, {318, 0.565f, 0.12f}};      // 外头那几个面：朝哪边、离正中多远、越往上越往里收多少
static const float ROPE[][3] = {{222.0f, 0.036f, 0.0150f}, {231.0f, 0.058f, 0.0165f}, {243.0f, 0.027f, 0.0130f}, {258.0f, 0.045f, 0.0160f}, {266.0f, 0.022f, 0.0125f}, {204.0f, 0.032f, 0.0145f}, {128.0f, 0.040f, 0.0155f}, {141.0f, 0.024f, 0.0130f}};      // 朝哪边（0 右，90 镜头）、多深、半宽
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != RING && s.seed != ARC) return d;
	const float k = std::sqrt(q.x * q.x + q.z * q.z), a = std::atan2(q.z, q.x) * 57.29578f;
	// 外头：几个歪面，棱钝，面上还有大的凹凸
	float o = -9.0f;
	for (auto& f : SIDE) { const float g = f[0] * 0.01745329f, t = 1.0f / std::sqrt(1.0f + f[2] * f[2]); o = smax(o, (q.x * std::cos(g) + q.z * std::sin(g) + (q.y + 0.10f) * f[2] - f[1]) * t, 0.030f); }
	o += 0.013f * gn(u * V(2.6f, 1.7f, 2.6f), 554) + 0.006f * facets(u, 0.16f, 555);
	d = smax(d, o, 0.010f);
	// 圈口高高低低，左边高、右边低；外沿崩过几大口，里沿磨圆了
	const float top = q.y - RH + 0.030f - 0.050f * q.x + 0.018f * q.z + 0.017f * gn(V(q.x * 2.7f, 0.5f, q.z * 2.7f), 556);
	d = smax(d, top, 0.012f);
	d = smax(d, (o + top) * 0.7071f + 0.016f + 0.080f * step01(0.12f, 0.42f, gn(V(q.x * 4.3f, 0.5f, q.z * 4.3f), 557)) + 0.012f * chips(u, 0.05f, 558), 0.008f);
	d = smax(d, (o + (-q.y - RH)) * 0.7071f + 0.022f + 0.070f * step01(0.15f, 0.42f, gn(V(q.x * 3.7f, 5.5f, q.z * 3.7f), 559)) + 0.012f * chips(u, 0.05f, 560), 0.006f);
	d = smax(d, ((RI + 0.034f - k) + (top + 0.034f)) * 0.7071f, 0.034f);
	if (s.seed == RING) for (auto& r : ROPE) {
		float da = a - r[0]; if (da < -180) da += 360; if (da > 180) da -= 360;
		float side = da * 0.01745329f * k + 0.010f * gn(V(q.y * 7.0f, r[0], 0), 551), up = top + r[1], in = RI + r[1] * 1.1f - k;      // 绳子从圈口翻过来，往里、往上越勒越深
		float groove = std::fmin(std::fmax(std::hypot(side, std::fmin(in, up) < 0 ? std::fmin(in, up) : 0.0f) - r[2], -9.0f), 9.0f);
		d = smax(d, -groove, 0.006f);
	}
	// 凿子一道道斜着打的外壁，下半截还看得见
	if (o > -0.03f && q.y < 0.10f) { float t = std::fabs(std::fmod(std::fabs(a * 0.01745329f * k * 0.8f + q.y * 0.75f + 9.0f + 0.010f * gn(u * 5.0f, 552)), 0.030f) - 0.015f); d += 0.0040f * step01(0.0085f, 0.002f, t) * step01(0.02f, 0.40f, gn(u * 2.1f, 553) + 0.10f - 0.5f * q.y); }
	return d;
}

static void lay() {
	// 井台：乱石板拼的，先立着垒成一面，再放倒
	auto keep = [](float x, float y, float) { float k = std::hypot(x - MID.x, y); return k > 0.47f && k < 0.98f + 0.16f * gn(V(x * 1.7f, y * 1.7f, 0.4f), 21); };
	auto face = [](float, float) { return 0.088f; };
	dry(-1.4f, 1.3f, -1.25f, 1.25f, keep, face, 1.0f, 0.215f, 7103, true);
	shove(0, V(0, 0, 0), 0, -90.0f, 0, V(0, 0, 0));
	for (ash& s : STONES) {
		s.wear = 0.012f; s.show = 63;
		const float x = s.at.x, t = step01(0.42f, 1.05f, x + 0.35f * s.at.z);                              // 右边、朝镜头那一角塌下去
		const float r = rnd1(s.seed, 61) - 0.5f, e = rnd1(s.seed, 62) - 0.5f;
		swing(s, s.at, 0, 7.0f * e * (1 + t) + 6.0f * t, 5.0f * r - 17.0f * t, V(0.03f * t, 0.018f * r - 0.135f * t, 0.02f * t));
	}
	// 井圈：剩大半圈，稍稍往右歪；裂口从右后头转到右前头
	auto half = [](float deg) { float a = deg * 0.01745329f; return V(std::cos(a), 0, std::sin(a)); };
	const float A0 = -66.0f, A1 = 48.0f;                                                                // 掉了的那牙从哪儿到哪儿
	const v3 n0 = norm(half(A0 + 90.0f) + V(0, 0.16f, 0)), n1 = norm(half(A1 - 90.0f) + V(0, -0.10f, 0));
	{ ash& s = put(MID + V(0, 0.080f + RH, 0), V(RO, RH, RO - 0.012f), RING, 0, 1.0f, -2.2f); s.kind = 1; s.bore = RI; s.show = 63; s.mud = 0; s.wear = 0.012f; s.tone = 1.03f; s.old = 0.75f; s.either = true; snap(s, n0, 0.0f, 1.0f); snap(s, n1, 0.0f, 1.0f); }
	// 掉下来的那牙：立着扎进泥里，斜靠在断口上
	{ ash& s = put(V(0, 0, 0), V(RO, RH, RO - 0.012f), ARC); s.kind = 1; s.bore = RI; s.show = 63; s.mud = 0; s.wear = 0.012f; s.tone = 1.03f; s.old = 0.75f; snap(s, -n0, 0.0f, -1.0f); snap(s, -n1, 0.0f, -1.0f);
	  // 自己的上下（圈的轴）转成朝镜头，牙的正中朝右上
	  const float mid = 0.5f * (A0 + A1), lean = 41.0f;
	  ash f; aim(f, 0, 0, 0);
	  v3 X = half(0), out = norm(V(std::cos(lean * 0.01745329f), std::sin(lean * 0.01745329f), 0.0f)), axis = norm(V(-0.10f, 0.16f, 1.0f)); out = norm(out - axis * dot(out, axis)); v3 side = cross(axis, out); (void)X; (void)f;
	  const float c = std::cos(mid * 0.01745329f), t = std::sin(mid * 0.01745329f);                      // 自己的 (c, 0, t) 要转到 out，自己的 y 转到 axis
	  s.ay = axis; v3 w = cross(axis, out); s.ax = out * c + w * t * 1.0f; s.az = out * t - w * c * 1.0f; (void)side;
	  s.at = V(0.235f, 0.062f, 0.215f); }
#ifndef UNSETTLED
	#include "settled/ruin_well.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.60f) return 9.0f;
	static const float M[][5] = {{-0.20f, 0.0f, 1.16f, 1.10f, 0.052f}, {0.62f, 0.30f, 0.76f, 0.76f, 0.020f}, {0.95f, 0.10f, 0.50f, 0.60f, 0.030f}};
	float d = mound(p, M), k = std::hypot(p.x - MID.x, p.z);
	if (k < 0.60f) d = std::fmin(std::fmax(d, 0.50f - k), std::fmax(p.y - 0.055f, k - 0.50f));             // 圈里头：一片黑的底，看不出多深
	return d;
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.30f, 0.10f, 0.95f)), -0.30f, 0.030f, 0.9f, 441}};
static const seam SEAM[] = {{0.05f, 0.012f, 0.014f, 471}, {0.55f, 0.010f, 0.012f, 477}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
