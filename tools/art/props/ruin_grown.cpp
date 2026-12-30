// 磨眼里长出来的枯树：一扇石磨扔在路边，磨眼里落了颗种子，长成一棵树，把上头那扇磨顶离了地，歪歪地套在腰上；树粗得把磨撑裂了，一瓣掉在脚边。如今树也死了，细枝子早掉光了，只剩几截粗的。
// 影子靠三样：一棵光秃秃的小树，腰上斜着一个大圆饼，底下几条根抓着另一扇磨。圆饼要歪、要缺一角，平了像张桌子；树要往一边偏，别左右两根枝子一样长，不然像个人戴着斗笠伸着胳膊。
#include "core.hpp"
static const box BOX = {{-1.92f, -0.14f, -1.02f}, {1.72f, 3.66f, 1.10f}};
#ifndef CELL
#define CELL 0.0080f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define EXTRA
#define ROUND
#ifndef WASH
#define WASH 0.12f
#endif
#define NICKS 40
#define CROWN 0.40f
enum { RUNNER = 9901, PIECE = 9902, BED = 9903 };
#define NICK_AT(s, q) ((s).seed == RUNNER || (s).seed == BED ? 0.6f : 1.0f)
#include "rubble.hpp"

static const float R = 0.76f, H = 0.086f, BR = 0.80f, BH = 0.115f;                             // 上扇、下扇的半径和半厚
static const float LOST = 1.92f, LOSTW = 0.52f;                                                  // 掉下来的那一瓣朝哪边、半边张多大（弧度）
static float furrows(v3 q, v3 u, float big, int s) {                                             // 磨槽：分成八瓣，每瓣几道平行的斜槽，磨平了一多半
	const float k = std::hypot(q.x, q.z), a = std::atan2(q.z, q.x) / 6.2831853f * 8.0f, w = (std::floor(a) + 0.5f) / 8.0f * 6.2831853f + 0.42f;
	const float side = -q.x * std::sin(w) + q.z * std::cos(w) + 0.006f * gn(u * 6.0f, s), f = std::fabs(side / 0.082f - std::floor(side / 0.082f + 0.5f)) * 0.082f;
	return 0.0125f * step01(0.0190f, 0.0070f, f) * step01(0.19f, 0.25f, k) * step01(big - 0.02f, big - 0.07f, k) * step01(-0.32f, 0.12f, gn(u * 2.4f, s + 1));
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != RUNNER && s.seed != PIECE && s.seed != BED) return d;
	const float k = std::hypot(q.x, q.z), big = s.r.x;
	d = std::fmax(d, k - big + 0.018f + 0.026f * gn(V(q.x / k * 1.6f, 0.5f, q.z / k * 1.6f + s.seed), 577) + 0.0085f * chips(u, 0.075f, 578));      // 手凿的圆，不是车出来的
	if (q.y > 0) d = std::fmax(d, q.y - s.r.y + 0.040f * k / big - 0.006f + 0.004f * gn(u * 5.0f, 573) + furrows(q, u, big, 571)); else d = std::fmax(d, -q.y - s.r.y + 0.016f * facets(u, 0.19f, 574));
	if (s.seed == BED) {                                                                          // 下扇让根撑成两半，往两边歪
		const float x = 0.42f * q.x + 0.91f * q.z - 0.10f + 0.030f * facets(u, 0.24f, 581) + 0.008f * facets(u, 0.09f, 582); TORN = std::fmin(TORN, std::fabs(x));
		return smax(d, 0.020f - std::fabs(x), 0.004f);
	}
	const float c = q.x * std::cos(LOST) + q.z * std::sin(LOST), e = -q.x * std::sin(LOST) + q.z * std::cos(LOST), in = std::fabs(e) * std::cos(LOSTW) - c * std::sin(LOSTW) + 0.034f * facets(u, 0.25f, 583) + 0.009f * facets(u, 0.085f, 584) + 0.003f * chips(u, 0.04f, 585);
	TORN = std::fmin(TORN, std::fabs(in));
	if (s.seed == PIECE) return smax(smax(d, in + 0.012f, 0.004f), 0.115f - k, 0.010f);
	d = smax(d, -in, 0.004f);
	const float x = -0.77f * q.x - 0.64f * q.z + 0.07f + 0.022f * facets(u, 0.21f, 586), at = 0.64f * q.x - 0.77f * q.z;      // 对面还有一道裂，没断开
	return smax(d, std::fmin(0.0075f * step01(0.10f, 0.62f, k) + 0.0015f - std::fabs(x), at > 0 ? 9.0f : -9.0f), 0.003f);
}
static void lay() {
	auto disc = [](v3 at, float r, float h, int seed, float yaw, float pitch, float roll) -> ash& { ash& s = put(at, V(r, h, r * 0.985f), seed, yaw, pitch, roll); s.kind = 1; s.show = 63; s.mud = 0; s.bore = 0.125f; s.wear = 0.014f; s.tone = 0.90f; s.grime = 0.45f; s.old = 0.6f; s.rough = 0.45f; return s; };
	disc(V(0.03f, 0.930f, 0.0f), R, H, RUNNER, 0.0f, 21.0f, -17.0f);
	disc(V(-0.14f, 0.045f, -0.02f), BR, BH, BED, 40.0f, 5.0f, 5.0f);
	disc(V(1.22f, 0.140f, 0.60f), R, H, PIECE, 128.0f, 7.0f, -9.0f);
	auto drop = [](int many, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < many; i++) { const float r = big * (0.40f + 0.75f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.22f + 0.05f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.2f + 0.5f * rnd1(i, seed + 3)), r * (0.50f + 0.25f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 50.0f * (rnd1(i, seed + 6) - 0.5f)); } };
	drop(7, -1.05f, -0.45f, 0.62f, 0.90f, 0.085f, 9950); drop(6, 0.10f, 0.60f, 0.72f, 0.95f, 0.070f, 9970); drop(4, -1.35f, -1.05f, -0.10f, 0.40f, 0.080f, 9990);
