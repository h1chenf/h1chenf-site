// 滑开的小磨：一块平顶的大石头上搁着一副手推磨，磨盘就两片。底下的土软了，大石头往右歪，上片滑下来，斜靠在石头边上，磨手还插在上头。
// 下片还在原处，朝天的磨面一道道槽，当中一根削尖的木芯。上片的正面朝右朝天，正好迎着光；喂粮食的眼往里收成一个漏斗。
#include "core.hpp"
static const box BOX = {{-0.92f, -0.14f, -0.70f}, {1.10f, 0.92f, 0.72f}};
#ifndef CELL
#define CELL 0.0036f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define NICKS 90
#define NICK_AT(s, q) step01(0.10f, 0.15f, std::hypot((q).x, (q).z))
#include "rubble.hpp"

enum { UPPER = 9401, LOWER = 9402, BOULDER = 9410 };
static const float TIP = -9.0f;                                                                        // 大石头往右歪多少
static const float UR = 0.285f, UH = 0.066f, LR = 0.300f, LH = 0.072f;                                // 上片、下片的半径和半厚
static float furrows(v3 q, v3 u, float R, int s) {                                                       // 磨面：分成八瓣，每瓣几道平行的斜槽，磨得半平了
	const float k = std::hypot(q.x, q.z), a = std::atan2(q.z, q.x) / 6.2831853f * 8.0f, w = (std::floor(a) + 0.5f) / 8.0f * 6.2831853f + 0.42f;
	const float side = -q.x * std::sin(w) + q.z * std::cos(w) + 0.003f * gn(u * 9.0f, s), f = std::fabs(side / 0.050f - std::floor(side / 0.050f + 0.5f)) * 0.050f;
	return 0.0062f * step01(0.0100f, 0.0030f, f) * step01(0.07f, 0.10f, k) * step01(R - 0.012f, R - 0.035f, k) * step01(-0.30f, 0.20f, gn(u * 4.1f, s + 1));
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed == BOULDER) {                                                                               // 大石头：一层一层的，软的那两道让水掏进去，上头一层探出来一道檐；左前角连着上两层崩掉了，剩底下一层当台阶
		const float t = q.x * std::sin(-TIP * 0.01745329f) + q.y * std::cos(TIP * 0.01745329f) + 0.012f * gn(u * 2.6f, 561) + 0.004f * gn(u * 9.0f, 562);
		const float side = step01(0.10f, 0.20f, std::hypot(q.x / 0.46f, q.z / 0.38f) - 0.62f);
		auto lick = [&](float at, float thick, float deep, float mid) { const float y = (t - at) / thick; return deep * step01(0.34f, 0.10f, std::fabs(q.x - mid) + 0.10f * gn(u * 4.0f, 563)) * (y > 0.0f ? step01(0.22f, 0.0f, y) : step01(-1.0f, -0.10f, y)); };      // 上沿利、下沿缓
		d += side * (lick(0.092f, 0.070f, 0.050f, -0.10f) + lick(-0.055f, 0.055f, 0.036f, 0.26f));
		const float torn = dot(q, norm(V(-0.70f, 0.10f, 0.70f))) - 0.335f + 0.055f * facets(u, 0.21f, 566) + 0.010f * facets(u, 0.085f, 567) + 0.006f * chips(u, 0.050f, 568);
		d = std::fmax(d, std::fmin(torn, t + 0.066f + 0.010f * facets(u, 0.10f, 569)));
		d += 0.020f * facets(u, 0.24f, 570) * step01(0.24f, 0.15f, t) + 0.0065f * chips(u, 0.085f, 572) * step01(0.24f, 0.19f, t);      // 四边没人凿过；朝天那面凿平了，留着
	}
	const float k = std::hypot(q.x, q.z);
	if (s.seed == LOWER || s.seed == UPPER) d = std::fmax(d, k - s.r.x + 0.010f + 0.014f * gn(V(q.x / k * 1.6f, 0.5f, q.z / k * 1.6f + s.seed), 577) + 0.0045f * chips(u, 0.045f, 578));      // 手凿的圆，不是车出来的
	if (s.seed == LOWER && q.y > 0) {
		d = std::fmax(d, q.y - s.r.y + 0.030f * k / LR - 0.004f + furrows(q, u, LR, 571));               // 磨面当中高、边上低
	}
	if (s.seed == UPPER) {
		if (q.y > 0) {
			d = smax(d, -(k - 0.040f - 0.72f * std::fmax(q.y - s.r.y + 0.052f, 0.0f)), 0.006f);              // 漏斗
			d = smax(d, q.y - s.r.y + 0.018f * step01(UR * 0.80f, UR, k) + 0.004f * gn(u * 7.0f, 573), 0.012f);      // 边上塌下去一点，手推得滑了
			const float ring = std::fmax(std::fabs(k - 0.112f) - 0.018f, std::fmax(q.y - s.r.y - 0.017f * step01(-0.55f, 0.35f, gn(V(q.x / k * 1.4f, 0.5f, q.z / k * 1.4f), 579)), s.r.y - 0.03f - q.y));
			d = smin(d, ring + 0.0030f * chips(u, 0.030f, 580), 0.012f);                                     // 漏斗口外头留着一圈高沿，磨秃了，断一截续一截
			d = std::fmax(d, -std::fmax(std::hypot(q.x + 0.202f, q.z - 0.02f) - 0.021f, s.r.y - 0.055f - q.y));      // 插磨手的眼
		} else d = std::fmax(d, -q.y - s.r.y + furrows(q, u, UR, 575));
	}
	return d;
}
static const v3 TOP = {-0.26f, 0.425f, -0.02f};                                                       // 大石头的平顶：正中在哪儿
static void lay() {
	crag(V(-0.24f, 0.185f, -0.03f), V(0.50f, 0.27f, 0.40f), {{V(std::sin(-TIP * 0.01745329f), std::cos(TIP * 0.01745329f), 0.05f), 0.245f}, {V(0, -1, 0), 0.26f}, {V(1, 0.10f, 0.12f), 0.46f}, {V(-0.95f, 0.30f, 0.20f), 0.44f}, {V(0.12f, 0.14f, 1), 0.37f}, {V(0.62f, 0.10f, 0.70f), 0.43f}, {V(0, 0.1f, -1), 0.37f}, {V(-0.55f, 0.72f, 0.42f), 0.34f}}, BOULDER, 9.0f).wear = 0.016f;
	{ ash& s = put(V(-0.245f, 0.520f, -0.01f), V(LR, LH, LR * 0.985f), LOWER, 20.0f, 3.0f, TIP); s.kind = 1; s.show = 63; s.mud = 0; s.bore = 0.022f; s.wear = 0.013f; s.tone = 0.80f; s.grime = 0.5f; s.old = 0.8f; s.rough = 0.5f; snap(s, V(-0.80f, 0.35f, 0.62f), 0.268f); }
	// 上片：一边落在地上，靠着大石头的右沿；断掉一角
	{ ash& s = put(V(0.398f, 0.262f, 0.10f), V(UR, UH, UR * 0.98f), UPPER, 16.0f, 6.0f, -53.0f); s.kind = 1; s.show = 63; s.mud = 0; s.bore = 0.040f; s.wear = 0.013f; s.tone = 0.74f; s.grime = 0.35f; s.old = 0.7f; s.rough = 0.6f; snap(s, V(0.35f, 0.10f, -1.0f), 0.205f); }
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.40f + 0.75f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.20f + 0.06f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.2f + 0.5f * rnd1(i, seed + 3)), r * (0.50f + 0.25f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 50.0f * (rnd1(i, seed + 6) - 0.5f), 0); } };
	drop(5, -0.55f, -0.05f, 0.44f, 0.56f, 0.075f, 9450);
	drop(5, 0.55f, 0.90f, 0.10f, 0.45f, 0.070f, 9470);
