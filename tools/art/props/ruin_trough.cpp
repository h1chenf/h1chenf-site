// 断了的石槽：一条长石头掏出来的，两米长，接泉水给牲口喝的。一头是圆的；一头是方的，方的那头槽沿上有个豁口，水从这儿往外溢了多少年，把豁口磨下去一拃深，磨成一道圆弧。
// 冻裂了，从当中断开，断口拉开一步远。两头还搁在垫石上，断的那头都塌到地上，远看是一个拉开的“V”。左半截前头那面壁崩掉一块，看得见里头积的泥，崩下来的那块就掉在当中。
// 右半截往前栽倒，槽肚子朝着人：里头让水磨圆了的底、一道一道的老水线都看得见，磨下去的豁口里透着光。
// 影子：两截都要长，一截是口朝上的、一截是翻过来的，当中空着。短了就是两只罐子，方了像一台旧电视机，平平地搁在两块石头上又像棺材。
#include "core.hpp"
static const box BOX = {{-1.62f, -0.14f, -0.86f}, {1.34f, 1.10f, 0.94f}};
#ifndef CELL
#define CELL 0.0031f
#endif
#include "erode.hpp"
#define MARKS
#define NICKS 90
#include "rubble.hpp"

enum { TROUGH = 9501 };
static const float LL = 1.05f, HH = 0.210f, WW = 0.285f;                                              // 半长、半高、半宽
static float dee(v3 q, float in) {                                                                    // 从上往下看的样子：左头圆、右头方；in = 往里收多少
	const float R = WW - in, side = q.x < WW - LL ? std::hypot(q.x - (WW - LL), q.z) - R : std::fabs(q.z) - R;
	return smax(side, q.x - LL + in, 0.060f);
}
static float tear(v3 q, v3 u) { return q.x - 0.030f + 0.085f * std::tanh((q.z + 0.03f) * 10.0f) - 0.20f * q.y + broke(u, 0.95f); }      // 断在哪儿：前后错开一拃
static float bite(v3 q, v3 u) { return 0.737f * (q.x + 0.42f) + 0.675f * (q.y - HH) + broke(u + V(7.3f, 0, 2.1f), 0.75f); }             // 左半截前头那面壁上崩掉的一块
static float notch(v3 q) { return std::hypot(std::fmax(HH - 0.120f - q.y, 0.0f), q.z - 0.02f) - 0.054f - 0.16f * std::fmax(q.x - LL + 0.10f, 0.0f) - 0.10f * std::fmax(LL - 0.11f - q.x, 0.0f) - 0.10f * sqr(std::fmax(q.y - HH + 0.10f, 0.0f) / 0.10f); }      // 离豁口的面多远：磨下去一拃，里外都往外敞
static float round_end(v3 q, float in) {                                                             // 掏空的那一块从上往下看：两头都是圆的，右头圆得少一点
	const float w = WW - in, r = 0.72f * w, x0 = LL - in - r, side = q.x < WW - LL ? std::hypot(q.x - (WW - LL), q.z) - w : std::fabs(q.z) - w;
	return q.x < x0 ? side : std::hypot(std::fmax(q.x - x0, 0.0f), std::fmax(std::fabs(q.z) - (w - r), 0.0f)) - r;
}
static float inside(v3 q) { return smax(round_end(q, 0.130f - 0.014f * sat((q.y + HH) / (2 * HH))), -HH + 0.102f - q.y, 0.170f); }             // 掏空的那一块：底让水磨成圆的
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed == 9601 || s.seed == 9602) return d + 0.016f * facets(u, 0.18f, 588) + 0.007f * chips(u, 0.065f, 589);      // 垫石：大断面，没修过
	if (s.seed != TROUGH) return d;
	const float up = sat((q.y + HH) / (2 * HH));
	d = std::fmax(d, dee(q, 0.012f + 0.032f * (1.0f - up)) + 0.011f * gn(u * 3.6f, 561) + 0.0070f * chips(u, 0.060f, 564) * step01(HH - 0.02f, HH - 0.08f, q.y));      // 外头没磨平，留着一凿一凿的坑；底下收一点
	d = std::fmax(d, -(inside(q) + 0.0050f * gn(u * 5.0f, 562)));
	float dip = 0.0f;                                                                                       // 槽沿让脖子磨凹的地方
	static const float DIP[][3] = {{-0.64f, 0.12f, 0.022f}, {0.46f, 0.14f, 0.028f}};
	for (const float* k : DIP) dip += k[2] * std::exp(-sqr((q.x - k[0]) / k[1]));
	d = smax(d, q.y - HH + dip * step01(-0.10f, 0.08f, q.z) + 0.007f * gn(u * 6.0f, 563), 0.014f);
	if (q.x > LL - 0.30f) d = smax(d, -notch(q), 0.012f);
	const float f = tear(q, u), g = bite(q, u), fore = q.z - 0.04f;
	if (s.arc > 1.5f) { TORN = std::fmin(std::fabs(f), std::fabs(g)); return smax(smax(d, f, 0.004f), std::fmax(-g, -fore), 0.004f); }      // 崩下来的那块
	if (s.arc > 0.0f) { TORN = fore > 0 ? std::fmin(std::fabs(f), std::fabs(g)) : std::fabs(f); return smax(smax(d, f, 0.004f), std::fmin(g, fore), 0.004f); }
	TORN = std::fabs(f);
	return smax(d, -f, 0.004f);
}
// 把石头自己身上的一点 a 放到 to 那儿
static void pin(ash& s, v3 a, v3 to) { s.at = to - (s.ax * a.x + s.ay * a.y + s.az * a.z); }
static void lay() {
	crag(V(-1.12f, 0.076f, -0.07f), V(0.205f, 0.150f, 0.270f), {{V(-0.27f, 1, 0.05f), 0.122f}, {V(0, -1, 0), 0.15f}, {V(1, 0.14f, 0.05f), 0.180f}, {V(-1, 0.16f, 0.1f), 0.190f}, {V(0.05f, 0.12f, 1), 0.255f}, {V(0, 0.1f, -1), 0.25f}, {V(-0.7f, 0.1f, 0.7f), 0.225f}}, 9601, 14.0f);      // 左边那块垫石
	crag(V(0.90f, 0.092f, -0.31f), V(0.225f, 0.160f, 0.235f), {{V(-0.24f, 1, 0.10f), 0.124f}, {V(0, -1, 0), 0.15f}, {V(1, 0.22f, 0.1f), 0.195f}, {V(-1, 0.10f, 0.05f), 0.205f}, {V(0.10f, 0.12f, 1), 0.215f}, {V(0, 0.1f, -1), 0.21f}, {V(0.7f, 0.2f, 0.7f), 0.225f}}, 9602, -16.0f);      // 右边那块垫石
	auto part = [&](float yaw, float pitch, float roll, float side) -> ash& { ash& s = put(V(0, 0, 0), V(1.05f, 0.210f, 0.285f), TROUGH, yaw, pitch, roll); s.show = 63; s.mud = 0; s.face = s.flake = 0; s.wear = 0.012f; s.tone = 0.86f; s.grime = 0.45f; s.old = 0.55f; s.arc = side; return s; };
	{ ash& s = part(16.0f, 6.0f, -13.5f, 1.0f); pin(s, V(-0.74f, -0.210f, 0), V(-1.12f, 0.186f, -0.06f)); }                       // 左半截
	{ const ash b = STONES[STONES.size() - 1]; ash s = b; s.kind = 4; s.arc = 0; s.r = V(0.330f, 0.044f, 0.135f); pin(s, V(0.300f, 0.210f - 0.122f, 0), b.at); s.seed = 9611; STONES.push_back(s); }      // 左半截里积的泥
	{ ash& s = part(-30.0f, 57.0f, 0.0f, -1.0f); swing(s, s.at, 0, 0, 15.0f, V(0, 0, 0)); pin(s, V(-0.05f, -0.210f, 0.250f), V(0.080f, -0.035f, 0.120f)); }      // 右半截：往前栽倒，槽肚子朝着人
#ifdef UNSETTLED
	guard(V(-0.36f, -0.05f, 0.36f), V(0.02f, 0.10f, 0.64f));
#else
	{ ash& s = part(-52.0f, 83.0f, 0.0f, 2.0f); swing(s, s.at, 0, 0, -9.0f, V(0, 0, 0)); pin(s, V(-0.17f, 0.080f, 0.205f), V(-0.190f, 0.056f, 0.500f)); }      // 当中崩下来的一块，里头那面朝上
#endif
	// 断开时崩下来的
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) {                       // 扁的、带尖角的，别滚圆
		for (int i = 0; i < n; i++) {
			const int sd = seed + 10 + i; const float r = big * (0.40f + 0.75f * sqr(rnd1(i, seed))), a = 6.28f * rnd1(sd, 11); std::vector<plane> h = {{V(0.3f * (rnd1(sd, 12) - 0.5f), 1, 0.25f * (rnd1(sd, 13) - 0.5f)), r * 0.44f}, {V(0.2f, -1, 0.1f), r * 0.38f}};
			for (int k = 0; k < 4; k++) h.push_back({V(std::cos(a + 1.57f * k + 0.7f * rnd1(k, sd)), 0.5f * (rnd1(k, sd + 1) - 0.4f), std::sin(a + 1.57f * k + 0.7f * rnd1(k, sd))), r * (0.60f + 0.45f * rnd1(k, sd + 2))});
			freed(crag(V(mix(x0, x1, rnd1(i, seed + 1)), 0.24f + 0.05f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * 1.5f, r * 0.7f, r * 1.1f), h, sd, 360.0f * rnd1(i, seed + 5), 50.0f * (rnd1(i, seed + 6) - 0.5f), 0)).wear = 0.004f;
		}
	};
	drop(9, -0.36f, 0.06f, 0.16f, 0.46f, 0.080f, 9700);
	drop(4, 0.24f, 0.80f, 0.40f, 0.60f, 0.055f, 9740);
	drop(3, -1.16f, -0.70f, 0.34f, 0.50f, 0.066f, 9780);