#ifndef UNSETTLED
	#include "settled/ruin_grown.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.5f) return 9.0f;
	static const float M[][5] = {{-0.05f, 0.00f, 1.25f, 0.92f, 0.085f}, {0.85f, 0.42f, 0.70f, 0.52f, 0.055f}};
	return mound(p, M);
}
// ---------------- 树 ----------------
static const float PITH[2] = {0.004f, -0.003f};
static const float RINGW = 0.0085f, RELIEF = 0.0034f;
static const knot KNOT[] = {{1.02f, 60.0f, 0.030f}, {1.86f, 250.0f, 0.026f}, {2.30f, 130.0f, 0.022f}};
static const split SPLIT[] = {{95.0f, 1.15f, 2.05f, 0.0100f, 0.060f, 1}, {40.0f, 1.45f, 2.50f, 0.0085f, 0.050f, 2}, {150.0f, 0.15f, 0.70f, 0.0080f, 0.050f, 3}, {300.0f, 1.70f, 2.75f, 0.0070f, 0.045f, 4}};
#include "poles.hpp"
#include "limbs.hpp"
static const std::vector<pole>& poles() { static const std::vector<pole> P = {}; return P; }
static void spurs(std::vector<limb>& B, int from, int many, float big, int seed) {                 // 断掉的小枝留下的短茬，枝子才不像一根管子
	for (int i = 0; i < many; i++) {
		const limb b = B[from]; const int n = (int)b.c.size(), k = (int)(n * (0.22f + 0.72f * (i + rnd1(i, seed)) / many)); const v3 c = b.c[k], t = b.t[k], x = b.x[k], y = cross(t, x); const float r = b.r[k], a = 2.4f * i + 1.3f * rnd1(i, seed + 1);
		const v3 d = norm((x * std::cos(a) + y * std::sin(a)) + t * (0.35f + 0.5f * rnd1(i, seed + 2)) + V(0, 0.25f, 0)), e = norm(d + V(0.5f * (rnd1(i, seed + 5) - 0.5f), 0.4f, 0.5f * (rnd1(i, seed + 6) - 0.5f))); const float l = big * (0.35f + 0.9f * sqr(rnd1(i, seed + 3))), w = std::fmin(0.55f * r, std::fmax(0.0125f, r * (0.26f + 0.18f * rnd1(i, seed + 4))));
		const v3 A = c + d * (0.4f * r), M = c + d * (r + 0.45f * l), E = M + e * (0.6f * l);
		B.push_back(grow({{A.x, A.y, A.z, w * 1.35f}, {M.x, M.y, M.z, w}, {E.x, E.y, E.z, w * 0.75f}}, seed + 10 + i, 40.0f + 0.7f * i + seed % 7, 0.010f, 1, 0.012f, 0.05f, 0.0f, 0.5f));
	}
}
static const std::vector<limb>& limbs() {
	static const std::vector<limb> B = []() {
		std::vector<limb> B = {
		// 树干：穿过磨眼那一截勒细了，上下各鼓出来一圈，把磨吞进去一点；梢上早折了
		grow({{0.06f, -0.12f, -0.02f, 0.225f}, {0.04f, 0.10f, 0.00f, 0.180f}, {0.00f, 0.42f, 0.01f, 0.142f}, {0.01f, 0.76f, 0.01f, 0.166f}, {0.03f, 0.92f, 0.00f, 0.128f}, {0.06f, 1.08f, 0.00f, 0.186f}, {0.05f, 1.25f, -0.01f, 0.150f}, {-0.05f, 1.61f, -0.02f, 0.134f}, {-0.02f, 2.00f, 0.01f, 0.118f}, {0.09f, 2.38f, 0.02f, 0.092f}, {0.07f, 2.75f, 0.00f, 0.068f}, {0.10f, 3.00f, 0.00f, 0.060f}}, 9801, 0.0f, 0.0f, 1, 0.028f, 0.13f, 1.2f, 0.2f),
		// 根
		grow({{0.02f, 0.24f, 0.05f, 0.100f}, {-0.24f, 0.23f, 0.17f, 0.084f}, {-0.56f, 0.19f, 0.26f, 0.064f}, {-0.86f, 0.08f, 0.34f, 0.050f}, {-1.10f, -0.08f, 0.40f, 0.038f}}, 9811, 5.0f, 0.070f, 0, 0.034f, 0.08f, 0.6f, 0.3f),
		grow({{0.08f, 0.22f, 0.06f, 0.098f}, {0.30f, 0.20f, 0.24f, 0.080f}, {0.52f, 0.12f, 0.44f, 0.058f}, {0.70f, -0.08f, 0.62f, 0.036f}}, 9812, 7.0f, 0.070f, 0, 0.034f, 0.08f, 0.6f, 0.3f),
		grow({{0.10f, 0.22f, -0.03f, 0.092f}, {0.40f, 0.21f, -0.06f, 0.076f}, {0.74f, 0.13f, 0.00f, 0.056f}, {1.02f, 0.03f, 0.06f, 0.044f}, {1.24f, -0.10f, 0.10f, 0.030f}}, 9813, 9.0f, 0.070f, 0, 0.034f, 0.08f, 0.6f, 0.3f),
		grow({{0.00f, 0.22f, 0.10f, 0.084f}, {-0.06f, 0.20f, 0.36f, 0.066f}, {-0.16f, 0.11f, 0.62f, 0.048f}, {-0.20f, -0.08f, 0.84f, 0.032f}}, 9814, 11.0f, 0.070f, 0, 0.034f, 0.08f, 0.6f, 0.3f),
		grow({{0.00f, 0.22f, -0.07f, 0.088f}, {-0.26f, 0.20f, -0.36f, 0.068f}, {-0.56f, 0.04f, -0.62f, 0.046f}, {-0.74f, -0.10f, -0.76f, 0.034f}}, 9815, 13.0f, 0.070f, 0, 0.034f),
		// 左边那根大枝：先平着伸，再往上折，头上断了
		grow({{-0.05f, 1.62f, -0.02f, 0.100f}, {-0.30f, 1.93f, 0.05f, 0.080f}, {-0.66f, 2.02f, 0.11f, 0.066f}, {-0.90f, 2.35f, 0.06f, 0.054f}, {-0.98f, 2.76f, 0.02f, 0.044f}}, 9821, 15.0f, 0.055f, 1, 0.040f, 0.10f, 1.0f, 0.75f),
		grow({{-0.64f, 2.02f, 0.11f, 0.046f}, {-0.98f, 1.96f, 0.22f, 0.036f}, {-1.27f, 2.14f, 0.26f, 0.027f}, {-1.55f, 2.08f, 0.28f, 0.018f}}, 9822, 18.0f, 0.032f, 1, 0.034f, 0.08f, 1.0f, 0.80f),
		grow({{-0.42f, 1.98f, 0.08f, 0.044f}, {-0.46f, 2.35f, 0.02f, 0.033f}, {-0.63f, 2.62f, -0.04f, 0.024f}, {-0.58f, 2.98f, -0.05f, 0.014f}}, 9823, 20.0f, 0.032f, 1, 0.034f, 0.08f, 1.0f, 0.80f),
		grow({{-0.93f, 2.43f, 0.05f, 0.036f}, {-1.17f, 2.65f, 0.02f, 0.025f}, {-1.24f, 2.95f, 0.05f, 0.015f}}, 9824, 22.0f, 0.024f, 1, 0.034f, 0.08f, 1.0f, 0.80f),
		// 右边那根短，往上折
		grow({{-0.01f, 2.08f, 0.02f, 0.084f}, {0.28f, 2.26f, -0.04f, 0.066f}, {0.56f, 2.20f, -0.10f, 0.054f}, {0.76f, 2.48f, -0.08f, 0.044f}}, 9831, 24.0f, 0.050f, 1, 0.036f, 0.10f, 1.0f, 0.75f),
		grow({{0.54f, 2.20f, -0.10f, 0.038f}, {0.80f, 2.05f, -0.02f, 0.028f}, {1.05f, 2.17f, 0.04f, 0.021f}, {1.13f, 2.45f, 0.05f, 0.013f}}, 9832, 27.0f, 0.026f, 1, 0.034f, 0.08f, 1.0f, 0.80f),
		// 顶上
		grow({{0.09f, 2.45f, 0.03f, 0.064f}, {-0.15f, 2.72f, 0.08f, 0.048f}, {-0.22f, 3.12f, 0.10f, 0.034f}, {-0.40f, 3.38f, 0.08f, 0.022f}}, 9841, 31.0f, 0.040f, 1, 0.034f, 0.08f, 1.0f, 0.75f),
		grow({{0.08f, 2.70f, 0.00f, 0.042f}, {0.30f, 2.95f, -0.06f, 0.030f}, {0.29f, 3.27f, -0.08f, 0.020f}, {0.44f, 3.50f, -0.10f, 0.013f}}, 9843, 35.0f, 0.032f, 1, 0.034f, 0.08f, 1.0f, 0.80f),
		grow({{-0.20f, 3.00f, 0.10f, 0.028f}, {-0.05f, 3.25f, 0.13f, 0.019f}, {-0.06f, 3.50f, 0.12f, 0.013f}}, 9844, 36.0f, 0.020f, 1, 0.030f, 0.08f, 1.0f, 0.80f),
		// 折断的一截，朝右前
		grow({{0.02f, 1.45f, 0.00f, 0.072f}, {0.21f, 1.56f, 0.09f, 0.054f}, {0.33f, 1.61f, 0.13f, 0.047f}}, 9851, 37.0f, 0.045f, 1, 0.010f, 0.10f, 0.0f, 0.4f)};
		spurs(B, 6, 4, 0.15f, 9900); spurs(B, 7, 5, 0.12f, 9920); spurs(B, 8, 4, 0.11f, 9940); spurs(B, 10, 3, 0.14f, 9960); spurs(B, 11, 5, 0.11f, 9980); spurs(B, 12, 4, 0.12f, 10000); spurs(B, 13, 3, 0.10f, 10020); spurs(B, 9, 3, 0.09f, 10040);
		return B;
	}();
	return B;
}
static float extra(v3 p, float d, tim* q) { return limbs_near(p, d, q); }
static float damp_at(v3 p, const tim&) { return clampf(0.60f - 0.38f * step01(0.02f, 0.60f, p.y + 0.08f * gn(p * 4.0f, 41)) + 0.10f * gn(p * 5.0f, 42), 0.22f, 0.60f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.05f ? d : cracks(d + 0.0050f * gullies(q), q); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
#define WOODRUNS 0.45f
static const crack CRACK[] = {{V(0, 1, 0), 9.0f, 0.02f, 0.5f, 641}};
static const seam SEAM[] = {{9.0f, 0.012f, 0.014f, 471}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
