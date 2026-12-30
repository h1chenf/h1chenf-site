// 断了的石槽：一块小石头掏出来的水槽，给羊和鸡喝水的。不大，一抱长，壁很厚；一头是圆的，一头是方的，方的那头槽沿正中有个出水口。
// 冻裂了，从当中错着断开：后头的壁断在右边，前头的壁断在左边，两半的断口咬得上。左半截圆的那头还搁在垫石上，断口杵在地上；
// 右半截滑开半步，断口转过来朝着镜头，看得见里头是空的，光从出水口漏进来。槽里积着泥。
#include "core.hpp"
static const box BOX = {{-0.94f, -0.14f, -0.70f}, {0.94f, 0.70f, 0.72f}};
#ifndef CELL
#define CELL 0.0031f
#endif
#include "erode.hpp"
#define MARKS
#define NICKS 70
#include "rubble.hpp"

enum { TROUGH = 9501 };
static const float LL = 0.50f, HH = 0.212f, WW = 0.285f;                                              // 半长、半高、半宽
static float dee(v3 q, float in) {                                                                    // 从上往下看的样子：左头圆、右头方；in = 往里收多少
	const float R = WW - in, side = q.x < WW - LL ? std::hypot(q.x - (WW - LL), q.z) - R : std::fabs(q.z) - R;
	return smax(side, q.x - LL + in, 0.060f);
}
static float tear(v3 q, v3 u) { return q.x - 0.020f + 0.070f * std::tanh((q.z + 0.02f) * 13.0f) - 0.18f * q.y + broke(u, 0.95f); }      // 断在哪儿：前后错开一拃
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != TROUGH) return d;
	const float up = sat((q.y + HH) / (2 * HH));
	d = std::fmax(d, dee(q, 0.012f + 0.035f * (1.0f - up)) + 0.009f * gn(u * 4.5f, 561) + 0.0060f * chips(u, 0.055f, 564) * step01(HH - 0.02f, HH - 0.08f, q.y));      // 外头没磨平，留着一凿一凿的坑；底下收一点
	const float in = smax(dee(q, 0.168f - 0.020f * up), -HH + 0.140f - q.y, 0.080f) + 0.0040f * chips(u, 0.045f, 562);      // 掏空的那一块：底是圆的
	d = std::fmax(d, -in);
	float dip = 0.0f;                                                                                       // 槽沿让脖子磨凹的地方
	static const float DIP[][3] = {{-0.23f, 0.09f, 0.017f}, {0.20f, 0.08f, 0.021f}};
	for (const float* k : DIP) dip += k[2] * std::exp(-sqr((q.x - k[0]) / k[1]));
	d = smax(d, q.y - HH + dip * step01(-0.10f, 0.08f, q.z) + 0.006f * gn(u * 7.0f, 563), 0.012f);
	if (q.x > LL - 0.23f) d = smax(d, -(std::hypot((q.y - HH + 0.018f) * 0.72f, q.z - 0.02f) - 0.055f - 0.12f * (q.x - LL + 0.08f)), 0.010f);      // 出水口：往外敞着
	const float f = tear(q, u) * s.arc;
	TORN = std::fabs(f);
	return smax(d, f, 0.004f);
}
// 把石头自己身上的一点 a 放到 to 那儿
static void pin(ash& s, v3 a, v3 to) { s.at = to - (s.ax * a.x + s.ay * a.y + s.az * a.z); }
static void lay() {
	crag(V(-0.47f, 0.020f, -0.05f), V(0.155f, 0.095f, 0.245f), {{V(0.12f, 1, 0.04f), 0.088f}, {V(0, -1, 0), 0.09f}, {V(1, 0.12f, 0.05f), 0.145f}, {V(-1, 0.10f, 0.1f), 0.145f}, {V(0.05f, 0.10f, 1), 0.230f}, {V(0, 0.1f, -1), 0.23f}}, 9601, 9.0f);      // 垫石
	auto half = [&](float yaw, float pitch, float roll, float side) -> ash& { ash& s = put(V(0, 0, 0), V(LL, HH, WW), TROUGH, yaw, pitch, roll); s.show = 63; s.mud = 0; s.face = s.flake = 0; s.wear = 0.012f; s.tone = 0.86f; s.grime = 0.45f; s.old = 0.55f; s.arc = side; return s; };
	{ ash& s = half(-6.0f, 8.0f, -9.5f, 1.0f); pin(s, V(-LL + 0.17f, -HH, 0), V(-0.45f, 0.098f, -0.04f)); }
	{ ash& s = half(-40.0f, 8.0f, 9.0f, -1.0f); pin(s, V(LL - 0.05f, -HH, 0), V(0.515f, 0.075f, -0.25f)); }
	{ const ash b = STONES[STONES.size() - 2]; ash s = b; s.kind = 4; s.arc = 0; s.r = V(0.185f, 0.036f, 0.115f); pin(s, V(0.150f, HH - 0.158f, 0), b.at); s.seed = 9611; STONES.push_back(s); }      // 左半截里积的泥
	// 断开时崩下来的
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.40f + 0.75f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.22f + 0.05f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.2f + 0.5f * rnd1(i, seed + 3)), r * (0.50f + 0.25f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 50.0f * (rnd1(i, seed + 6) - 0.5f), 0); } };
	drop(8, -0.12f, 0.20f, 0.22f, 0.50f, 0.075f, 9700);
	drop(4, -0.66f, -0.30f, 0.26f, 0.46f, 0.060f, 9740);
