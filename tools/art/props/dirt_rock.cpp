// 泥路拾叁：泥薄了，底下的老山石露出来一大片，路就从石头上走过去。车轮碾了多少年，在石头上碾出来两道浅槽，槽里汪着水；朝镜头那头石层一层一层断开，三层，各断各的，层面往右沉。
// 谁做的：没人做，石头本来就在那儿，车辙是一年一年磨出来的。怎么坏的：最外头那一层沿着缝掰下去两大片，一片还靠在底下，一片摔碎了。
// 影子：路沿当中换成一段又硬又直的石头边，底下薄一层厚一层地错开，往右越来越低；二层右边掉了一大块，剩个黑窝。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.9f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.78f, -1.16f}, {4.04f, 0.14f, 1.78f}};
static const int VAR = 79;
static inline float bare_(float x, float z) { return step01(0.62f, 1.02f, x + 0.16f * gn(V(z * 1.7f, 0.5f, 0.5f), 8601) + 0.05f * gn(V(z * 6.0f, 0.5f, 0.5f), 8602)) * step01(3.36f, 2.98f, x + 0.18f * gn(V(z * 1.5f, 3.5f, 0.5f), 8603) + 0.05f * gn(V(z * 6.0f, 3.5f, 0.5f), 8604)); }          // 露着石头的那一片
#define MUD_RUT(x) (1.0f - 0.80f * step01(0.80f, 1.20f, x) * step01(3.20f, 2.80f, x))
#define MUD_MORE(x, z, y) ((y) - 0.045f * bare_(x, z) + 0.030f * bare_(x, z) * step01(0.05f, 0.35f, gn(V((x) * 1.6f, 0.5f, (z) * 1.9f), 8605)))
#define MUD_BITE(p, y) (0.16f * step01(0.80f, 1.10f, (p).x) * step01(3.20f, 2.90f, (p).x) * step01(-0.66f, -0.56f, y))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.24f, -0.026f, -0.02f, 0.150f}, {0.52f, 0.030f, 0.02f, 0.080f}, {0.80f, 0.010f, 0.02f, 0.070f}, {3.12f, 0.020f, 0.02f, 0.070f}, {3.34f, -0.030f, -0.03f, 0.160f}, {3.62f, 0.028f, 0.02f, 0.085f}, {3.82f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x) * (1.0f - 0.7f * bare_((p).x, (p).z)))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.300f, -0.560f, 1.400f), V(0.260f, 0.048f, 0.170f),  0.180f,  0.420f, -0.110f, 8611, 0.56f, 3, 0, 0.84f, 0, 0, 0.012f, 0.18f},          // 掰下来、斜靠在底下的那片
	{V(2.640f, -0.640f, 1.460f), V(0.180f, 0.050f, 0.120f), -0.350f,  0.160f,  0.090f, 8612, 0.62f, 3, 0, 0.78f, 0, 0, 0.012f, 0},              // 摔碎了的
	{V(2.960f, -0.665f, 1.540f), V(0.090f, 0.042f, 0.070f),  0.600f,  0.120f, -0.100f, 8613, 0.80f, 2, 0, 0.74f, 0, 0, 0.010f, 0},
	{V(2.380f, -0.680f, 1.580f), V(0.052f, 0.032f, 0.042f), -0.800f,  0.080f,  0.080f, 8614, 0.86f, 2, 0, 0.68f, 0, 0, 0, 0},
	{V(1.760f, -0.690f, 1.520f), V(0.066f, 0.034f, 0.050f),  0.300f,  0.100f,  0.050f, 8615, 0.86f, 1, 0, 0.66f, 0, 0, 0, 0},
	{V(0.500f, -0.340f, 0.920f), V(0.066f, 0.040f, 0.054f),  0.500f,  0.050f,  0.080f, 8616, 0.88f, 2, 0, 0.58f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float rut(float x, float z, float* edge); static inline float rut_z(float x, int k);
// 石层：层面往右沉、往镜头这边微微低；每一层自己断在哪儿、断面朝哪儿都不一样
static inline float bed_(v3 p) { return p.y + 0.105f * (p.x - 2.0f) + 0.030f * p.z + 0.012f * gn(p * V(1.7f, 0.5f, 1.7f), 8621); }
static const float TOP[4] = {-0.022f, -0.138f, -0.360f, -0.445f}, OUT[4] = {1.030f, 1.110f, 1.070f, 1.200f};
struct seam_t { float x, lean, gap; };                                                                     // 石层里的断缝：在哪儿、往哪边歪、张开多宽
static const seam_t JT[4][4] = {{{1.480f, 0.55f, 0.020f}, {2.700f, -0.70f, 0.006f}, {9, 0, 0}, {9, 0, 0}}, {{1.060f, -0.45f, 0.010f}, {2.180f, 0.80f, 0.030f}, {2.940f, 0.30f, 0.008f}, {9, 0, 0}}, {{1.760f, -0.30f, 0.009f}, {3.060f, 0.60f, 0.022f}, {9, 0, 0}, {9, 0, 0}}, {{1.240f, 0.40f, 0.012f}, {2.420f, -0.50f, 0.016f}, {9, 0, 0}, {9, 0, 0}}};
static const float BACK[4][5] = {{0.000f, 0.055f, -0.020f, 0, 0}, {-0.020f, 0.050f, -0.170f, -0.010f, 0}, {0.030f, -0.055f, 0.010f, 0, 0}, {-0.050f, 0.060f, -0.030f, 0, 0}};   // 每一段比旁边的探出来还是缩进去；二层右边那段掉了，剩个黑窝
static const float TURN[4][5] = {{0.10f, -0.13f, 0.09f, 0, 0}, {-0.16f, 0.12f, 0.05f, -0.14f, 0}, {0.12f, -0.08f, 0.17f, 0, 0}, {-0.09f, 0.14f, -0.12f, 0, 0}};
static float ledge(v3 p) {
	// 越往下露得越宽：石头是从土里长出来的，泥只盖着它的两头
	const float y0 = std::fmin(p.y, 0.0f), side = std::fmax(0.90f + 0.60f * y0 + 0.13f * gn(V(0.4f, p.y * 4.0f, p.z * 1.6f), 8622) + 0.05f * gn(V(0.4f, p.y * 11.0f, p.z * 6.0f), 8623) - p.x, p.x - 3.10f + 0.66f * y0 - 0.14f * gn(V(0.8f, p.y * 4.0f, p.z * 1.6f), 8624) - 0.05f * gn(V(0.8f, p.y * 11.0f, p.z * 6.0f), 8625));
	if (side > 0.20f) return side;
	const v3 w = p + V(gn(p * 2.3f, 8626), 0.0f, gn(p * 2.3f, 8627)) * 0.030f; const float b = bed_(p); float best = 0.3f;
	for (int i = 0; i < 4; i++) {
		const float bot = i < 3 ? TOP[i + 1] - 0.030f : -1.0f; if (b > TOP[i] + 0.12f || b < bot - 0.12f) continue;
		float near = 9.0f, gap = 0.0f, from = 0.55f, to = 3.5f; int k = 0;
		for (int j = 0; j < 4 && JT[i][j].x < 8.0f; j++) { const float x = JT[i][j].x + JT[i][j].lean * (b - TOP[i] + 0.08f) + 0.018f * gn(V(p.y * 14.0f, i * 3.0f + j, p.z * 3.0f), 8628), e = w.x - x; if (e > 0.0f) { k = j + 1; from = x; } else to = std::fmin(to, x); if (std::fabs(e) < near) { near = std::fabs(e); gap = JT[i][j].gap; } }
		const float mid = 0.5f * (from + to);
		float z = w.z - (OUT[i] + BACK[i][k] + TURN[i][k] * (w.x - mid) + 0.050f * gn(V(p.x * 1.3f, i * 2.7f, 0.5f), 8629)) + (0.16f + 0.10f * rnd1(k + 9 * i, 8630)) * std::fmax(TOP[i] - b, 0.0f);
		z += 0.030f * std::fmax(chips(V(0.55f * p.x + 0.5f * p.y, 1.5f * p.y - 0.25f * p.x, p.z), 0.260f, 8631 + i), 0.0f) + 0.014f * gn(V(2.1f * p.x + 1.7f * p.y, 4.6f * p.y - 1.3f * p.x, 2.3f * p.z + 0.9f * p.x), 8635);
		// 石层里头再分两三个厚薄不一的小层：一层探出来一点，一层缩进去一点。细缝不在形里挖（跟格子斜着碰，会断成一排点），交给贴图去画
		const float l = (b + 0.022f * gn(V(p.x * 0.8f, i * 1.3f, 0.5f), 8640)) * 7.5f + 0.40f * gn(V(p.x * 0.6f, i * 2.1f, 0.5f), 8645); const int m = (int)std::floor(l); const float g = l - m;
		const auto out_ = [&](int n) { return rnd1(n, 8641 + i) * step01(-0.35f, 0.25f, gn(V(p.x * 0.7f + 3.1f * n, n * 1.7f, 0.5f), 8642)); };          // 上下两层各算各的再过渡，不然交界的地方会跳一下
		z += 0.070f * mix(out_(m), out_(m + 1), step01(0.66f, 1.0f, g));
		z += (0.02f + 3.0f * gap) * bell(near, 0.6f * gap + 0.004f) * step01(0.70f, 0.90f, p.z);                                  // 竖缝：有的张着嘴，有的只是一道线
		float d = smax(z * 0.92f, b - TOP[i] - 0.006f * gn(p * V(6.0f, 1.0f, 6.0f), 8637), 0.016f); d = smax(d, bot - b, 0.010f);
		best = std::fmin(best, d);
	}
	// 顶上那一层：两道车辙磨下去的槽，人走的当中也磨低了一点
	float e, r = rut(p.x, p.z, &e); (void)e; const float worn = 0.020f * bell(p.z - rut_z(p.x, 0), 0.075f) + 0.024f * bell(p.z - rut_z(p.x, 1), 0.075f) + 0.008f * bell(p.z - 0.05f, 0.20f); (void)r;
	best = smax(best, p.y + 0.026f + 0.034f * std::fmax(p.z, -0.4f) * 0.6f + worn - 0.016f * gn(V(p.x * 1.9f, 0.5f, p.z * 2.3f), 8638) - 0.005f * gn(V(p.x * 8.0f, 0.5f, p.z * 8.0f), 8639), 0.020f);
	return smax(best, side, 0.04f);
}
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) { *k = 4; float d = ledge(p); if (p.y < -0.32f && p.z > 0.8f && (p.x < 0.9f || p.x > 3.1f)) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } } return d; }
#define ROCK_BED(p) bed_(p)
#define ROCK_LIP(p) (-0.03f - bed_(p))
#define ROUGH_PITS 0.30f
#define OTHER_WALK(p) ((p).y > -0.10f && (p).z < 0.95f ? (p).y + 0.030f : -0.5f)
#include "mudroad.hpp"