#ifndef UNSETTLED
	#include "settled/ruin_quern.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.4f) return 9.0f;
	static const float M[][5] = {{-0.28f, 0.00f, 0.60f, 0.52f, 0.070f}, {0.48f, 0.06f, 0.44f, 0.42f, 0.060f}};
	return mound(p, M);
}

// ---------------- 木头：下片当中的木芯、上片的磨手 ----------------
#define ROUND
static const float PITH[2] = {0.002f, -0.001f};
static const float RINGW = 0.007f, RELIEF = 0.0018f;
static const knot KNOT[] = {{0, 0, 0}};
static const split SPLIT[] = {{ 80.0f, 5.04f, 5.26f, 0.0035f, 0.014f, 1}, {0, 0, 0, 0, 0, 0}};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = [] {
		ash u; u.at = V(0.398f, 0.262f, 0.10f); aim(u, 16.0f, 6.0f, -53.0f);
		auto on = [&](v3 q) { return u.at + u.ax * q.x + u.ay * q.y + u.az * q.z; };
		ash l; aim(l, 20.0f, 3.0f, TIP);
		const v3 c = V(-0.245f, 0.520f, -0.01f);
		return std::vector<pole>{
			{c - l.ay * 0.03f, c + l.ay * 0.128f, 0.0185f, 0.0130f, 0, 0.0f, 0, 41, true, {}, {}, 0.0f},
			{on(V(-0.202f, UH - 0.05f, 0.020f)), on(V(-0.224f, UH + 0.150f, 0.032f)), 0.0195f, 0.0165f, 0, 5.0f, 0, 43, true, {}, {}, 0.004f},
		};
	}();
	return P;
}
static float damp_at(v3 p, const tim&) { return 0.45f; }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.03f ? d : cracks(d, q); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.35f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define RETONE {9401, 0.50f}, {9402, 0.72f}
#define DULL {9401, 0.75f}
#define OWN_RELIEF
#include "masonry_skin.hpp"
// 底下那块大石头淋过雨，坎都化圆了：照敲出来的茬口再刻一遍，几道顺着石层的细缝，凹里头让雨蚀出麻坑；朝天凿平的那面不动
static float own_relief(const touch& t, v3 p, v3 n, float d, float r) {
	const ash& s = STONES[t.i];
	if (s.seed != BOULDER) return r;
	const v3 q = t.q, u = tint(s, q); const float flat = step01(0.80f, 0.93f, dot(n, V(0.156f, 0.988f, 0.05f)));
	const float lay = q.x * 0.156f + q.y * 0.988f + 0.012f * gn(u * 2.6f, 561) + 0.004f * gn(u * 9.0f, 562);
	const v3 w = V(q.x, lay * 1.9f, q.z) + V(gn(p * 9.0f, 611), gn(p * 9.0f, 612), gn(p * 9.0f, 613)) * 0.012f;
	const float fresh = step01(-0.35f, 0.15f, gn(u * 3.3f, 614)), k = 1.0f - 0.85f * flat;
	r += k * (0.0110f * facets(w, 0.115f, 615) + fresh * (0.0050f * facets(w, 0.052f, 616) + 0.0013f * facets(w, 0.021f, 617)));
	static const float AT[] = {0.150f, 0.088f, 0.031f, -0.052f, -0.118f};
	for (int i = 0; i < 5; i++) {
		const float x = std::fabs(lay - AT[i] - 0.006f * gn(u * 6.0f, 620 + i)), on = step01(-0.10f, 0.25f, gn(V(u.x * 2.4f, i * 3.7f, u.z * 2.4f), 621));
		r += k * on * 0.0100f * step01(0.0055f, 0.0010f, x);
	}
	const float pit = step01(0.05f, 0.45f, gn(u * 3.9f, 618)) * k; const cell c = worley(p * 52.0f, 619);
	return r + pit * 0.0050f * step01(0.42f, 0.05f, c.f1) * rnd(mixh(c.id + 5));
}
