// 磨眼里长出来的枯树：早年一扇旧磨盘搁在一堆石头上，磨眼里落了颗种子，长成一棵树。树粗到把磨眼塞死了，后来发大水，底下的石头冲走了一多半，磨盘没了垫的，往右一沉，让树干箍在半空；左边那一大块受不住，断下来掉在树脚。再后来树也死了。
// 影子靠三样：磨盘斜到三十五度，右头低、左头断成一个尖角（两边一样宽就像系了条短裙）；树往右歪七八度，左边的枝子长、右边的折短了（两边一样长像鹿角）；低头那边离底下剩的两块垫石还空着一道亮，看得出不是石头托着，是树箍着。
#include "core.hpp"
static const box BOX = {{-1.94f, -0.14f, -1.02f}, {1.52f, 3.72f, 1.20f}};
#ifndef CELL
#define CELL 0.0080f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define EXTRA
#define ROUND
#ifndef WASH
#define WASH 0.09f
#endif
#define NICKS 40
#define CROWN 0.40f
enum { RUNNER = 9901, PIECE = 9902, PROP = 9905 };
#define NICK_AT(s, q) ((s).seed == RUNNER ? 0.6f : 1.0f)
#include "rubble.hpp"

static const float R = 0.76f, H = 0.086f;                                                        // 磨盘的半径和半厚
// 磨盘断成什么样（磨盘自己的平面里看，x 朝右、z 朝人）：左边留一个尖角 CORNER，一道茬从尖角斜到前头的边，一道斜到后头的边；磨眼外头那一圈还连着，不然箍不住
static const v3 CORNER = V(-0.50f, 0, -0.20f), FRONT = V(-0.825f, 0, 0.565f), REAR = V(-0.945f, 0, -0.327f), ACROSS = V(-0.25f, 0, 0.968f), ALONG = V(0.565f, 0, 0.825f);
static float furrows(v3 q, v3 u, float big, int s) {                                             // 磨槽：分成八瓣，每瓣几道平行的斜槽，磨平了一多半
	const float k = std::hypot(q.x, q.z), a = std::atan2(q.z, q.x) / 6.2831853f * 8.0f, w = (std::floor(a) + 0.5f) / 8.0f * 6.2831853f + 0.42f;
	const float side = -q.x * std::sin(w) + q.z * std::cos(w) + 0.006f * gn(u * 6.0f, s), f = std::fabs(side / 0.082f - std::floor(side / 0.082f + 0.5f)) * 0.082f;
	return 0.0125f * step01(0.0190f, 0.0070f, f) * step01(0.19f, 0.25f, k) * step01(big - 0.02f, big - 0.07f, k) * step01(-0.32f, 0.12f, gn(u * 2.4f, s + 1));
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed >= PROP && s.seed < PROP + 4) return d + 0.016f * facets(u, 0.21f, 588) + 0.006f * chips(u, 0.07f, 589);      // 早年垫磨盘的石头：大断面，没修过
	if (s.seed != RUNNER && s.seed != PIECE) return d;
	const float k = std::hypot(q.x, q.z), big = s.r.x;
	d = std::fmax(d, k - big + 0.018f + 0.026f * gn(V(q.x / k * 1.6f, 0.5f, q.z / k * 1.6f + s.seed), 577) + 0.0085f * chips(u, 0.075f, 578));      // 手凿的圆，不是车出来的
	if (q.y > 0) d = std::fmax(d, q.y - s.r.y + 0.040f * k / big - 0.006f + 0.004f * gn(u * 5.0f, 573) + furrows(q, u, big, 571)); else d = std::fmax(d, -q.y - s.r.y + 0.016f * facets(u, 0.19f, 574));
	const float rag = (s.seed == PIECE ? 0.020f : 0.040f) * facets(u, 0.25f, 583) + 0.010f * facets(u, 0.085f, 584) + 0.003f * chips(u, 0.04f, 585), a = dot(q - CORNER, FRONT), b = dot(q - CORNER, REAR), c = dot(q - CORNER, ACROSS);
	if (s.seed == PIECE) { const float e = 0.43f - dot(q, ALONG), in = std::fmin(std::fmin(a, c), e) - 0.012f; TORN = std::fmin(TORN, std::fabs(in + rag)); return smax(smax(smax(d, rag - a + 0.012f, 0.004f), rag - c + 0.012f, 0.006f), -rag - e, 0.006f); }      // 掉下来的是前头当中那一大块，两头都是断茬；碎的叫水冲走了
	const float in = std::fmax(a, b) + rag; TORN = std::fmin(TORN, std::fabs(in));
	d = smax(smax(d, a + rag, 0.004f), b + rag, 0.006f);
	const float x = -0.77f * q.x - 0.64f * q.z + 0.07f + 0.022f * facets(u, 0.21f, 586), at = 0.64f * q.x - 0.77f * q.z;      // 右后头还有一道裂，没断开
	return smax(d, std::fmin(0.0075f * step01(0.10f, 0.62f, k) + 0.0015f - std::fabs(x), at > 0 ? 9.0f : -9.0f), 0.003f);
}
static void lay() {
	auto disc = [](v3 at, float r, float h, int seed, float yaw, float pitch, float roll) -> ash& { ash& s = put(at, V(r, h, r * 0.985f), seed, yaw, pitch, roll); s.kind = 1; s.show = 63; s.mud = 0; s.bore = 0.125f; s.wear = 0.008f; s.tone = 0.90f; s.grime = 0.45f; s.old = 0.6f; s.rough = 0.45f; return s; };
	disc(V(0.138f, 1.020f, 0.0f), 0.76f, 0.086f, RUNNER, 0.0f, 22.0f, -35.0f);
	{	// 掉下来的那块：四分之一个圆，左前头栽在泥里，后背靠着一块垫石，右边那道直茬冲着树干，沟槽朝着人
		ash& s = disc(V(0, 0, 0), 0.76f, 0.086f, PIECE, 62.0f, 0.0f, 0.0f); swing(s, V(0, 0, 0), 0.0f, 34.0f, -14.0f, V(0, 0, 0));
		s.at = V(-0.92f, 0.305f, 0.30f) - s.ax * (-0.410f) - s.az * 0.270f;
	}
	// 当年垫磨盘的石头，剩四块：右边两块还摞着，前头一块让树根抱着，左后一块托着掉下来的那块
	auto prop = [](v3 at, v3 r, int seed, float yaw, float pitch, float roll) { ash& s = crag(at, r, {{V(0.12f, 1, -0.05f), r.y * 0.95f}, {V(1, 0.12f, 0.10f), r.x * 0.93f}, {V(-1, 0.06f, 0.16f), r.x * 0.94f}, {V(0.08f, 0.10f, 1), r.z * 0.92f}, {V(0.05f, 0, -1), r.z}, {V(0, -1, 0), r.y}, {V(0.62f, 0.30f, 0.72f), 0.80f * std::hypot(r.x, r.z)}, {V(-0.55f, 0.72f, 0.35f), 0.92f * std::hypot(r.x, r.y)}}, seed, yaw, pitch, roll); s.wear = 0.022f; s.tone = 0.86f + 0.10f * rnd1(1, seed); s.grime = 0.45f; };
	prop(V(0.70f, 0.075f, 0.24f), V(0.27f, 0.135f, 0.21f), PROP, 14.0f, 0.0f, -4.0f);
	prop(V(0.63f, 0.262f, 0.22f), V(0.19f, 0.070f, 0.16f), PROP + 1, -22.0f, 3.0f, 5.0f);
	prop(V(0.10f, 0.075f, 0.60f), V(0.19f, 0.130f, 0.15f), PROP + 2, 30.0f, 6.0f, -9.0f);
	prop(V(-0.66f, 0.110f, -0.26f), V(0.23f, 0.165f, 0.18f), PROP + 3, -16.0f, 0.0f, -7.0f);
	auto drop = [](int many, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < many; i++) { const float r = big * (0.40f + 0.75f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.22f + 0.05f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.2f + 0.5f * rnd1(i, seed + 3)), r * (0.44f + 0.20f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 50.0f * (rnd1(i, seed + 6) - 0.5f)).wear = 0.005f; } };
	drop(5, -0.62f, -0.20f, 0.72f, 0.98f, 0.075f, 9954); drop(7, 0.42f, 1.15f, 0.58f, 0.92f, 0.080f, 9970); drop(4, 0.98f, 1.32f, -0.10f, 0.40f, 0.085f, 9990);      // 水往右前头走，碎的都冲到那边
