// 撑着的墙：扁石片垒的一堵墙，右头的墙脚陷下去了，从上到下裂开一道，右半截整个往右栽。
// 有人拿木头顶住了它：一块厚板贴着墙头，一根圆木斜着撑上去，脚蹬着一块石板，石板后头钉了桩。底下那根后来折了，人没再回来，墙还在往那边歪。
// 裂口上头看得见天。左头一层层塌成台阶，能跟别的墙接。
#include "core.hpp"
static const box BOX = {{-2.74f, -0.14f, -1.10f}, {2.82f, 2.56f, 1.14f}};
#ifndef CELL
#define CELL 0.0065f
#endif
#include "erode.hpp"
#define WOODY
#include "rubble.hpp"

static const float YAW = 15.0f, LEAN = -7.5f, END = 0.62f;                                             // 整个转多少度；右半截歪多少度；墙头在哪儿
static const v3 AT = {-0.10f, 0.0f, 0.02f};
static float half(float y) { return 0.300f - 0.050f * sat(y / 2.2f); }
static float topline(float x) { return 2.26f + 0.80f * std::fmin(x + 0.48f, 0.0f) + 0.07f * gn(V(x * 2.3f, 0.3f, 0.2f), 11); }
static float rent(float y) { return 0.20f - 0.40f * y + 0.05f * gn(V(0.5f, y * 3.1f, 0.5f), 12); }       // 裂口在这个高度走到哪个 x
static float fill(float x) { return std::fmin(topline(x) - 0.22f - 0.24f * sat((-0.38f - x) / 0.12f), 1.5f * (x + 2.16f)); }      // 左半截的泥压在石头下头，别冒尖
static v3 go(v3 v) { return roty(v, -YAW * 0.01745329f) + AT; }                                         // 从墙自己的方向转到摆好的方向
static v3 leant(v3 v) { const float a = LEAN * 0.01745329f, c = std::cos(a), s = std::sin(a); const v3 e = v - V(END, 0, 0); return V(END + c * e.x - s * e.y, s * e.x + c * e.y - 0.03f, e.z); }      // 跟着右半截一起歪