#ifndef UNSETTLED
	#include "settled/ruin_trough.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.4f) return 9.0f;
	static const float M[][5] = {{-0.46f, 0.02f, 0.42f, 0.46f, 0.045f}, {0.02f, 0.06f, 0.46f, 0.44f, 0.060f}, {0.42f, 0.02f, 0.44f, 0.46f, 0.055f}};
	return mound(p, M);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.35f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define OWN_RELIEF
#define OWN_PAINT
#include "masonry_skin.hpp"
static float spout(v3 q) { return std::hypot((q.y - HH + 0.018f) * 0.72f, q.z - 0.02f) - 0.055f - 0.12f * (q.x - LL + 0.08f); }      // 离出水口的槽面多远
static float dips(v3 q) { return std::fmax(std::exp(-sqr((q.x + 0.23f) / 0.13f)), std::exp(-sqr((q.x - 0.20f) / 0.12f))) * step01(-0.06f, 0.06f, q.z); }       // 前头槽沿上，脖子蹭凹的那两处
static float drool(v3 q, v3 p) { return step01(LL - 0.09f, LL - 0.03f, q.x) * step01(0.085f, 0.030f, std::fabs(q.z - 0.02f + 0.03f * gn(V(p.x * 3.0f, p.y * 5.0f, p.z * 3.0f), 597)) + 0.10f * (HH - q.y) * gn(p * 9.0f, 598)); }      // 出水口底下，水老往下淌的那一溜
// 磨亮了几成：水从出水口流了多少年，牲口的脖子在槽沿上蹭了多少年
static float polished(v3 q, v3 p) {
	const float lip = step01(HH - 0.050f, HH - 0.012f, q.y + 0.010f * gn(p * 11.0f, 595)), inner = step01(0.050f, 0.120f, -dee(q, 0.0f));
	const float rim = lip * sat(0.30f + 0.85f * dips(q) + 0.45f * inner + 0.35f * step01(0.0f, 0.4f, q.x) + 0.45f * gn(p * 5.0f, 596));
	const float lead = q.x > LL - 0.26f ? step01(0.026f, 0.006f, std::fabs(spout(q))) * step01(LL - 0.25f, LL - 0.16f, q.x) : 0.0f;
	return sat(std::fmax(rim, std::fmax(lead, 0.55f * drool(q, p))));
}
static float belly(v3 q, v3 p) { return step01(HH - 0.03f, HH - 0.10f, q.y + 0.03f * gn(p * 4.0f, 594)) * step01(-0.055f, -0.030f, dee(q, 0.0f)) * (1.0f - polished(q, p)); }      // 外壁，槽沿往下
static float own_relief(const touch& t, v3 p, v3 n, float d, float r) {
	if (STONES[t.i].seed != TROUGH) return r;
	const v3 q = t.q; const float shine = polished(q, p), raw = belly(q, p) * step01(0.004f, 0.016f, t.cut);
	if (raw > 0.01f) {                                                                                    // 肚子上没磨过：尖凿子啄的坑，深的一片、浅的一片，还有几道凿子拖过去的长痕
		const float rough = step01(-0.30f, 0.30f, gn(p * 5.2f, 591) + 0.35f * gn(p * 13.0f, 592));
		const v3 w = q + V(gn(p * 30.0f, 586), gn(p * 30.0f, 587), gn(p * 30.0f, 588)) * 0.006f; const cell c = worley(w * V(36.0f, 27.0f, 36.0f), 589);
		r += raw * (0.35f + 0.65f * rough) * (0.0095f * (0.35f + 0.65f * rnd(mixh(c.id + 2))) * step01(0.62f, 0.08f, c.f1) + 0.0042f * facets(p, 0.034f, 590));
		const float x = (q.x * 0.55f + q.y * 0.83f + q.z * 0.55f) / 0.041f + 0.5f * gn(p * 4.0f, 599), y = x - std::floor(x);
		r += raw * 0.0060f * rough * step01(0.05f, 0.35f, gn(V(std::floor(x) * 1.7f, q.x * 5.0f - q.y * 4.0f, q.z * 5.0f), 585)) * std::pow(std::fmax(1.0f - std::fabs(y - 0.5f) * 2.6f, 0.0f), 1.2f);
	}
	return mix(r, d + 0.0009f * fbm(p * 14.0f, 3, 584) + 0.0004f * gn(p * 90.0f, 583), 0.86f * shine);
}
static void own_paint(const touch& t, v3 p, v3 n, float cave, float edge, Paint& c) {
	if (STONES[t.i].seed != TROUGH) return;
	const v3 q = t.q; const float shine = polished(q, p), raw = belly(q, p), y = sat((HH - q.y) / (2 * HH));
	// 外壁：槽沿凹的地方老往外溢水，底下挂着几缕黑的；当中有几片是干的、浅的；挨着地的一圈吃了泥水，深
	const float comb = gn(V(p.x * 26.0f, p.y * 2.2f, p.z * 26.0f), 581) + 0.6f * gn(V(p.x * 60.0f, p.y * 4.0f, p.z * 60.0f), 582), seep = raw * step01(0.35f, 0.85f, 0.75f * std::fmax(dips(q + V(0.05f * gn(p * 3.0f, 580), 0, 0)), 0.45f) + 0.38f * comb - 0.30f * y);
	const float pale = raw * step01(0.05f, 0.35f, gn(p * 3.7f, 579) + 0.35f * gn(p * 12.0f, 578)), soak = raw * step01(0.62f, 0.95f, y + 0.16f * gn(p * 6.0f, 577));
	c.alb = c.alb * mix(1.0f, 1.30f, pale) * mix(1.0f, 0.40f, seep) * mix(1.0f, 0.55f, soak);
	c.rough = mix(c.rough, 0.97f, 0.6f * raw * (1.0f - seep)); c.damp = mix(c.damp, 0.80f, 0.7f * std::fmax(seep, soak));
	// 出水口底下结的一层水垢：灰白，一层压一层
	const float crust = drool(q, p) * step01(0.0f, 0.045f, spout(q)) * step01(-0.25f, 0.25f, gn(V(p.x * 22.0f, p.y * 7.0f, p.z * 22.0f), 576) + 0.2f);
	c.alb = mix(c.alb, V(0.60f, 0.60f, 0.56f) * (0.8f + 0.3f * gn(p * 40.0f, 575)) * mix(1.0f, 0.5f, cave), 0.55f * crust);
	// 磨亮的：颜色深一点，挂着一层水
	c.alb = c.alb * mix(1.0f, 0.78f, shine); c.rough = mix(c.rough, 0.26f + 0.10f * gn(p * 30.0f, 574), 0.85f * shine); c.damp = mix(c.damp, 0.85f, 0.7f * shine);
}
