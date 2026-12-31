// 泥路贰壹：路面上的雨水找着一个低处，从沿口冲下来，冲出一道深沟；沟头还在往路里啃，已经把外头那道车辙咬断了；里头那道车辙的水斜着漫过路面往沟里汇，一人长的一段冲得平平的，两道车辙到这儿都没了，过了这段才又接上。上头两股小的，斜着汇到一处，再往下就是一道，底下冲开一片扇子一样的泥。右边远远的另有一道浅的，刚起头。
// 谁做的：水。怎么坏的：一场雨啃进来一指，沟两边的土没了根，整坨整坨往下掉，还有一坨卡在沟里没下去。
// 影子：平平的路沿左边三分之一处劈开一道歪歪的大豁口，宽得要迈一步，上头分两个叉，底下摊开；别的地方都是整的。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 1.4f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.14f, 1.98f}};
static const int VAR = 96;
// 沟的走向：每股一条折线（从上往下：左右、高低），越往下越宽；两股在半坎上汇成一股
struct run_ { float x0, y0, x1, y1, w0, w1, deep0, deep1; };
static const run_ RUN[] = {
	{1.080f,  0.05f, 1.250f, -0.330f, 0.270f, 0.170f, 0.44f, 0.34f},          // 左边一股，大的
	{1.700f,  0.05f, 1.500f, -0.150f, 0.120f, 0.085f, 0.26f, 0.24f},          // 右边一股，拐了一个弯
	{1.500f, -0.15f, 1.300f, -0.360f, 0.085f, 0.120f, 0.24f, 0.28f},
	{1.260f, -0.33f, 1.360f, -0.720f, 0.150f, 0.260f, 0.32f, 0.22f},          // 汇到一处
	{2.900f,  0.05f, 2.970f, -0.300f, 0.055f, 0.060f, 0.09f, 0.07f},          // 刚起头的一道浅的
	{2.970f, -0.30f, 2.850f, -0.560f, 0.060f, 0.040f, 0.07f, 0.00f},
};
static float gully_(float x, float y) {                                       // 这儿让水啃进去多深（米）
	const float wx = x + 0.050f * gn(V(x * 2.0f, y * 5.0f, 0.5f), 9601) + 0.018f * gn(V(x * 6.0f, y * 13.0f, 0.5f), 9602); float d = 0.0f;
	for (const auto& r : RUN) {
		const float dx = r.x1 - r.x0, dy = r.y1 - r.y0, t = clampf(((wx - r.x0) * dx + (y - r.y0) * dy) / (dx * dx + dy * dy), 0.0f, 1.0f), w = mix(r.w0, r.w1, t), q = std::hypot(wx - r.x0 - t * dx, y - r.y0 - t * dy) / w;
		d = std::fmax(d, mix(r.deep0, r.deep1, t) * std::fmax(1.0f - 0.75f * std::pow(q, 1.6f), 0.0f) * step01(1.45f, 1.0f, q));          // 沟壁陡、沟底窄，是个尖底的口子，不是圆槽
	}
	return d;
}
static float head_(float x, float z);
#define MUD_BITE(p, y) (gully_((p).x, y) - 0.34f * bell((p).x - 1.36f - 0.05f * gn(V((y) * 5.0f, 0.5f, 0.5f), 9603), 0.36f) * sqr(step01(-0.48f, -0.72f, y)))
static float wash_(float x, float z);
#define MUD_MORE(x, z, y) ((y) - head_(x, z) - wash_(x, z))
#define MUD_RUT(x) (1.0f - step01(0.24f, 0.92f, x) * step01(2.80f, 1.86f, x))          // 车辙慢慢浅下去才没，不是齐头断掉
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.28f, -0.020f, -0.01f, 0.130f}, {0.62f, 0.024f, 0.02f, 0.090f}, {0.86f, 0.010f, 0.02f, 0.070f}, {1.80f, 0.030f, 0.03f, 0.080f}, {1.98f, -0.026f, -0.03f, 0.150f}, {2.48f, 0.014f, 0.00f, 0.110f}, {3.10f, -0.018f, -0.01f, 0.130f}, {3.44f, 0.026f, 0.02f, 0.090f}, {3.80f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static float head_(float x, float z) {                                        // 沟头往路里啃：各有一条越来越浅的尖底槽，从沿口伸进来，斜着；左边那面坡正对着逆光
	float d = 0.0f; static const float H[3][6] = {{1.080f, 0.26f, 0.30f, 0.360f, 0.300f, 0.72f}, {1.700f, -0.30f, 0.50f, 0.230f, 0.150f, 0.56f}, {2.900f, 0.14f, 0.82f, 0.120f, 0.090f, 0.34f}};          // 沿口在哪、往里走偏多少、啃到哪儿、多深、多宽、多长
	for (const auto& h : H) { const float in = 1.0f - z, t = sat(in / h[5]), c = x - h[0] - h[1] * in - 0.040f * gn(V(z * 6.0f, h[0], 0.5f), 9604) - 0.012f * gn(V(z * 17.0f, h[0], x * 9.0f), 9605), w = h[4] * (1.0f - 0.40f * t); d = std::fmax(d, h[3] * (1.0f - t * t) * std::fmax(1.0f - 0.92f * std::pow(std::fabs(c) / w, 1.25f), 0.0f)); }
	return d * step01(0.28f, 0.42f, z);
}
// 里头那道车辙的水漫过路面往沟里汇：两股浅浅的，弯着，不到四厘米深，不绊脚
static float wash_(float x, float z) {
	static const float W[5][6] = {{2.300f, -0.460f, 1.780f, -0.180f, 0.120f, 0.024f}, {1.780f, -0.180f, 1.420f, 0.060f, 0.130f, 0.032f}, {1.420f, 0.060f, 1.180f, 0.420f, 0.140f, 0.040f}, {0.480f, -0.440f, 0.860f, -0.080f, 0.100f, 0.022f}, {0.860f, -0.080f, 1.060f, 0.420f, 0.110f, 0.032f}};
	const float a = x + 0.060f * gn(V(x * 2.3f, 0.5f, z * 2.3f), 9606), b = z + 0.050f * gn(V(x * 2.9f, 3.5f, z * 2.9f), 9607); float d = 0.0f;
	for (const auto& w : W) { const float dx = w[2] - w[0], dz = w[3] - w[1], t = clampf(((a - w[0]) * dx + (b - w[1]) * dz) / (dx * dx + dz * dz), 0.0f, 1.0f), q = std::hypot(a - w[0] - t * dx, b - w[1] - t * dz) / w[4]; d = std::fmax(d, w[5] * std::fmax(1.0f - q * q, 0.0f)); }
	return d;
}
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.290f, -0.560f, 1.060f), V(0.090f, 0.054f, 0.070f),  0.300f, 0.200f,  0.240f, 9611, 0.84f, 2, 0, 0.74f, 0, 0, 0, 0},                   // 沟里冲出来的石头
	{V(1.480f, -0.665f, 1.400f), V(0.105f, 0.050f, 0.078f), -0.400f, 0.180f, -0.100f, 9612, 0.82f, 2, 0, 0.80f, 0, 0, 0, 0},
	{V(1.140f, -0.690f, 1.500f), V(0.070f, 0.040f, 0.056f),  0.700f, 0.120f,  0.080f, 9613, 0.86f, 1, 0, 0.72f, 0, 0, 0, 0},
	{V(1.640f, -0.705f, 1.620f), V(0.056f, 0.032f, 0.044f),  0.200f, 0.100f, -0.080f, 9614, 0.88f, 1, 0, 0.76f, 0, 0, 0, 0},
	{V(1.360f, -0.700f, 1.700f), V(0.042f, 0.028f, 0.036f), -0.900f, 0.080f,  0.060f, 9615, 0.88f, 1, 0, 0.70f, 0, 0, 0, 0},
	{V(0.860f, -0.715f, 1.460f), V(0.036f, 0.024f, 0.030f),  0.500f, 0.060f,  0.050f, 9616, 0.88f, 1, 0, 0.66f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
// 整坨掉下来的土：一坨卡在汇口那儿，两坨摔在坎脚
struct sod_ { v3 at, r; float roll; int seed; };
static const sod_ SOD[] = {{V(1.245f, -0.345f, 0.930f), V(0.115f, 0.075f, 0.090f), 0.40f, 9621}, {V(1.820f, -0.640f, 1.380f), V(0.140f, 0.080f, 0.110f), -0.24f, 9622}, {V(0.760f, -0.665f, 1.340f), V(0.105f, 0.062f, 0.085f), 0.30f, 9623}};
static float sods(v3 p) {
	float d = 0.3f;
	for (const auto& s : SOD) { const v3 g = p - s.at; const float far = len(g) - s.r.x * 1.3f; if (far > 0.10f) { d = std::fmin(d, far); continue; }
		const v3 q = into(g, 0.3f, 0.1f, s.roll), w = q + V(gn(q * 7.0f + V(s.seed, 0, 0), 9624), gn(q * 7.0f + V(s.seed, 0, 0), 9625), gn(q * 7.0f + V(s.seed, 0, 0), 9626)) * 0.030f;
		const float e = (std::pow(std::pow(std::fabs(w.x / s.r.x), 3.2f) + std::pow(std::fabs(w.y / s.r.y), 3.2f) + std::pow(std::fabs(w.z / s.r.z), 3.2f), 1.0f / 3.2f) - 1.0f) * s.r.y;
		d = std::fmin(d, e + 0.022f * facets(q + V(s.seed, 0, 0), 0.070f, 9627) + 0.008f * gn(q * 22.0f, 9628)); }
	return d;
}
static float extra(v3 p, int* k) { *k = 2; float d = sods(p); if (p.y < -0.32f && p.z > 0.8f) d = std::fmin(d, fallen_mud(p)); return d; }
#define BOTTOM(p) (-0.30f - 0.165f * ((p).z + 1.1f))
#include "mudroad.hpp"