static void lay() {
	auto keep = [](float x, float y, float h) { return y + 0.25f * h < topline(x) && x > -2.12f && x < END - 0.24f && !(x < -0.38f && y > 1.80f); };
	auto front = [](float, float y) { return half(y); };
	auto back = [](float, float y) { return -half(y); };
	std::vector<cellstone> F = dry(-2.15f, END, 0.0f, 2.25f, keep, front, 1.0f, 0.178f, 7103, true, 2.35f), B = dry(-2.15f, END, 0.0f, 2.25f, keep, back, -1.0f, 0.165f, 7219, false, 2.35f);      // 前面这一面厚的薄的上下混着来
	// 石片是一锤一锤敲断的，两头是齐茬：四成的敲掉一头，斜着断；不敲的话两头都是圆的，像摞饼
	for (ash& s : STONES) if (s.kind == 3 && s.r.x > 0.10f && rnd1(s.seed, 7121) < 0.42f) { const float e = rnd1(s.seed, 7122) < 0.5f ? -1.0f : 1.0f; s.rough = 0.45f; s.old = 0.8f; snap(s, V(e, 0.30f * (rnd1(s.seed, 7123) - 0.5f), 0.45f * (rnd1(s.seed, 7124) - 0.5f)), s.r.x * (0.66f + 0.22f * rnd1(s.seed, 7125))); }
	pins(F, keep, front, 1.0f, 0.08f, 710); pins(B, keep, back, -1.0f, 0.06f, 720);
	hearting(-1.7f, -0.62f, 0.9f, 1.75f, 0, 0.16f, 22, 7300, 0.075f); hearting(0.0f, 0.36f, 0.9f, 1.95f, 0, 0.16f, 14, 7340, 0.075f);
	// 墙头：一层长一层短的大石片，前后穿透，压着两面
	float y = -0.02f;
	for (int k = 0; k < 14 && y < 2.12f; k++) {
		const float h = (0.105f + 0.085f * rnd1(k, 7401)) * (k < 3 ? 1.35f : 1.0f), w = (k & 1 ? 0.40f : 0.68f) + 0.10f * (rnd1(k, 7402) - 0.5f), t = half(y) + 0.012f;
		const v3 r = V(w * 0.5f, h * 0.5f + 0.004f, t);
		crag(V(END - r.x + 0.030f * (rnd1(k, 7403) - 0.5f), y + h * 0.5f, 0.02f * (rnd1(k, 7404) - 0.5f)), r, {{V(0.05f * (rnd1(k, 7405) - 0.5f), 1, 0.04f), r.y * 0.97f}, {V(0.03f, -1, 0.0f), r.y * 0.97f}, {V(1, 0.06f, 0.10f * (rnd1(k, 7406) - 0.5f)), r.x * 0.97f}, {V(-1, 0.05f, 0.05f), r.x * 0.96f}, {V(0.05f, 0.05f, 1), r.z * 0.97f}, {V(0.05f, 0.05f, -1), r.z * 0.97f}},
			7410 + k, 4.0f * (rnd1(k, 7407) - 0.5f), 2.0f * (rnd1(k, 7408) - 0.5f), 2.4f * (rnd1(k, 7409) - 0.5f)).wear = 0.012f;
		y += h + 0.002f;
	}
	rift(0, [](float yy, float) { return rent(yy); }, V(END, 0, 0), LEAN, V(0, -0.03f, 0));
	// 顶上松的、左头没咬住的、裂口边上悬着的，放开让它自己掉
	for (ash& s : STONES) {
		if (s.kind != 3 || s.at.y < 0.05f || (s.seed >= 7410 && s.seed < 7422)) continue;
		const float end = s.at.x + 2.12f;
		const bool hung = s.at.y > 0.75f && std::fabs(s.at.x - 0.13f * s.at.y - rent(s.at.y)) < 0.20f && s.r.x < 0.13f;                  // 裂口里悬着的小块
		if (hung || s.at.y > topline(s.at.x) - 0.12f || end < 0.18f + 0.12f * rnd1(s.seed, 48)) { freed(s); s.kick = V(hung ? 0.0f : -0.10f * rnd1(s.seed, 51), 0, hung ? 0.7f : 0.5f * (rnd1(s.seed, 52) - 0.40f)); }
	}
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.42f + 0.75f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.40f + 0.09f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.35f + 0.5f * rnd1(i, seed + 3)), r * (0.42f + 0.20f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 40.0f * (rnd1(i, seed + 6) - 0.5f), 0); } };
	drop(15, -2.05f, -1.25f, 0.02f, 0.62f, 0.165f, 7500);
	drop(9, -2.25f, -1.95f, -0.25f, 0.25f, 0.150f, 7560);
	drop(7, -0.75f, 0.10f, 0.45f, 0.72f, 0.150f, 7540);
	{ ash& s = flag(V(1.30f, 0.80f, 0.46f), 0.30f, 0.21f, 0.105f, 7601, 25.0f, 14.0f, -20.0f); freed(s); }      // 墙头顶上掉下来的一块
	falling(V(1.02f, 0.45f, 0.40f), V(0.12f, 0.06f, 0.10f), 7602, 40.0f);
	for (float x = -1.95f; x < 0.0f; x += 0.36f) guard(V(x, -0.2f, -0.11f), V(x + 0.36f, std::fmin(fill(x), fill(x + 0.36f)) - 0.05f, 0.11f));
	// 圆木脚底下蹬的石板，半截埋着
	flag(V(2.26f, 0.015f, 0.16f), 0.27f, 0.22f, 0.095f, 7611, 8.0f, 0.0f, 34.0f);
	flag(V(1.86f, -0.01f, -0.24f), 0.21f, 0.17f, 0.080f, 7612, -14.0f, 0.0f, 30.0f);
	for (ash& s : STONES) swing(s, V(0, 0, 0), YAW, 0, 0, AT);
	for (ash& s : STONES) if (s.seed == 26079 || s.seed == 19216) s.at.y -= 9.0f;      // 裂口边上探出去一大截的那片、墙头左边单搭着的那片，从正面看都像悬在天上，不要了
#ifndef UNSETTLED
	#include "settled/ruin_prop.inc"
	STONES[52].at.y -= 9.0f; STONES[144].at.y -= 9.0f;      // 本来搭在它上头的两小块，也跟着不要
#endif
}
static float soil(v3 p) {
	if (p.y > 2.2f) return 9.0f;
	const v3 q = roty(p - AT, YAW * 0.01745329f);
	static const float M[][5] = {{-1.65f, 0.20f, 0.80f, 0.60f, 0.095f}, {-0.50f, 0.05f, 0.90f, 0.60f, 0.070f}, {0.55f, 0.02f, 0.62f, 0.58f, 0.055f}, {2.12f, 0.05f, 0.62f, 0.52f, 0.085f}, {1.35f, 0.10f, 0.60f, 0.50f, 0.030f}};
	float d = mound(q, M), w = 0.030f * gn(p * 3.7f, 66) + 0.012f * gn(p * 11.0f, 67);
	if (q.x < 0.6f && q.x > -2.2f) d = smin(d, smax(smax(smax((std::fabs(q.z) - 0.145f + 0.02f * p.y + w) * 0.95f, (p.y - fill(q.x) + 2.0f * w) * 0.55f, 0.05f), (q.x - rent(q.y) + 0.09f + w) * 0.85f, 0.04f), (-1.47f - q.x + 0.10f * gn(V(0.3f, p.y * 5.0f, p.z * 5.0f), 69) + w) * 0.8f, 0.05f), 0.06f);      // 左头收在石头里：露在外头就是一片切齐的黑斜坡
	const float a = -LEAN * 0.01745329f, c = std::cos(a), s = std::sin(a);
	const v3 e = q - V(END, -0.03f, 0), u = V(END + c * e.x - s * e.y, s * e.x + c * e.y, e.z);                  // 右半截里头的，跟着它一起歪
	d = smin(d, smax(smax((std::fabs(u.z) - 0.150f + 0.02f * u.y + w) * 0.95f, u.y - topline(u.x) + 0.24f + w, 0.05f), std::fmax((rent(u.y) + 0.10f - u.x + w) * 0.85f, u.x - END + 0.22f), 0.04f), 0.05f);
	return d;
}

