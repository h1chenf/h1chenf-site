// 石板路的一截：四米长、两米来深，左右两头是同一个断面，一截一截往下排接得上，左右翻过来（镜像）也接得上。
// 镜头几乎贴着地看，看得最清楚的是朝镜头的断口：石板厚薄不一、缺角，底下是掏空的土和碎石；面上一道踩出来的浅槽，存着断断续续的水。
// 走路的那一面是 y = 0。
#define FLOOR_Y -0.60f
#include "core.hpp"
static const float LEN = 4.0f;
static const box BOX = {{-0.44f, -0.72f, -1.16f}, {4.04f, 0.10f, 1.52f}};
#include "erode.hpp"

// 左右接得上：靠右头的四十厘米，慢慢换成左头往外多做的那一段
static inline float hand(float x) { return step01(LEN - 0.40f, LEN - 0.02f, x); }
template <class T> static inline auto loop(v3 p, T f) -> decltype(f(p)) {
	float w = hand(p.x);
	if (w <= 0) return f(p);
	auto b = f(p - V(LEN, 0, 0));
	return w >= 1 ? b : mix(f(p), b, w);
}
static inline float gnl(v3 p, float k, int s) { return loop(p, [&](v3 q) { return gn(q * k, s); }); }

// 前后两排石板：每块从哪儿到哪儿、多厚、比平地高多少、往哪边歪、左右两条缝斜多少
struct slab { float x0, x1, z0, z1, thick, up, roll, pitch, sl, sr; };
static const slab S[] = {
	{0.02f, 0.76f, -0.10f, 0.99f, 0.160f,  0.004f,  0.012f, -0.008f,  0.00f,  0.05f},
	{0.80f, 1.64f, -0.16f, 0.83f, 0.115f, -0.016f, -0.014f,  0.020f,  0.05f, -0.07f},
	{1.70f, 2.24f, -0.05f, 1.07f, 0.210f,  0.013f,  0.010f, -0.006f, -0.07f,  0.03f},
	{2.29f, 2.84f, -0.12f, 0.94f, 0.150f, -0.004f, -0.022f,  0.006f,  0.03f,  0.26f},          // 从中间断成两截的一块：左半
	{2.86f, 3.30f, -0.12f, 0.88f, 0.150f, -0.022f,  0.034f,  0.024f,  0.26f, -0.04f},          // 右半，沉下去两厘米，翘着
	{3.35f, 3.99f, -0.14f, 1.02f, 0.140f,  0.002f,  0.012f,  0.008f, -0.04f,  0.00f},
	{0.36f, 1.18f, -1.02f, -0.14f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, -0.05f},
	{1.23f, 1.90f, -0.96f, -0.20f, 0.150f,  0.010f,  0.006f, -0.006f, -0.05f, 0.02f},
	{1.95f, 2.86f, -1.05f, -0.09f, 0.150f, -0.012f, 0.010f, 0.006f, 0.02f, 0.06f},
	{2.92f, 3.50f, -0.98f, -0.17f, 0.150f,  0.008f, -0.006f, 0.004f, 0.06f, 0.00f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f,  0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 11, FRONT = 6;
static inline float groove(v3 p) { return bell(p.z - 0.30f - 0.05f * gnl(V(p.x, 0, 0), 1.0f, 5), 0.150f); }     // 踩出来的浅槽
static inline float top_of(const slab& s, v3 q) { return s.up + s.roll * q.x + s.pitch * q.z; }

// 离最近的石板多远；which 是哪一块，over 是比那一块的面高多少
static float slabs(v3 p, int* which, float* over) {
	float d = 9.0f; int w = 0; float o = 0;
	v3 e = p + V(gnl(p, 3.0f, 11), 0, gnl(p, 3.0f, 12)) * 0.050f;
	for (int i = 0; i < N; i++) for (int r = -1; r <= 1; r++) {
		const slab& s = S[i];
		v3 q = e - V((s.x0 + s.x1) * 0.5f + r * LEN, 0, (s.z0 + s.z1) * 0.5f);
		float hx = (s.x1 - s.x0) * 0.5f, hz = (s.z1 - s.z0) * 0.5f;
		if (std::fabs(q.x) > hx + 0.30f || std::fabs(q.z) > hz + 0.22f || p.y > 0.12f) continue;
		float t = top_of(s, q) - 0.020f * groove(p) * (i < FRONT ? 1.0f : 0.0f) + 0.005f * gnl(p, 2.3f, 13) + 0.003f * gnl(p, 7.0f, 17);
		// 朝镜头那头是断的：一块一块崩掉，深浅差十来厘米；缺一两个角
		float brk = 0.0f;
		if (i < FRONT) brk = 0.085f * loop(p, [&](v3 u) { return facets(V(u.x, u.y * 0.7f, 0.31f * i), 0.24f, 21); }) + 0.034f * loop(p, [&](v3 u) { return facets(u, 0.09f, 22); });
		float side = std::fmax(std::fmax(q.x - hx - s.sr * q.z, -q.x - hx + s.sl * q.z), std::fmax(-q.z - hz, q.z - hz + brk));
		float a = 0.785f + 0.5f * (rnd1(i, 31) - 0.5f), cx = (rnd1(i, 32) < 0.5f ? -1.0f : 1.0f);
		if (i < FRONT) side = std::fmax(side, (cx * q.x - hx) * std::cos(a) + (q.z - hz) * std::sin(a) + 0.05f + 0.15f * rnd1(i, 33));
		side += 0.010f * loop(p, [&](v3 u) { return facets(u + V(0, 0, i * 1.7f), 0.075f, 23); });
		float y = std::fmax(p.y - t, t - s.thick * (0.90f + 0.45f * gnl(p, 2.7f, 14 + i)) - p.y);
		float v = smax(side, y, 0.022f);
		if (v < d) { d = v; w = i; o = p.y - t; }
	}
	if (which) *which = w;
	if (over) *over = o;
	return d;
}
// 土坡：石板底下掏进去一截，往下慢慢鼓出来，一坨一坨的
static float bank(v3 p) {
	float t = sat((-0.08f - p.y) / 0.60f);
	float lean = 0.74f + 0.56f * std::pow(t, 0.8f) + 0.15f * gnl(V(p.x, p.y * 0.5f, 0), 1.3f, 41) + 0.06f * gnl(V(p.x, p.y * 1.4f, 0), 3.6f, 42);
	return std::fmax((p.z - lean) * 0.74f, p.y + 0.030f + 0.014f * gnl(p, 5.0f, 43) - 0.014f * step01(-0.98f, -1.06f, p.z));
}
// 嵌在土里的石头：大小差得多，扁的，带断面；越往下越密，一堆一堆的
static float pebble(v3 p, float big, int s, float many) {
	return loop(p, [&](v3 u) {
		v3 q = u * (1.0f / big);
		int ix = (int)std::floor(q.x), iy = (int)std::floor(q.y), iz = (int)std::floor(q.z);
		float r = 9.0f;
		for (int k = -1; k <= 1; k++) for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
			uint32_t h = hsh(ix + i, iy + j, iz + k, s);
			if (rnd(mixh(h + 9)) > many) continue;
			v3 at = V(ix + i + 0.15f + 0.7f * rnd(h), iy + j + 0.15f + 0.7f * rnd(mixh(h + 1)), iz + k + 0.15f + 0.7f * rnd(mixh(h + 2)));
			v3 e = into(q - at, rnd(mixh(h + 3)) * 3.1f, (rnd(mixh(h + 4)) - 0.5f) * 1.2f, (rnd(mixh(h + 5)) - 0.5f) * 1.2f);
			float a = 0.16f + 0.40f * std::pow(rnd(mixh(h + 6)), 1.6f);
			float v = brick(e, V(a, a * (0.42f + 0.45f * rnd(mixh(h + 7))), a * 0.8f), a * 0.16f);
			v = smax(v, dot(e, norm(V(rnd(mixh(h + 21)) - 0.5f, rnd(mixh(h + 22)) - 0.2f, rnd(mixh(h + 23)) - 0.3f))) - a * 0.62f, a * 0.10f);
			v = smax(v, dot(e, norm(V(rnd(mixh(h + 24)) - 0.5f, rnd(mixh(h + 25)) - 0.4f, rnd(mixh(h + 26)) - 0.3f))) - a * 0.66f, a * 0.10f);
			r = std::fmin(r, v);
		}
		return r * big;
	});
}
static float stones(v3 p, float b) {                                    // 坡上的石头，b 是离土面多远
	float low = sat((-0.16f - p.y) / 0.40f), heap = gnl(p, 1.7f, 57);
	float A = std::fmax(std::fmax(b - 0.085f, p.y + 0.060f), pebble(p, 0.36f, 51, sat(0.10f + 0.95f * low + 0.7f * heap)));
	float B = std::fmax(std::fmax(b - 0.035f, p.y + 0.045f), pebble(p + V(0, 0.07f, 0), 0.150f, 52, sat(0.18f + 0.4f * low + 0.9f * heap)));
	return std::fmin(A, B) + 0.010f * loop(p, [](v3 u) { return facets(u, 0.055f, 53); });
}
static float base(v3 p) {
	int w; float o;
	float d = slabs(p, &w, &o);
	float b = bank(p);
	if (b < 0.14f && b > -0.16f) b = smin(b + 0.018f * gnl(p, 9.0f, 54) + 0.007f * gnl(p, 23.0f, 55), stones(p, b), 0.022f);
	return smin(d, b, 0.010f);
}

extern "C" void prepare() {
	fill(G, BOX.lo, BOX.hi, 0.005f, [](v3 p) { return base(p); });
	auto where = [](v3 p, v3 n) { return step01(0.02f, -0.05f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * step01(0.95f, 0.6f, n.y) * step01(0.5f, 0.7f, p.z); };
	erode(G, 160000, 220, 0.00026f, 0.016f, 0.45f, 0.45f, 2, where);
	soften(G, 2, 0.40f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return loop(p, [](v3 q) { return G.at(q); }); }

static float bed(v3 p) { return p.y + 0.35f + 0.010f * gn(p * 3.0f, 71); }
static float fresh(v3 p) { return 0.8f * step01(0.18f, 0.30f, gn(p * 2.6f, 91)) * step01(0.62f, 0.72f, p.z); }
static const crack CRACK[] = {
	{norm(V(0.92f, 0.05f, 0.40f)), 0.62f, 0.040f, 1.0f, 141},
	{norm(V(0.80f, 0.05f, -0.60f)), 1.55f, 0.040f, 1.0f, 151},
	{norm(V(0.97f, 0.10f, 0.20f)), 2.42f, 0.030f, 0.8f, 161},
};
static const seam SEAM[] = {{0.270f, 0.014f, 0.015f, 171}};
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.14f, 0.030f, -0.02f, -0.15f, 1}, {1, 2.02f, 0.014f, -0.03f, -0.20f, 2}, {1, 3.62f, 0.022f, -0.02f, -0.13f, 3}};
static float crown(v3) { return 0.0f; }
static float sore(v3 p) { return step01(-0.04f, -0.12f, p.y); }
static const float FILM = 0.8f;
static const float PITS = 0.45f;
#define OWN_SKIN
#define FOOT(p) ((p).y + 0.66f)
#include "limestone.hpp"

// 是石板、是石子还是土：0 石板，1 石子，2 土
static int what(v3 p, float* over) {
	int w;
	float d = slabs(p, &w, over);
	if (d < 0.014f) return 0;
	return stones(p, bank(p)) < 0.007f ? 1 : 2;
}
static float wetfloor(v3 p) {                                              // 槽里存的水：每块石板自己一洼，水面平的。返回比水面高多少，没水就很高
	int w; float o;
	slabs(V(p.x, 0.0f, p.z), &w, &o);
	const slab& s = S[w];
	float mid = (s.x0 + s.x1) * 0.5f, low = s.up - std::fabs(s.roll) * 0.16f - 0.0105f;
	if (w >= FRONT || groove(p) < 0.25f || w == 2) return 9.0f;
	(void)mid;
	return p.y - low;
}
static float one_skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	float o; int k = what(p, &o);
	float r;
	if (k < 2) {
		r = rock_skin(p);
		// 面上让脚磨平了：细坑浅，凿痕还剩一点点
		if (k == 0 && o > -0.03f) r = mix(r, d + 0.0011f * fbm(p * 30.0f, 3, 301) + 0.0016f * gn(V(p.x * 9.0f + p.z * 60.0f, 0, p.z * 8.0f), 303) * step01(-0.1f, 0.3f, gn(p * 2.0f, 305)), 0.75f * step01(-0.03f, -0.006f, o));
	} else {
		// 土：一团一团，嵌着砂粒
		cell c = worley(p * 34.0f, 311), g = worley(p * 95.0f, 313);
		r = d - 0.0065f * fbm(p * 17.0f, 3, 315, 0.55f) - 0.0045f * step01(0.6f, 0.1f, c.f1) - 0.0030f * step01(0.45f, 0.1f, g.f1) * (rnd(g.id) < 0.5f ? 1.0f : 0.0f) * step01(0.0f, 0.3f, gn(p * 4.0f, 329));
	}
	// 石板缝里、断口上沿的苔
	return r;
}
static float skin(v3 p) {
	float d = loop(p, one_skin);
	if (p.y > -0.06f && d < 0.05f) { float h = wetfloor(p); if (h < 0.05f) d = std::fmin(d, h); }
	return d;
}
static Paint blend(Paint a, Paint b, float t) { return {mix(a.alb, b.alb, t), mix(a.rough, b.rough, t), mix(a.damp, b.damp, t)}; }

