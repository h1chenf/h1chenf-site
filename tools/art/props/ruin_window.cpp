// 带窗洞的矮断墙（崖脚那间用）：左头斜着塌下去，窗洞还在，上头横着一根石过梁；右头是撕开的直茬。
// 跟塌山墙是同一座房子的：一样的石头、一样一层层码平。窗洞右边那一块（x -6.1 到 -4.5、离地 2.6 以下）是一整片平的实墙，前头什么都不许堆。
// 那片实墙上留着一层没掉光的旧灰皮（以后影子贴在上头，要比影子亮）：底下一层糙灰、外头一层抹平的细灰，顺着裂纹一块块掉，边上翘着。就这一块有。
// 坐标是试验间的：x 0 是试验间的 x 0，前脸在 z 0.25，墙往后厚。
#include "core.hpp"
static const box BOX = {{-9.20f, -0.14f, -1.62f}, {-3.55f, 3.75f, 1.30f}};
#ifndef CELL
#define CELL 0.0095f
#endif
#define GAP 0.010f
#define WOODY                        // 借木头那一层的位置放灰皮：另一样料子，不挨敲、不冲沟
#define WOODTONE 1.0f
#include "erode.hpp"
#include "coursed.hpp"

static const float FACE = 0.25f;
static float thick(float y) { return 1.60f - 0.70f * sat(y / 8.0f); }
static float rear(float, float y) { return FACE - thick(y); }
static float front(float, float) { return FACE; }
static float ends(const float (*P)[2], int n, float y) { for (int i = 0; i + 1 < n; i++) if (y < P[i + 1][1]) return mix(P[i][0], P[i + 1][0], sat((y - P[i][1]) / (P[i + 1][1] - P[i][1]))); return P[n - 1][0]; }
static float broken(float y) { static const float P[][2] = {{-8.10f, 0.0f}, {-8.10f, 1.10f}, {-7.62f, 2.00f}, {-7.55f, 2.44f}, {-6.60f, 2.92f}, {-5.50f, 3.10f}, {-5.20f, 3.30f}}; return ends(P, 7, y); }      // 左头；过梁左边底下留一条窄墙垛，托着它
static float torn(float y) { static const float P[][2] = {{-4.35f, 0.0f}, {-4.38f, 1.20f}, {-4.50f, 2.40f}, {-4.50f, 3.30f}}; return ends(P, 4, y); }                                                  // 右头
static const std::vector<float>& courses() { static const std::vector<float> Y = {0.0f, 0.44f, 0.84f, 1.20f, 1.52f, 1.83f, 2.13f, 2.44f, 2.76f, 3.04f, 3.28f}; return Y; }
#define LAY courses()
static const hole WINDOW = {-7.24f, -6.38f, 1.20f, 2.13f}, HEAD = {-7.62f, -6.00f, 2.13f, 2.44f};

