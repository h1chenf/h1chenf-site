// 碎石坡：山上塌下来的石头把石阶埋了，四米下去两米。头两级还露着，往下就只有碎石；人来来回回踩，踩出一溜坐实了的窝。
// 谁做的：石阶是修路的人铺的，坡是塌出来的。怎么坏的：上头的崖年年掉石头，大的滚得远，停在坡脚，小的留在坡上；一级踏步的石板叫石头撬起来，断成两截，斜插在当中。
// 影子：左边两级方方正正的台阶，往右一下子散了，全是尖的、斜的、大大小小的碎块；当中一块断成两截的大板子翘着，比谁都大，比谁都平。
#define TAME
#include "core.hpp"
#include "block.hpp"
#include "shard.hpp"
#define FLOOR_Y -2.60f
#define PLUG 0.10f
#define GULLY 0.3f
#define NICKS 40
static const float LEN = 4.0f, RISE = -2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -2.84f, -1.16f}, {4.04f, 0.42f, 2.02f}};
static const int VAR = 38;
static const float CELL = 0.0068f;
static const slab S[] = {
	{0.02f, 0.44f, -0.12f, 0.99f, 0.155f,  0.003f, 0.010f, -0.010f,  0.00f,  0.04f},
	{3.66f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.010f, 0.03f, 0.00f},
	{0.34f, 0.56f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.62f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const block BLOCK[] = {
	{V(0.640f, -0.262f, -0.010f), V(0.225f, 0.090f, 1.010f),  0.014f, 0.024f, -0.012f, 3801, 0.36f, 1, 0, 0.98f, 0.020f, 0.05f, 0.012f, 0},          // 还在的两级
	{V(0.980f, -0.446f, -0.050f), V(0.235f, 0.092f, 0.960f), -0.030f, 0.030f, -0.050f, 3802, 0.40f, 2, 0, 0.90f, 0.022f, 0.07f, 0.012f, 0.34f},
	{V(0.620f, -0.470f, 0.700f), V(0.200f, 0.105f, 0.230f), 0.100f, 0.050f, -0.060f, 3803, 0.80f, 2, 0, 0.56f, 0, 0, 0.014f, 0},                 // 底下原先垒的
	{V(2.000f, -1.010f, 0.900f), V(0.270f, 0.084f, 0.330f),  0.160f, 0.240f, -0.700f, 3804, 0.40f, 1, 0, 1.06f, 0.012f, 0.05f, 0.016f, 0.20f},          // 撬起来的那一级，断成两截，斜插着
	{V(2.420f, -1.440f, 1.030f), V(0.185f, 0.080f, 0.300f), -0.180f, 0.330f, -0.420f, 3805, 0.56f, 1, 0, 0.94f, 0.0f, 0.04f, 0.018f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), STEPS = 2;
// 人走的那一溜：头两级是石板，往下是踩出来的窝，一窝一窝往下
static inline float lane(float x) {
	if (x < 0.42f) return 0.0f; if (x < 0.84f) return -0.172f; if (x < 1.18f) return -0.354f;
	const float t = clampf((x - 1.18f) / 0.352f, 0.0f, 6.999f); const int i = (int)t; return -0.354f - 0.2351f * (i + step01(0.42f, 1.0f, t - i));
}
// 坡面：走的那一溜平着，靠里往上堆，朝镜头一路泻下去；左头让石阶挡着，没埋上
static float heap(float x, float z) {
	const float on = step01(0.95f, 1.45f, x + 0.22f * z), u = z + 0.10f * gn(V(x * 1.3f, 0.5f, z * 1.3f), 3811), base = -0.36f + clampf(x - 1.18f, -0.8f, 2.55f) * -0.668f;
	const float back = 0.50f * step01(-0.38f, -1.25f, u), fall = 0.60f * std::pow(std::fmax(u - 0.46f, 0.0f), 1.15f) * (1.0f + 0.25f * gn(V(x * 0.9f, 1.5f, 0.0f), 3812));
	const float y = base + back - fall + 0.055f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 3813);
	return mix(std::fmin(y, lane(x) - 0.10f - 0.62f * step01(0.70f, 1.30f, z)), y, on);
}
static bool sow() {
	pile P(-0.10f, 4.10f, -1.16f, 2.00f, [](float x, float z) { return heap(x, z) - 0.055f; });          // 从碎渣的面往上堆，低了小石头全埋在渣里，露出来的渣光溜溜一片
	const std::vector<float> bare = P.y;
	const auto lid = [](float x, float z) { return heap(x, z) + 0.30f; };
	const auto low = [](float x, float z) { return heap(x, z) + 0.11f; };
	int s = 1;
	// 大的：停在坡脚、坡外头，靠里高处也有两块。位置是挑的
	static const float B[][6] = {{1.62f, 1.52f, 0.285f, 0.7f, 0.20f, -0.30f}, {2.52f, 1.58f, 0.340f, -0.4f, -0.12f, 0.34f}, {3.20f, 1.44f, 0.240f, 1.9f, 0.25f, -0.20f}, {2.06f, 1.74f, 0.170f, 2.6f, 0.30f, 0.15f}, {1.22f, 1.30f, 0.180f, 0.2f, -0.20f, -0.40f}, {3.42f, 1.10f, 0.190f, -1.1f, 0.15f, 0.25f}, {2.86f, 1.05f, 0.205f, 0.9f, -0.30f, 0.45f},
		{1.55f, -0.98f, 0.260f, 0.5f, 0.15f, -0.35f}, {2.62f, -0.94f, 0.215f, -0.8f, -0.25f, 0.20f}, {3.22f, -0.90f, 0.170f, 1.4f, 0.20f, -0.30f}, {2.02f, -0.82f, 0.150f, 2.2f, 0.10f, 0.30f}};
	for (const auto& b : B) P.drop(b[0], b[1], b[2], s++, b[3], b[4], b[5], 1.0f, 0.55f, lid);
	// 走的那一溜：巴掌大的，扁着躺，顶叫脚踩平了
	for (int i = 0; i < 900; i++) {
		const float x = 1.16f + 2.50f * rnd1(i, 3821), z = -0.52f + 1.08f * rnd1(i, 3822), r = 0.045f + 0.070f * std::pow(rnd1(i, 3823), 1.5f), y = lane(x);
		if (P.at(x, z) > y - 0.030f) continue; P.drop(x, z, r, s++, 6.28f * rnd1(i, 3824), 0.30f * (rnd1(i, 3825) - 0.5f), -0.35f + 0.40f * (rnd1(i, 3826) - 0.5f), 0.80f, 0.35f, [&](float, float) { return y + 0.05f; }, y + 0.012f * (rnd1(i, 3827) - 0.4f));
	}
	// 中不溜的、小的：哪儿低往哪儿滚
	for (int i = 0; i < 4200; i++) {
		const bool mid = i < 700; const float x = 0.72f + 3.05f * rnd1(i, 3831), z = -1.12f + 3.02f * rnd1(i, 3832), out = step01(0.45f, 1.5f, z);
		if (std::fabs(z - 0.02f) < 0.50f) continue; if (x < 1.05f && z < 0.98f) continue;
		const float r = mid ? 0.075f + (0.060f + 0.085f * out) * std::pow(rnd1(i, 3833), 1.6f) : 0.030f + 0.045f * std::pow(rnd1(i, 3834), 1.7f);
		P.drop(x, z, r, s++, 6.28f * rnd1(i, 3835), 0.9f * (rnd1(i, 3836) - 0.5f), 0.9f * (rnd1(i, 3837) - 0.5f) - 0.25f, 1.0f, mid ? 0.40f : 0.25f, low);
	}
	// 还露着渣的地方，再撒一层小的：一格一格看过去，盖上了的不撒
	for (int j = 0, i = 0; j < 62; j++) for (int c = 0; c < 62; c++, i++) {
		const float x = 0.80f + 0.048f * (c + rnd1(i, 3861)), z = -1.12f + 0.048f * (j + rnd1(i, 3862)); if (x > 3.76f || z > 1.90f) continue; if (std::fabs(z - 0.02f) < 0.48f) continue; if (x < 1.05f && z < 0.98f) continue;
		const int a = std::min((int)std::lround((x - P.x0) / P.h), P.nx - 1), b = std::min((int)std::lround((z - P.z0) / P.h), P.nz - 1); if (P.at(x, z) > bare[(size_t)b * P.nx + a] + 0.012f) continue;
		P.drop(x, z, 0.022f + 0.034f * std::pow(rnd1(i, 3863), 1.5f), s++, 6.28f * rnd1(i, 3864), 1.1f * (rnd1(i, 3865) - 0.5f), 1.1f * (rnd1(i, 3866) - 0.5f) - 0.2f, 1.0f, 0.22f, low);
	}
	shard_sort(); std::fprintf(stderr, "    碎石 %d 块\n", (int)SHARDS.size()); return true;
}
static const bool SOWN = sow();
static float dig(v3) { return 0.30f; }
static float cut(v3 p) { return p.x > 0.42f && p.x < 3.70f ? std::fmax(std::fmax(std::fmin(heap(p.x, p.z), lane(p.x)) - 0.05f - p.y, 0.46f - p.x), p.x - 3.68f) : 9.0f; }
static float fines(v3 p) { return std::fmax((p.y - heap(p.x, p.z) + 0.050f + 0.016f * gn(p * 7.0f, 3841)) * 0.80f, std::fmax(0.55f - p.x, p.x - 3.80f)); }          // 石头缝里的碎渣和泥
static float extra(v3 p, int* k) { int w; const float a = shards(p, &w), b = fines(p); *k = a < b ? 31 : 32; return std::fmin(a, b); }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.02f, 0.34f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.58f, 0.020f, -0.18f, -0.44f, 1}, {1, 1.02f, 0.024f, -0.36f, -0.62f, 2}};
static inline cell grit(v3 q, int big) { return big ? worley(q * 30.0f, 3852) : worley(q * 74.0f, 3851); }
static float extra_skin(v3 p, float d, int k) {
	if (k == 31) return shard_skin(p, d);
	// 碎渣：一粒一粒带棱的小石子，大的小的混着，粒和粒当中是缝。以前是平面上点几个圆点，像胶皮
	const v3 q = p + V(gn(p * 31.0f, 3855), gn(p * 31.0f, 3856), gn(p * 31.0f, 3857)) * 0.005f; const cell g = grit(q, 0), b = grit(q, 1);
	d -= 0.0110f * (rnd(b.id) - 0.35f) * step01(0.02f, 0.16f, b.f2 - b.f1) + 0.0050f * (rnd(g.id) - 0.4f); d += 0.0065f * step01(0.15f, 0.0f, b.f2 - b.f1) + 0.0028f * step01(0.16f, 0.0f, g.f2 - g.f1);
	return d - 0.0060f * facets(q, 0.024f, 3858) - 0.0025f * facets(q, 0.010f, 3859);
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) {
	const float s = clampf((p.y - heap(p.x, p.z) + 0.10f) / 0.10f, 0.0f, 1.0f);
	if (k == 31) {
		Paint c = shard_paint(p, n, flow, cave, edge);
		const float on = foot_worn(p) * step01(0.6f, 0.9f, n.y) * step01(-0.05f, -0.02f, p.y - lane(p.x));                          // 脚踩过的：发黑，磨掉了棱
		c.alb = c.alb * mix(1.0f, 0.70f, on); c.rough = mix(c.rough, 0.62f, 0.6f * on); LEANING = 0.25f * step01(0.75f, 0.97f, n.y) * (1.0f - on); return c;
	}
	const v3 q = p + V(gn(p * 31.0f, 3855), gn(p * 31.0f, 3856), gn(p * 31.0f, 3857)) * 0.005f; const cell g = grit(q, 0), b = grit(q, 1);
	const float t = 0.088f * (0.55f + 0.95f * rnd(b.id)) * (0.75f + 0.5f * rnd(g.id)) * mix(0.40f, 1.0f, step01(0.0f, 0.17f, b.f2 - b.f1)) * mix(0.70f, 1.0f, step01(0.0f, 0.16f, g.f2 - g.f1)) * (1.0f + 0.35f * fbm(p * 5.0f, 3, 3854)) * mix(0.55f, 1.0f, s) * mix(1.0f, 0.45f, cave) * (1.0f + 0.5f * edge);
	LEANING = 0.40f * step01(0.75f, 0.97f, n.y); return {V(1.08f, 1.0f, 0.88f) * t, 0.90f, 0.45f};
}
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < STEPS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - std::fmin(ramp(p.x), lane(p.x)); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x), lane(p.x)) - 0.30f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