#ifndef UNSETTLED
	#include "settled/ruin_trough.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.4f) return 9.0f;
	static const float M[][5] = {{-1.12f, 0.00f, 0.44f, 0.48f, 0.026f}, {-0.34f, 0.20f, 0.46f, 0.46f, 0.050f}, {0.14f, 0.14f, 0.40f, 0.46f, 0.060f}, {0.92f, -0.28f, 0.42f, 0.46f, 0.030f}};
	return mound(p, M);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.35f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define OWN_RELIEF
#define OWN_PAINT
#include "masonry_skin.hpp"
static float dips(v3 q) { return std::fmax(std::exp(-sqr((q.x + 0.64f) / 0.16f)), std::exp(-sqr((q.x - 0.46f) / 0.18f))) * step01(-0.06f, 0.06f, q.z); }       // 前头槽沿上，脖子蹭凹的那两处
static float drool(v3 q, v3 p) { return step01(LL - 0.09f, LL - 0.03f, q.x) * step01(0.100f, 0.036f, std::fabs(q.z - 0.02f + 0.03f * gn(V(p.x * 3.0f, p.y * 5.0f, p.z * 3.0f), 597)) + 0.10f * (HH - q.y) * gn(p * 9.0f, 598)); }      // 豁口底下，水老往下淌的那一溜
static float hollow(v3 q) { return step01(0.030f, 0.006f, inside(q)); }                                   // 槽肚子里头
// 磨亮了几成：水从出水口流了多少年，牲口的脖子在槽沿上蹭了多少年
static float polished(v3 q, v3 p) {
	const float lip = step01(HH - 0.050f, HH - 0.012f, q.y + 0.010f * gn(p * 11.0f, 595)), inner = step01(0.050f, 0.120f, -dee(q, 0.0f));
	const float rim = lip * sat(0.30f + 0.85f * dips(q) + 0.45f * inner + 0.35f * step01(0.0f, 0.4f, q.x) + 0.45f * gn(p * 5.0f, 596));
	const float lead = q.x > LL - 0.32f ? step01(0.030f, 0.006f, std::fabs(notch(q))) * step01(LL - 0.30f, LL - 0.18f, q.x) : 0.0f, wet = hollow(q) * step01(0.070f, 0.010f, q.y + 0.012f * gn(p * 6.0f, 573));
	return sat(std::fmax(rim, std::fmax(std::fmax(lead, 0.62f * wet), 0.55f * drool(q, p))));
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
	// 槽肚子里：水面老在这个高低，豁口磨下去一点，水面就跟着低一点，留下一道一道灰白的老水线；水线底下一层干了的青苔，黑的
	const float in = hollow(q) * step01(0.010f, 0.024f, TORN);
	if (in > 0.01f) {
		const float h = q.y + 0.007f * gn(p * 5.0f, 571) + 0.0025f * gn(p * 22.0f, 572); float line = 0.0f;
		static const float WL[][3] = {{0.142f, 0.0070f, 0.55f}, {0.108f, 0.0055f, 0.70f}, {0.080f, 0.0095f, 0.90f}, {0.042f, 0.0150f, 1.00f}, {-0.016f, 0.0065f, 0.50f}};
		for (const float* k : WL) line = std::fmax(line, k[2] * step01(k[1] * 1.5f, k[1] * 0.5f, std::fabs(h - k[0])) * (0.55f + 0.45f * step01(-0.35f, 0.25f, gn(p * 11.0f + V(0, k[0] * 90.0f, 0), 570))));
		const float slime = step01(0.052f, 0.030f, h) * (0.72f + 0.28f * step01(-0.3f, 0.3f, gn(p * 7.0f, 569)));
		c.alb = c.alb * mix(1.0f, 0.30f, in * slime);
		c.alb = mix(c.alb, V(0.60f, 0.60f, 0.56f) * (0.82f + 0.25f * gn(p * 45.0f, 568)), 0.86f * in * line);
		c.alb = c.alb * mix(1.0f, 1.18f, in * step01(0.060f, 0.100f, h)); c.rough = mix(c.rough, 0.90f, 0.6f * in * line); c.damp *= 1.0f - 0.6f * in * line;
	}
	// 豁口底下结的一层水垢：灰白，一层压一层
	const float crust = drool(q, p) * step01(0.0f, 0.045f, notch(q)) * step01(-0.25f, 0.25f, gn(V(p.x * 22.0f, p.y * 7.0f, p.z * 22.0f), 576) + 0.2f);
	c.alb = mix(c.alb, V(0.60f, 0.60f, 0.56f) * (0.8f + 0.3f * gn(p * 40.0f, 575)) * mix(1.0f, 0.5f, cave), 0.55f * crust);
	// 磨亮的：颜色深一点，挂着一层水
	c.alb = c.alb * mix(1.0f, 0.78f, shine); c.rough = mix(c.rough, 0.26f + 0.10f * gn(p * 30.0f, 574), 0.85f * shine); c.damp = mix(c.damp, 0.85f, 0.7f * shine);
}