static void lay() {
	auto left = [](int k, float y) { return broken(y) + 0.13f * (rnd1(k, 9101) - 0.5f); };
	auto right = [](int k, float y) { return torn(y) + 0.16f * (rnd1(k, 9102) - 0.5f) + (k & 1 ? 0.06f : -0.06f); };
	auto calm = [](float x, float y) { return step01(-6.30f, -6.05f, x) * step01(-4.35f, -4.75f, x) * step01(2.75f, 2.55f, y); };
	auto easy = [](float, float) { return 0.0f; };
	BIG.push_back({-5.95f, -5.12f, LAY[1], LAY[3]}); BIG.push_back({-5.30f, -4.62f, LAY[4], LAY[6]}); BIG.push_back({-7.86f, -7.26f, LAY[1], LAY[3]});
	coursed(LAY, left, right, front, 1.0f, {WINDOW, HEAD}, {}, 0.50f, 1.05f, 9110, calm, 1.0f);
	coursed(LAY, left, right, rear, -1.0f, {WINDOW, HEAD}, {}, 0.80f, 1.25f, 9210, easy);
	// 过梁：前后三根并排，头一根长。窗台：一块长石板，往外挑一点
	auto bar = [](float x0, float x1, float y0, float y1, float z1, float z0, int seed, float roll) {
		const v3 r = V(0.5f * (x1 - x0), 0.5f * (y1 - y0) - 0.006f, 0.5f * (z1 - z0) - 0.006f);
		auto j = [&](int k) { return rnd1(k, seed) - 0.5f; };
		crag(V(0.5f * (x0 + x1), 0.5f * (y0 + y1), 0.5f * (z0 + z1)), r, {{V(0.012f * j(1), 1, 0.03f * j(2)), r.y * 0.99f}, {V(0.012f * j(3), -1, 0.03f * j(4)), r.y * 0.99f}, {V(1, 0.10f * j(5), 0.10f * j(6)), r.x * 0.99f}, {V(-1, 0.10f * j(7), 0.10f * j(8)), r.x * 0.99f}, {V(0.03f * j(9), 0.05f * j(10), 1), r.z * 0.985f}, {V(0.03f, 0.03f, -1), r.z * 0.985f}}, seed, 0, 0, roll).wear = 0.014f;
	};
	const float T = thick(2.2f), t = thick(1.2f);
	bar(-7.60f, -6.02f, 2.13f, 2.43f, FACE + 0.035f, FACE - 0.47f, 9301, -0.5f);
	bar(-7.52f, -6.06f, 2.13f, 2.40f, FACE - 0.47f, FACE - 0.94f, 9302, 0.4f);
	bar(-7.56f, -6.10f, 2.13f, 2.42f, FACE - 0.94f, FACE - T, 9303, 0.0f);
	bar(-7.34f, -6.28f, 1.10f, 1.215f, FACE + 0.075f, FACE - 0.62f, 9311, -0.6f);
	bar(-7.30f, -6.32f, 1.08f, 1.205f, FACE - 0.62f, FACE - t, 9312, 0.0f);
	// 窗洞两边：前后两面石头中间露着的，竖着塞几块
	for (int k = 3; k < 6; k++) for (int side = 0; side < 2; side++) {
		const float y0 = LAY[k], y1 = LAY[k + 1], x = side ? -6.38f : -7.24f, a = side ? 0.30f : 0.24f;
		crag(V(x + (side ? 0.5f : -0.5f) * a, 0.5f * (y0 + y1), FACE - 0.5f * thick(1.6f)), V(0.5f * a, 0.5f * (y1 - y0) - 0.006f, 0.46f), {{V(0, 1, 0.02f), 0.5f * (y1 - y0) - 0.008f}, {V(0, -1, 0), 0.5f * (y1 - y0) - 0.008f}, {V(1, 0.02f, 0.03f), 0.49f * a}, {V(-1, 0.02f, 0.03f), 0.49f * a}, {V(0.03f, 0, 1), 0.45f}, {V(0, 0, -1), 0.45f}}, 9320 + k * 2 + side);
	}
	// 两头断面里露着的碎石
	for (int i = 0; i < 64; i++) {
		const bool l = i & 1; const float y = 0.12f + 2.9f * rnd1(i, 9501), T1 = thick(y), r = 0.065f + 0.060f * rnd1(i, 9502), x = l ? broken(y) + 0.10f + 0.36f * rnd1(i, 9503) : torn(y) - 0.10f - 0.34f * rnd1(i, 9503);
		if (y > 1.02f && y < 2.5f && x > -7.45f && x < -6.2f) continue;
		lump(V(x, y, FACE - 0.5f * T1 + (T1 - 0.62f) * (rnd1(i, 9504) - 0.5f)), V(r * 1.35f, r * 0.75f, r), 9510 + i, 360.0f * rnd1(i, 9505), 30.0f * (rnd1(i, 9506) - 0.5f), 30.0f * (rnd1(i, 9507) - 0.5f)).mud = 0;
	}
	// 塌下来的只堆在左头和右头脚下，当中那片墙根是空的
	auto drop = [](int n, float x0, float x1, float y0, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.42f + 0.70f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), y0 + 0.27f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.35f + 0.5f * rnd1(i, seed + 3)), r * (0.62f + 0.25f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 40.0f * (rnd1(i, seed + 6) - 0.5f), 0); } };
	drop(12, -8.55f, -7.70f, 0.35f, 0.52f, 0.86f, 0.25f, 9600);
	drop(7, -8.80f, -8.50f, 0.30f, -0.95f, 0.20f, 0.22f, 9640);
	{ ash& s = flag(V(-7.05f, 0.55f, 0.72f), 0.36f, 0.27f, 0.095f, 9681, 20.0f, 46.0f, 8.0f); freed(s); }
#ifndef UNSETTLED
	#include "settled/ruin_window.inc"