// ---------------- 木头 ----------------
#define ROUND
static const float PITH[2] = {0.006f, -0.004f};
static const float RINGW = 0.016f, RELIEF = 0.0042f;
static const knot KNOT[] = {{0.62f, 60.0f, 0.020f}, {1.48f, 200.0f, 0.022f}, {5.40f, 130.0f, 0.018f}, {10.55f, 20.0f, 0.020f}, {10.92f, 160.0f, 0.016f}};
static const split SPLIT[] = {
	{ 80.0f, 0.10f, 1.35f, 0.0085f, 0.050f, 1}, {215.0f, 0.70f, 2.05f, 0.0075f, 0.045f, 2}, {-30.0f, 1.10f, 1.90f, 0.0060f, 0.040f, 3},
	{ 95.0f, 5.05f, 5.75f, 0.0090f, 0.045f, 4}, {250.0f, 5.20f, 5.72f, 0.0070f, 0.04f, 5}, {75.0f, 8.05f, 8.80f, 0.0080f, 0.045f, 6}, {88.0f, 10.15f, 11.20f, 0.0065f, 0.030f, 7}, {268.0f, 10.40f, 11.30f, 0.0060f, 0.028f, 8},
};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = [] {
		const v3 foot = {2.27f, 0.045f, 0.16f}, head = leant(V(END + 0.115f, 1.60f, 0.03f)), out = leant(V(END + 1.0f, 1.0f, 0)) - leant(V(END, 1.0f, 0));      // out = 墙头朝哪边
		std::vector<pole> k = {
			{foot, head, 0.084f, 0.066f, 0, 0.0f, 0, 11, true, norm(V(0.66f, -0.75f, 0)), -out, 0.035f},                                                      // 还顶着的那根
			{V(1.88f, 0.010f, -0.24f), V(1.36f, 0.545f, -0.16f), 0.066f, 0.062f, 0, 5.0f, 1, 13, true, norm(V(0.6f, -0.8f, 0)), {}, 0.0f},                  // 折了的那根，脚还立着
			{V(1.62f, 0.075f, 0.62f), V(0.93f, 0.050f, 0.30f), 0.060f, 0.052f, 0, 8.0f, 2, 15, true, {}, norm(V(-0.8f, 0.3f, 0)), 0.012f},                    // 上半截掉在地上
			{leant(V(END + 0.050f, 0.66f, 0.03f)), leant(V(END + 0.045f, 1.98f, 0.05f)), 0.115f, 0.030f, 90.0f, 10.0f, 0, 17, false, {}, {}, 0.012f},       // 贴着墙头的厚板
			{leant(V(END + 0.125f, 1.700f, 0.03f)), leant(V(END + 0.125f, 1.885f, 0.03f)), 0.070f, 0.046f, 90.0f, 14.0f, 0, 19, false, {}, {}, 0.0f},        // 钉在板上的木块，顶住圆木的头
			{V(2.56f, -0.10f, 0.12f), V(2.49f, 0.265f, 0.13f), 0.034f, 0.030f, 0, 16.0f, 0, 21, true, {}, norm(V(0.2f, 1.0f, 0.1f)), 0.0f},                    // 石板后头的桩
		};
		for (pole& e : k) { e.a = go(e.a); e.b = go(e.b); e.na = roty(e.na, -YAW * 0.01745329f); e.nb = roty(e.nb, -YAW * 0.01745329f); }
		return k;
	}();
	return P;
}
static float damp_at(v3 p, const tim&) { return std::fmax(step01(0.20f, 0.0f, p.y + 0.04f * gn(p * 5.0f, 41)), 0.30f); }
#include "timber.hpp"
static float woodwork(v3 p) {
	if (p.x < 0.35f) return 0.2f;
	tim q; float d; which(p, &q, &d);
	if (d > 0.05f) return d;
	return cracks(d + 0.0055f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.55f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
