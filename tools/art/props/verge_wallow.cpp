// 路前头的地，第二十件：牲口踩烂的塘边。原先一个小水塘，牲口天天从左后头那条踩出来的道下来喝水，塘边踩成一圈烂泥，全是坑，坑里汪着水；当中一块矮石台斜着伸进水里，牲口踩着它下水；塘那头的烂泥里歪着半截拴绳子的桩。
// 谁做的：过路的牲口，和赶牲口的人。怎么坏的：没人来了，塘缩下去一圈，露出一道一道干水印；踩出来的坑硬了，留在那儿。
// 影子：右边一汪不圆的亮水，水边一圈黑乎乎高高低低的烂泥，坑里零零碎碎地亮；左后头一条踩凹了的道斜着下来。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 118;
#define VERGE_TOP -0.12f
#define POND_LEAST 0.026f                                              // 浅坑里的水不算：坑坑都汪着水，看着像一张网
#include "verge.hpp"
#include "crag.hpp"
#include "strand.hpp"
static const trail R = {{0.70f, 0, 1.60f}, {1.10f, 0, 2.60f}, {1.75f, 0, 3.55f}, {2.70f, 0, 4.35f}, {3.70f, 0, 5.00f}, {4.60f, 0, 5.50f}};          // 踩出来的那条道
static const float POOL = -0.826f;
// 斜着伸进水里的一块矮石台，牲口踩着它下水。圆的不行：一大两小的圆石头挤着，像趴着的海兽
static const crag ROCK[] = {
	{V(3.640f, -0.860f, 6.640f), 1.12f, V(0.22f, 0.96f, 0.15f), 0.095f, 0.050f, 81, {{0.22f, 0.96f, 0.15f, 0.215f}, {-0.95f, 0.12f, 0.28f, 0.700f}, {-0.14f, 0.10f, 0.985f, 0.400f}, {0.93f, 0.16f, 0.32f, 0.930f}, {0.12f, 0.10f, -0.99f, 0.360f}, {-0.52f, 0.52f, 0.68f, 0.470f}, {0.0f, -1.0f, 0.0f, 0.36f}}, 7, 0.045f, 0.018f},
	{V(2.560f, -0.850f, 7.120f), 0.44f, V(-0.30f, 0.90f, 0.30f), 0.080f, 0.040f, 82, {{-0.30f, 0.90f, 0.30f, 0.130f}, {-0.90f, 0.10f, -0.42f, 0.210f}, {0.24f, 0.12f, 0.96f, 0.190f}, {0.94f, 0.20f, -0.20f, 0.250f}, {-0.10f, 0.10f, -0.99f, 0.200f}, {0.0f, -1.0f, 0.0f, 0.25f}}, 6, 0.030f, 0.014f},
};
static const int ROCKS = sizeof(ROCK) / sizeof(ROCK[0]);
static float shore(float x, float z) {                                                    // 离塘边多远，正的 = 水里（米）
	const float u = (x - 5.25f) * 0.94f + (z - 6.75f) * 0.34f, v = -(x - 5.25f) * 0.34f + (z - 6.75f) * 0.94f;
	return 1.0f - std::hypot(u / 2.05f, v / 1.80f) + 0.17f * gn(V(x * 0.62f, 0.5f, z * 0.62f), 12801) + 0.10f * gn(V(x * 1.5f, 0.5f, z * 1.5f), 12802);
}
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.4f, 3.5f, z * 1.4f), 12808), v = z + 0.24f * gn(V(x * 1.4f, 6.5f, z * 1.4f), 12808);
	const float n = gn(V(u * 1.20f, 0.5f, v * 1.00f), 12809) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.6f), 12818) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 12819);
	return step01(0.03f, 0.23f, n) * (0.48f + 0.9f * sat(n));
}
static float mire(float x, float z) {                                                     // 踩得多烂，0 到 1：塘边一圈，靠路那半边最烂
	float s; const float a = std::fabs(R.at(x, z, &s)), g = shore(x, z);
	return std::fmax(step01(0.55f, 0.20f, std::fabs(g + 0.24f)) * mix(0.45f, 1.0f, step01(7.6f, 5.4f, z)), step01(0.62f, 0.30f, a) * step01(0.3f, 1.4f, s) * 0.85f) * step01(1.5f, 2.2f, z);
}
// 一个一个蹄子坑：牛蹄是两瓣的，当中一道泥棱，踩进去往前一滑，后头挤起来一撮泥。坑的大小深浅差得多，有的叠着有的空着一大片；
// 别铺匀了：差不多大的椭圆坑一个挨一个、四边都鼓着边，凑近看像一张网、像蜂窝
static float hoof(float x, float z, float* rim) {
	float d = 0; *rim = 0;
	for (int k = 0; k < 2; k++) {
		const float c = k ? 0.23f : 0.37f, gx = x / c + 17.3f * k, gz = z / c + 9.1f * k; const int i0 = (int)std::floor(gx), j0 = (int)std::floor(gz);
		for (int i = i0 - 1; i <= i0 + 1; i++) for (int j = j0 - 1; j <= j0 + 1; j++) {
			const int h = (i + 512) * 1031 + (j + 512) * 57 + k * 7919; const float px = (i + 0.10f + 0.8f * rnd1(h, 12821)) * c - 17.3f * k * c, pz = (j + 0.10f + 0.8f * rnd1(h, 12822)) * c - 9.1f * k * c;
			if (rnd1(h, 12820) > (k ? 0.40f : 0.52f) + 0.75f * gn(V(px * 1.3f, k + 0.5f, pz * 1.3f), 12827)) continue;                                          // 一片踩得密，一片没几个
			const float t = (rnd1(h, 12828) < 0.6f ? 0.9f : 4.0f) + 2.2f * (rnd1(h, 12823) - 0.5f), ex = x - px + 0.016f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 12829), ez = z - pz + 0.016f * gn(V(x * 9.0f, 3.5f, z * 9.0f), 12829), u = ex * std::cos(t) + ez * std::sin(t), v = -ex * std::sin(t) + ez * std::cos(t);
			const float r = (k ? 0.050f : 0.074f) * (0.65f + 0.85f * rnd1(h, 12824)), side = std::fabs(v) - 0.40f * r, e = std::hypot(u / ((u > 0 ? 1.55f : 1.10f) * r), side / (0.56f * r)) + 0.26f * gn(V(x * 13.0f, 0.5f, z * 13.0f), 12825);      // 两瓣
			const float deep = 0.25f + 0.75f * rnd1(h, 12826), cleft = 1.0f - 0.55f * step01(0.30f * r, 0.0f, std::fabs(v)) * step01(-0.4f * r, 0.5f * r, u);
			d = std::fmax(d, step01(1.12f, 0.45f, e) * deep * cleft); *rim = std::fmax(*rim, bell(e - 1.35f, 0.26f) * step01(0.1f, -0.9f, u / r) * step01(0.0f, 0.35f, gn(V(x * 5.0f, 2.5f, z * 5.0f), 12830) + 0.15f) * deep);      // 泥只往后头挤
		}
	}
	return d;
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z), g = shore(x, z), m = mire(x, z); float s; const float a = std::fabs(R.at(x, z, &s));
	y += far * (0.045f * gn(V(x * 0.60f, 0.5f, z * 0.46f), 12803) + 0.022f * gn(V(x * 1.7f, 0.5f, z * 1.3f), 12804)) + far * 0.100f * tufts(x, z) * (1.0f - m) * step01(0.0f, -0.35f, g) * (1.0f - 0.80f * step01(6.8f, 8.0f, z) * step01(2.6f, 3.6f, x));          // 塘前头草矮，不然把水挡在后头
	y -= far * 0.110f * step01(0.60f, 0.20f, a) * step01(0.1f, 1.2f, s) * step01(5.4f, 4.4f, s);          // 踩凹了的道
	// 塘：慢慢斜下去；一圈一圈干水印，后退一次留一道
	const float bowl = POOL + 0.012f - 0.20f * std::fmax(g, -0.02f) - 0.105f * std::fmin(g, 0.0f) + 0.010f * std::sin(g * 26.0f) * step01(-0.05f, -0.15f, g) * step01(-0.75f, -0.45f, g) + 0.016f * gn(V(x * 1.9f, 0.5f, z * 1.9f), 12805);
	y = mix(y, bowl, far * step01(-0.95f, -0.45f, g));
	float rim; const float h = hoof(x, z, &rim); const float churn = 0.040f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 12806) + 0.026f * (0.5f - 2.0f * std::fabs(gn(V(x * 5.2f, 0.5f, z * 5.2f), 12807))) + 0.012f * gn(V(x * 11.0f, 0.5f, z * 11.0f), 12831);          // 翻起来的泥块子
	y += far * m * (0.030f * rim - 0.074f * h + churn) * step01(0.30f, 0.0f, g);
	y += 0.150f * bell(std::hypot((x - 1.45f) / 1.15f, (z - 8.30f) / 1.45f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 12811), 0.82f) + 0.080f * bell(std::hypot((x - 7.15f) / 0.75f, (z - 3.25f) / 0.95f) + 0.22f * gn(V(x * 1.3f, 4.5f, z * 1.3f), 12811), 0.80f);
	return y;
}
static float WATER(float x, float z) { return shore(x, z) > -0.55f && z > 1.7f ? POOL : -9.0f; }
static const float STONE_LIT = 0.74f;
#define STONE_DIM 0.55f
#define HUSH_ROCK 1
static float BRIGHT(float x, float z) { return std::fmax(step01(-0.08f, 0.06f, shore(x, z)), 0.45f * mire(x, z)); }
static float SPARED(float x, float z) { return 0.5f * mix(1.0f, 0.3f, tufts(x, z)) * (1.0f - 0.85f * mire(x, z)) * step01(0.0f, -0.3f, shore(x, z)); }
static mixes TILT(float x, float z) {
	const float g = shore(x, z), m = mire(x, z); mixes q{0.0f, 0.0f, 0.0f};
	q.sod = 0.32f * step01(0.35f, 0.05f, m) * step01(-0.45f, -0.7f, g) - 0.9f * m - 0.5f * step01(-0.55f, -0.30f, g) - 0.25f * step01(2.0f, 1.5f, z); q.grit = -0.10f; q.litter = 0.16f * bell(g + 0.42f, 0.05f) - 0.03f; q.bar = 0.55f * m + 0.4f * step01(-0.5f, -0.3f, g);
	return q;
}
static void STONES(std::vector<block>& q) {
	for (int i = 0; i < 44; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 12840), z = 1.75f + 8.1f * rnd1(i, 12841), r = (0.024f + 0.074f * std::pow(rnd1(i, 12842), 2.4f)); const float g = shore(x, z); if (g > 0.05f) continue;
		drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 12843)), r * (0.55f + 0.3f * rnd1(i, 12844)), r), 6.28f * rnd1(i, 12845), 0.4f * (rnd1(i, 12846) - 0.5f), 0.4f * (rnd1(i, 12847) - 0.5f), 12850 + i, 0.34f + 0.25f * rnd1(i, 12848), 0.65f + 0.3f * rnd1(i, 12849), 1.0f, 2, 0.0f);
	}
}
// 塘那头的绳桩：歪着，头上磨秃了，挂着一截绳，绳子泡进水里。别挨着那块斜石台：立在石台尖上，远看像一头趴在水里的犀牛
static const v3 T1[] = {V(6.750f, -0.900f, 4.940f), V(6.655f, -0.660f, 4.900f), V(6.510f, -0.420f, 4.830f)};
static const v3 T2[] = {V(6.640f, -0.640f, 4.950f), V(6.520f, -0.715f, 5.080f), V(6.330f, -0.772f, 5.220f), V(6.080f, -0.800f, 5.400f), V(5.840f, -0.828f, 5.620f)};
static const strand STRAND[] = {{T1, 3, 0.042f, 0.036f, 11, 12871}, {T2, 5, 0.010f, 0.009f, 11, 12872}};
static const bool STRUNG = (string_up(STRAND, 2, 0.20f), true);
// 桩头是断的：斜着劈掉一块，茬子一丝一丝的。圆头的看着像根手指头；劈成两瓣的像两只耳朵，桩就成了个小人
static float stake(v3 p, const on_cord& o) {
	if (o.which != 0 || p.y < -0.66f) return o.d;
	const float split = p.y + 0.492f - 0.85f * (p.x - 6.560f) - 0.30f * (p.z - 4.850f) + 0.040f * gn(V(p.x * 52.0f, p.y * 2.5f, p.z * 52.0f), 12881) + 0.016f * gn(V(p.x * 120.0f, p.y * 4.0f, p.z * 120.0f), 12882);
	return smax(o.d, split, 0.003f);
}
static float extra(v3 p, int* k) { const float w = stake(p, cords(p)), d = crags(p, ROCK, ROCKS); *k = w < d ? 11 : 4; return std::fmin(d, w); }
static inline float bed_(v3 p) { int w = 0; crags(p, ROCK, ROCKS, &w); const crag& c = ROCK[w]; return dot(p - c.at, norm(c.bed)) + 0.012f * gn(p * 1.7f, 12880); }
#define ROCK_BED(p) bed_(p)
#define ROCK_LIP(p) (-0.42f - (p).y)
#define ROUGH_PITS 0.25f
static float extra_skin(v3 p, float d, int) { const on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { const on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "verge_skin.hpp"