#endif
}
static float soil(v3 p) {
	static const float M[][5] = {{-8.20f, 0.35f, 0.80f, 0.60f, 0.16f}, {-8.55f, -0.45f, 0.50f, 0.85f, 0.12f}, {-6.60f, 0.20f, 1.10f, 0.36f, 0.05f}, {-4.40f, -0.35f, 0.55f, 0.75f, 0.09f}};
	float d = p.y < 1.0f ? mound(p, M) : 9.0f;
	const float w = 0.040f * gn(p * 2.9f, 66) + 0.014f * gn(p * 9.0f, 67), T = thick(p.y), z = p.z - (FACE - 0.5f * T);
	float c = smax(std::fabs(z) - (0.5f * T - 0.27f) + w, std::fmax((broken(p.y) + 0.24f - p.x) * 0.72f, p.x - torn(p.y) + 0.26f) + w, 0.08f);
	c = smax(c, p.y - 2.98f + 2.0f * w, 0.06f);
	c = std::fmax(c, -std::fmax(std::fabs(p.x - 0.5f * (WINDOW.x0 + WINDOW.x1)) - 0.55f, std::fabs(p.y - 0.5f * (1.10f + HEAD.y1)) - 0.70f));      // 窗洞里没有泥
	return smin(d, c, 0.06f);
}
// ---------------- 旧灰皮 ----------------
struct scab { float m, line, lift; uint32_t id; };      // m 离灰皮的边多远（里头是负的）；line 离最近一道裂纹多远；lift 翘起来多少；id 哪一块
static const float SHARD = 0.27f;
static bool fallen(float x, float y, uint32_t h) {        // 这一块掉了没有：四边掉得多，当中整的
	const float e = std::fmax(std::fabs(x + 5.40f) - 0.80f - 0.10f * sat((y - 1.2f) / 1.2f) * (x < -5.3f ? 1.0f : 0.0f), std::fabs(y - 1.54f) - 1.09f);
	if (e + 0.17f * (rnd(mixh(h + 5)) - 0.5f) > 0.0f) return true;
	static const float OFF[][3] = {{-4.66f, 0.62f, 0.26f}, {-6.10f, 0.52f, 0.20f}, {-4.62f, 2.12f, 0.19f}, {-5.72f, 2.44f, 0.15f}, {-5.18f, 0.47f, 0.13f}, {-4.86f, 1.34f, 0.10f}};
	for (const float* o : OFF) if (std::hypot(x - o[0], y - o[1]) < o[2]) return true;
	return false;
}
static scab coat_at(float x, float y) {
	const float u = x + 0.034f * gn(V(x * 5.0f, y * 5.0f, 3.1f), 801) + 0.012f * gn(V(x * 17.0f, y * 17.0f, 5.7f), 802), v = y + 0.034f * gn(V(x * 5.0f, y * 5.0f, 9.4f), 803) + 0.012f * gn(V(x * 17.0f, y * 17.0f, 1.9f), 804);
	struct { float x, y; uint32_t h; bool off; } N[25]; int n = 0, w = 0; float best = 9;
	const int iu = (int)std::floor(u / SHARD), iv = (int)std::floor(v / SHARD);
	for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
		const uint32_t h = hsh(iu + i, iv + j, 7, 811);
		const float a = (iu + i + 0.5f + 0.90f * (rnd(h) - 0.5f)) * SHARD, b = (iv + j + 0.5f + 0.90f * (rnd(mixh(h + 1)) - 0.5f)) * SHARD, d = sqr(a - u) + sqr(b - v);
		N[n].x = a; N[n].y = b; N[n].h = h; N[n].off = fallen(a, b, h);
		if (d < best) { best = d; w = n; }
		n++;
	}
	float m = 9, line = 9;
	for (int k = 0; k < n; k++) if (k != w) {
		const float dx = N[k].x - N[w].x, dy = N[k].y - N[w].y, L = std::hypot(dx, dy);
		const float e = ((N[w].x + N[k].x) * 0.5f - u) * dx / L + ((N[w].y + N[k].y) * 0.5f - v) * dy / L;      // 离两块当中那道线多远
		if (N[k].off != N[w].off) m = std::fmin(m, e); else line = std::fmin(line, e);
	}
	scab s; s.id = N[w].h; s.line = line;
	if (N[w].off) m = std::fmin(m, line + 0.16f); else m = -std::fmin(m, 0.60f);
	s.m = m + 0.011f * gn(V(x * 29.0f, y * 29.0f, 1.3f), 805) + 0.013f * facets(V(x, y, 0.3f), 0.050f, 806);
	s.lift = !N[w].off && rnd(mixh(s.id + 9)) < 0.50f ? (0.008f + 0.018f * rnd(mixh(s.id + 11))) * step01(-0.13f, 0.0f, m) : 0.0f;      // 靠边的有一半翘着
	return s;
}
static float skim_z(float x, float y) { return FACE + 0.046f + 0.0060f * gn(V(x * 1.6f, y * 1.6f, 2.2f), 807) + 0.0022f * gn(V(x * 6.5f, y * 6.5f, 2.9f), 808); }                        // 细灰的面：手抹的，大处有点起伏
static float under(float x, float y) { return 0.012f + 0.120f * sqr(step01(-0.38f, 0.42f, gn(V(x * 3.6f, y * 3.6f, 4.4f), 809) + 0.35f * gn(V(x * 11.0f, y * 11.0f, 4.4f), 810))); }      // 糙灰比细灰多露出来一圈：有的地方一拃宽，有的地方没有
static float woodwork(v3 p) {
	if (p.x < -6.75f || p.x > -4.05f || p.y < 0.10f || p.y > 3.0f || std::fabs(p.z - FACE - 0.02f) > 0.16f) return std::fmax(std::fmax(-6.60f - p.x, p.x + 4.20f), std::fmax(std::fmax(0.25f - p.y, p.y - 2.85f), std::fabs(p.z - FACE - 0.02f) - 0.06f));
	const scab s = coat_at(p.x, p.y);
	const float z = skim_z(p.x, p.y) + s.lift, back = mix(FACE - 0.045f, z - 0.015f, step01(-0.10f, -0.02f, s.m) * sat(s.lift / 0.010f));      // 翘着的那截背后是空的
	const float a = smax(std::fmax(p.z - z, back - p.z), s.m, 0.005f);
	const float u = under(p.x, p.y);
	const float b = smax(std::fmax(p.z - (skim_z(p.x, p.y) - 0.017f - 0.014f * sqr(sat(s.m / u))), FACE - 0.045f - p.z), s.m - u, 0.004f);
	const float wall = std::fmax(p.x - torn(p.y) + 0.13f + 0.05f * gn(V(1.7f, p.y * 4.0f, 0.3f), 812), std::fmin(-6.33f - p.x, std::fmin(p.y - 1.17f, HEAD.y1 - 0.005f - p.y)));      // 墙断了的地方、窗洞和过梁上没有
	return std::fmax(std::fmin(a, b), wall) * 0.85f;
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.55f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
// 灰皮的细处。细灰：面是抹平的，几道裂纹，糙灰：掺了沙子和草筋，麻的
static float outer(v3 p, const scab& s) { return step01(0.006f, -0.004f, s.m) * step01(-0.012f, -0.004f, p.z - skim_z(p.x, p.y) - s.lift); }
static float hair(v3 p, const scab& s) {                                                   // 裂纹：有的开着，有的只剩一道线，走一段断一段
	const float fine = worley(V(p.x, p.y, 0.4f) * 13.0f + V(gn(p * 15.0f, 821), gn(p * 15.0f, 822), 0) * 0.45f, 823).f2 - worley(V(p.x, p.y, 0.4f) * 13.0f + V(gn(p * 15.0f, 821), gn(p * 15.0f, 822), 0) * 0.45f, 823).f1;
	const float open = step01(-0.15f, 0.35f, gn(V(p.x * 2.6f, p.y * 2.6f, 6.1f), 824) + 0.5f * (rnd(mixh(s.id + 21)) - 0.4f));
	return std::fmax(open * bell(s.line, 0.0030f), 0.45f * step01(0.12f, 0.45f, gn(V(p.x * 3.4f, p.y * 3.4f, 1.7f), 825)) * bell(fine, 0.035f));
}
static float wood_skin(v3 p, float d) {
	const scab s = coat_at(p.x, p.y);
	const float o = outer(p, s), h = hair(p, s);
	float a = 0.0030f * h + 0.0005f * fbm(p * 60.0f, 3, 831, 0.6f) + 0.0011f * fbm(V(p.x * 9.0f, p.y * 5.0f, 0.3f), 3, 832) + 0.0022f * step01(0.30f, 0.50f, gn(p * 23.0f, 833)) * step01(0.0f, 0.3f, gn(p * 2.9f, 834));      // 小坑成片
	const float b = 0.0042f * fbm(p * 38.0f, 4, 836, 0.65f) + 0.0022f * facets(p, 0.019f, 837) + 0.0030f * bell(gn(V(p.x * 40.0f + 9.0f * gn(p * 6.0f, 838), p.y * 40.0f, 0.5f), 839), 0.05f);
	return d + mix(b, a, o);
}
struct drip { float x, wide, top, bot, dark; int seed; };
static const drip DRIPS[] = {{-6.02f, 0.060f, 2.66f, 1.25f, 0.42f, 841}, {-5.66f, 0.016f, 2.30f, 1.62f, 0.34f, 842}, {-5.40f, 0.020f, 2.66f, 0.95f, 0.46f, 843}, {-5.33f, 0.085f, 2.66f, 1.70f, 0.30f, 847}, {-4.93f, 0.034f, 2.62f, 0.70f, 0.48f, 844}, {-4.80f, 0.015f, 1.95f, 1.15f, 0.36f, 845}, {-5.86f, 0.013f, 1.60f, 0.80f, 0.34f, 846}};
static float runs(v3 p) {                                                                  // 雨水从墙头往下淌出来的几道：上头宽、下头收细，歪歪扭扭、断断续续，边上毛
	float k = 0;
	for (const drip& q : DRIPS) {
		const float t = sat((q.top - p.y) / (q.top - q.bot)), x = p.x - q.x - 0.055f * gn(V(0.3f, p.y * 1.3f, 0.7f), q.seed) - 0.016f * gn(V(0.3f, p.y * 5.5f, 0.7f), q.seed + 50) - 0.004f * gn(V(0.3f, p.y * 17.0f, 0.7f), q.seed + 90);
		const float w = q.wide * mix(1.35f, 0.40f, t) * (1.0f + 0.65f * gn(V(0.9f, p.y * 3.4f, 0.1f), q.seed + 60)), grain = gn(V(p.x * 70.0f, p.y * 4.0f, 0.5f), q.seed + 70);
		const float a = step01(1.6f * w, 0.1f * w, std::fabs(x) + 0.55f * w * grain) * step01(1.0f, 0.35f, t + 0.22f * grain) * step01(-0.08f, 0.02f, q.top - p.y) * (0.72f + 0.55f * gn(V(p.x * 6.0f, p.y * 2.6f, 0.2f), q.seed + 80));
		k = 1.0f - (1.0f - k) * (1.0f - q.dark * sat(a));
	}
	return k;
}
static Paint wood_paint(v3 p, v3 n, float flow, float cave, float edge) {
	const scab s = coat_at(p.x, p.y);
	const float o = outer(p, s), h = hair(p, s), big = fbm(V(p.x * 2.1f, p.y * 1.5f, 0.3f), 3, 851), mid = fbm(p * 11.0f, 4, 852, 0.6f), low = step01(1.05f, 0.35f, p.y + 0.30f * gn(V(p.x * 3.0f, 0.2f, 0.7f), 853) + 0.10f * mid);
	float t = 0.90f * (1.0f + 0.12f * big + 0.12f * mid + 0.05f * gn(p * 120.0f, 854));
	t *= 1.0f - 0.20f * step01(-0.10f, 0.45f, big + 0.55f * mid) - 0.09f * step01(0.0f, 0.3f, fbm(p * V(5.0f, 2.2f, 5.0f), 4, 857, 0.62f));      // 水渍：一片一片发暗
	t *= 1.0f - runs(p); t *= 1.0f - 0.32f * low; t *= 1.0f - 0.72f * h;
	t *= mix(1.0f, 0.70f, step01(-0.05f, 0.0f, s.m) * step01(-0.2f, 0.3f, gn(p * 14.0f, 855)));                    // 边上脏一圈
	float g = 0.33f * (1.0f + 0.25f * mid + 0.22f * gn(p * 85.0f, 856)) * (1.0f - 0.6f * runs(p)) * (1.0f - 0.35f * low);
	t = mix(g, t, o) * (1.0f + 0.35f * edge) * mix(1.0f, 0.35f, cave);
	Paint c; c.alb = V(clampf(1.01f * t, 0.02f, 0.82f), clampf(t, 0.02f, 0.82f), clampf(0.96f * t, 0.02f, 0.80f));
	const float wet = sat(1.2f * runs(p) + 0.5f * low + 0.3f * step01(0.4f, 1.2f, flow));
	c.rough = mix(0.90f, 0.62f, wet); c.damp = 0.35f * wet; (void)n;
	return c;
}
// 灰皮掉了的那一圈石头上还挂着薄薄一层白
#define TONE 0.60f                   // 石头压暗，灰皮才比它亮两倍多
#define OWN_PAINT
#include "masonry_skin.hpp"
static void own_paint(const touch&, v3 p, v3 n, float, float, Paint& c) {
	if (n.z < 0.2f || p.z < FACE - 0.06f || p.x < -6.6f || p.x > -4.2f || p.y > 2.9f) return;
	const float k = step01(0.20f, 0.02f, coat_at(p.x, p.y).m) * step01(-0.10f, 0.30f, fbm(p * 13.0f, 3, 861)) * step01(-0.02f, 0.02f, p.z - FACE + 0.02f);
	c.alb = mix(c.alb, V(0.42f, 0.415f, 0.40f), 0.45f * k);
}