#ifndef UNSETTLED
	#include "settled/ruin_grown.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.5f) return 9.0f;
	static const float M[][5] = {{-0.02f, 0.00f, 1.05f, 0.85f, 0.080f}, {-0.95f, 0.40f, 0.72f, 0.52f, 0.050f}, {0.80f, 0.30f, 0.62f, 0.50f, 0.045f}};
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
static std::vector<knob> lean(std::vector<knob> P) { for (knob& k : P) if (k.y > 0.2f) k.x += 0.1317f * (k.y - 0.2f); return P; }      // 往右歪七度半
static const std::vector<limb>& limbs() {
	static const std::vector<limb> B = []() {
		std::vector<limb> B = {
		// 树干：穿过磨眼那一截勒细了，上下各鼓出来一圈；梢上早折了
		grow(lean({{0.06f, -0.12f, -0.02f, 0.225f}, {0.04f, 0.10f, 0.00f, 0.180f}, {0.00f, 0.42f, 0.01f, 0.145f}, {-0.01f, 0.78f, 0.01f, 0.160f}, {0.03f, 1.02f, 0.00f, 0.130f}, {0.07f, 1.22f, 0.00f, 0.174f}, {0.05f, 1.42f, -0.01f, 0.150f}, {-0.04f, 1.70f, -0.02f, 0.134f}, {-0.02f, 2.04f, 0.01f, 0.118f}, {0.09f, 2.38f, 0.02f, 0.092f}, {0.07f, 2.75f, 0.00f, 0.068f}, {0.10f, 3.00f, 0.00f, 0.060f}}), 9801, 0.0f, 0.0f, 1, 0.028f, 0.13f, 0.9f, 0.25f),
		// 根：土叫水冲走一层，露在外头，有两根还扒着石头
		grow({{0.02f, 0.24f, 0.05f, 0.100f}, {-0.24f, 0.18f, 0.13f, 0.084f}, {-0.54f, 0.08f, 0.18f, 0.066f}, {-0.86f, 0.01f, 0.14f, 0.050f}, {-1.12f, -0.10f, 0.10f, 0.038f}}, 9811, 5.0f, 0.070f, 0, 0.034f, 0.08f, 0.6f, 0.3f),
		grow({{0.08f, 0.22f, 0.06f, 0.098f}, {0.28f, 0.17f, 0.27f, 0.078f}, {0.38f, 0.10f, 0.52f, 0.058f}, {0.44f, -0.08f, 0.76f, 0.036f}}, 9812, 7.0f, 0.070f, 0, 0.034f, 0.08f, 0.6f, 0.3f),
		grow({{0.10f, 0.22f, -0.03f, 0.092f}, {0.40f, 0.20f, -0.12f, 0.076f}, {0.76f, 0.13f, -0.14f, 0.058f}, {1.06f, 0.02f, -0.06f, 0.044f}, {1.26f, -0.10f, 0.02f, 0.030f}}, 9813, 9.0f, 0.070f, 0, 0.034f, 0.08f, 0.6f, 0.3f),
		grow({{0.00f, 0.22f, 0.10f, 0.084f}, {-0.10f, 0.19f, 0.36f, 0.066f}, {-0.16f, 0.10f, 0.62f, 0.050f}, {-0.18f, -0.08f, 0.84f, 0.032f}}, 9814, 11.0f, 0.070f, 0, 0.034f, 0.08f, 0.6f, 0.3f),
		grow({{0.00f, 0.22f, -0.07f, 0.088f}, {-0.22f, 0.22f, -0.32f, 0.070f}, {-0.44f, 0.15f, -0.56f, 0.054f}, {-0.64f, 0.03f, -0.72f, 0.042f}, {-0.78f, -0.10f, -0.80f, 0.032f}}, 9815, 13.0f, 0.070f, 0, 0.034f),
		// 左边那根大枝：先平着伸，再往上折，头上断了。它最长，树往右歪，全靠它往回拽着
		grow(lean({{-0.05f, 1.62f, -0.02f, 0.100f}, {-0.36f, 1.90f, 0.05f, 0.082f}, {-0.82f, 1.97f, 0.11f, 0.068f}, {-1.10f, 2.30f, 0.06f, 0.055f}, {-1.20f, 2.72f, 0.02f, 0.044f}}), 9821, 15.0f, 0.055f, 1, 0.040f, 0.10f, 1.0f, 0.75f),
		grow(lean({{-0.80f, 1.97f, 0.11f, 0.046f}, {-1.20f, 1.90f, 0.22f, 0.037f}, {-1.53f, 2.10f, 0.26f, 0.028f}, {-1.90f, 2.03f, 0.28f, 0.018f}}), 9822, 18.0f, 0.032f, 1, 0.034f, 0.08f, 1.0f, 0.80f),
		grow(lean({{-0.50f, 1.94f, 0.08f, 0.044f}, {-0.55f, 2.32f, 0.02f, 0.033f}, {-0.74f, 2.60f, -0.04f, 0.024f}, {-0.69f, 2.96f, -0.05f, 0.014f}}), 9823, 20.0f, 0.032f, 1, 0.034f, 0.08f, 1.0f, 0.80f),
		grow(lean({{-1.13f, 2.38f, 0.05f, 0.036f}, {-1.42f, 2.62f, 0.02f, 0.025f}, {-1.50f, 2.94f, 0.05f, 0.015f}}), 9824, 22.0f, 0.024f, 1, 0.034f, 0.08f, 1.0f, 0.80f),
		// 右边那根高一点、短，头上断了；它底下的一根也折得只剩一小截
		grow(lean({{-0.01f, 2.20f, 0.02f, 0.084f}, {0.27f, 2.40f, -0.04f, 0.066f}, {0.50f, 2.35f, -0.10f, 0.054f}, {0.64f, 2.56f, -0.09f, 0.046f}}), 9831, 24.0f, 0.050f, 1, 0.036f, 0.10f, 1.0f, 0.75f),
		grow(lean({{0.44f, 2.36f, -0.09f, 0.040f}, {0.55f, 2.28f, -0.05f, 0.034f}, {0.60f, 2.265f, -0.03f, 0.031f}}), 9832, 27.0f, 0.026f, 1, 0.030f, 0.08f, 1.0f, 0.80f),
		// 顶上
		grow(lean({{0.09f, 2.45f, 0.03f, 0.064f}, {-0.15f, 2.72f, 0.08f, 0.048f}, {-0.24f, 3.12f, 0.10f, 0.034f}, {-0.46f, 3.40f, 0.08f, 0.022f}}), 9841, 31.0f, 0.040f, 1, 0.034f, 0.08f, 1.0f, 0.75f),
		grow(lean({{0.08f, 2.72f, 0.00f, 0.042f}, {0.27f, 2.98f, -0.06f, 0.031f}, {0.25f, 3.22f, -0.08f, 0.024f}}), 9843, 35.0f, 0.032f, 1, 0.034f, 0.08f, 1.0f, 0.80f),
		grow(lean({{-0.22f, 3.00f, 0.10f, 0.028f}, {-0.05f, 3.25f, 0.13f, 0.019f}, {-0.06f, 3.50f, 0.12f, 0.013f}}), 9844, 36.0f, 0.020f, 1, 0.030f, 0.08f, 1.0f, 0.80f),
		// 折断的一截，朝右前
		grow(lean({{0.02f, 1.50f, 0.00f, 0.072f}, {0.20f, 1.62f, 0.09f, 0.054f}, {0.29f, 1.67f, 0.12f, 0.048f}}), 9851, 37.0f, 0.045f, 1, 0.010f, 0.10f, 0.0f, 0.4f)};
		spurs(B, 6, 4, 0.15f, 9900); spurs(B, 7, 5, 0.12f, 9920); spurs(B, 8, 4, 0.11f, 9940); spurs(B, 10, 3, 0.14f, 9960); spurs(B, 11, 1, 0.05f, 9980); spurs(B, 12, 4, 0.12f, 10000); spurs(B, 13, 3, 0.10f, 10020); spurs(B, 9, 3, 0.09f, 10040);
		return B;
	}();
	return B;
}
static float extra(v3 p, float d, tim* q) {
	tim t{}; float w = limbs_near(p, 9.0f, &t);
	static const ash F = []() { ash f; aim(f, 0.0f, 22.0f, -35.0f); return f; }();
	const v3 e = p - V(0.138f, 1.020f, 0.0f), o = V(dot(e, F.ax), dot(e, F.ay), dot(e, F.az)); const float k = std::hypot(o.x, o.z);
	if (k < 0.46f && std::fabs(o.y) < 0.50f) {                                                       // 磨眼上下各鼓一圈：树皮翻出来，把石头边吃进去。厚薄不匀，有的地方淌出去一掌宽，有的地方几乎没有，不然像缠了一圈绳子
		const float a = std::atan2(o.z, o.x), up = o.y > 0 ? 1.0f : -1.0f, s = up > 0 ? 0.0f : 2.1f;
		const float fat = clampf(1.0f + 0.30f * std::cos(2.0f * a + 0.8f + s) + 0.22f * std::cos(3.0f * a - 0.5f + s) + 0.30f * gn(V(std::cos(a) * 2.2f, up * 3.0f, std::sin(a) * 2.2f), 78) + 0.10f * gn(V(std::cos(a) * 6.0f, up * 5.0f, std::sin(a) * 6.0f), 79), 0.35f, 1.7f);
		const float out = std::fmax(k - 0.115f - 0.060f * fat, 0.0f), high = up * o.y - 0.086f;                 // 一张贴着石头摊开的厚皮：里头厚，外头薄，边是圆的
		const float lip = std::hypot(std::fmax(out, 0.0f), (high - 0.006f) * (high > 0 ? 0.62f + 0.9f * sat(k / 0.24f) : 1.0f)) - 0.040f * (0.55f + 0.45f * fat);
		w = smin(w, lip, 0.055f);
		const float r = std::hypot(t.a, t.b), far = step01(0.50f, 0.13f, std::fabs(o.y)) * step01(0.46f, 0.34f, k), g = r > 0.145f ? mix(r, 0.145f + 0.012f * (1.0f - std::exp(-(r - 0.145f) / 0.012f)), far) : r; if (r > 1e-3f) { t.t += r - g; t.a *= g / r; t.b *= g / r; }      // 木纹跟着皮往外翻，不要一圈一圈的年轮
	}
	if (w < d) { if (q) *q = t; return w; }
	return d;
}
static float damp_at(v3 p, const tim&) { return clampf(0.60f - 0.38f * step01(0.02f, 0.60f, p.y + 0.08f * gn(p * 4.0f, 41)) + 0.10f * gn(p * 5.0f, 42), 0.22f, 0.60f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.05f ? d : cracks(d + 0.0050f * gullies(q), q); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
#define WOODRUNS 0.45f
static const crack CRACK[] = {{V(0, 1, 0), 9.0f, 0.02f, 0.5f, 641}};
static const seam SEAM[] = {{9.0f, 0.012f, 0.014f, 471}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define RETONE {RUNNER, 0.56f}, {PIECE, 0.66f}      // 磨盘正迎着光，不压就白得过了头
#define DULL {RUNNER, 0.75f}, {PIECE, 0.60f}
#include "masonry_skin.hpp"