static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	auto one = [&](v3 q) {
		float fl = FLOW.at(q + n * (FLOW.h * 0.3f));
		float o; int k = what(q, &o);
		Paint c;
		if (k < 2) {
			c = rock_paint(q, n, fl * (k ? 0.3f : 1.0f), ao, cave, edge);
			c.alb = c.alb * (k ? 0.62f : mix(0.90f, 0.40f, step01(-0.05f, -0.004f, o)));
			// 踩过的面：油亮，颜色沉
			float worn = k == 0 ? step01(-0.02f, -0.004f, o) * step01(0.5f, 0.9f, n.y) : 0.0f;
			c.alb = c.alb * mix(1.0f, 0.80f, worn * groove(q)); c.rough = mix(c.rough, 0.62f, worn); c.damp = mix(c.damp, 0.80f, worn);
		} else {
			float t = 0.165f * (1.0f + 0.55f * fbm(q * 5.0f, 3, 321) + 0.18f * gn(V(0.4f, q.y * 26.0f + gn(q * 4.0f, 327), 0.2f), 325) + 0.30f * gn(q * 46.0f, 323)) * (1.0f + 0.8f * edge) * mix(1.0f, 0.28f, cave);
			c.alb = V(1.12f, 1.0f, 0.84f) * t; c.rough = 0.90f; c.damp = 0.75f;
			cell g = worley(q * 95.0f, 313);
			c.alb = mix(c.alb, V(0.40f, 0.40f, 0.385f), 0.7f * step01(0.0f, 0.3f, gn(q * 4.0f, 329)) * step01(0.40f, 0.20f, g.f1) * (rnd(g.id) < 0.5f ? 1.0f : 0.0f) * (rnd(mixh(g.id)) < 0.6f ? 1.0f : 0.0f));
		}
		// 苔：石板缝、断口上沿、土坡上头
		float lip = step01(-0.24f, -0.05f, q.y) * step01(0.05f, 0.35f, gn(q * 3.6f, 331) + 0.25f * gn(q * 15.0f, 333) + 0.35f * cave) * (k == 2 ? 1.0f : 0.8f) * step01(0.8f, 0.4f, (k == 0 && o > -0.012f) ? 1.0f - cave * 3.0f : 0.0f);
		c.alb = mix(c.alb, V(0.095f, 0.120f, 0.060f) * (1.0f + 0.8f * gn(q * 75.0f, 335) + 0.5f * edge) * mix(1.0f, 0.35f, cave), 0.85f * lip);
		c.rough = mix(c.rough, 0.96f, 0.85f * lip);
		return c;
	};
	(void)flow;
	float w = hand(p.x);
	Paint c = w <= 0 ? one(p) : (w >= 1 ? one(p - V(LEN, 0, 0)) : blend(one(p), one(p - V(LEN, 0, 0)), w));
	if (p.y > -0.06f && n.y > 0.9f) {
		float h = wetfloor(p), t = step01(0.0022f, 0.0004f, std::fabs(h));
		c = blend(c, {V(0.030f, 0.031f, 0.030f), 0.05f, 1.0f}, t);
		c.damp = std::fmax(c.damp, step01(0.010f, 0.0f, std::fabs(h)));
	}
	return c;
}
#include "kernels.hpp"
