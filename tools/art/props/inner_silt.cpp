// 路里头那半边，肆：后头坡上冲下来的泥。一场雨，泥水从坡脚的豁口涌出来，摊成一大一小两瓣，盖住了三四块石板，水退了，泥留在路上。
// 谁做的：雨。怎么坏的：没坏，没人扫。泥当中又让后来的水冲出一条弯弯的小沟，沟里还走着一线水；泥边上一溜落叶和细枝。
// 影子：路面当中一片平平的、软软的坡，从后头斜着淌到人脚边，边子圆，比石板高出一指；石板的角东露一个西露一个。
static const int VAR = 161;
#include "inner.hpp"
static const trail BIG{V(4.55f, 0, -4.10f), V(4.35f, 0, -3.45f), V(3.85f, 0, -2.85f), V(3.25f, 0, -2.30f), V(2.90f, 0, -1.78f), V(2.72f, 0, -1.38f)};       // 大的那瓣，走到哪儿
static const trail SMALL{V(4.80f, 0, -4.10f), V(5.10f, 0, -3.40f), V(5.55f, 0, -2.80f), V(5.95f, 0, -2.25f)};
static const trail RILL{V(4.60f, 0, -4.10f), V(4.42f, 0, -3.50f), V(4.05f, 0, -3.10f), V(3.92f, 0, -2.72f), V(3.42f, 0, -2.42f), V(3.22f, 0, -2.05f), V(2.80f, 0, -1.72f), V(2.58f, 0, -1.42f)};
// 一瓣泥：离芯子多远、走了多远；边上一道圆圆的坎，芯子厚
static inline float lobe(const trail& T, float x, float z, float w0, float w1, float grow_, int seed) {
	float s; const float d = std::fabs(T.at(x, z, &s)), t = sat(s / T.end()), w = mix(w0, w1, std::pow(t, grow_)) * (1.0f + 0.30f * gn(V(x * 1.5f, 0.5f, z * 2.2f), seed) + 0.12f * gn(V(x * 4.5f, 0.5f, z * 6.0f), seed + 1));
	const float past = std::fmax(s - T.end() + 0.02f, 0.0f); (void)past; return 1.0f - d / w;                                        // 1 芯子上，0 边上，负的外头
}
static inline float mudflow(float x, float z, float* in) {
	const float a = lobe(BIG, x, z, 0.42f, 1.02f, 0.8f, 16101), b = lobe(SMALL, x, z, 0.34f, 0.62f, 0.8f, 16103), m = std::fmin(std::fmax(a, b), (-1.215f - z + 0.055f * gn(V(x * 2.2f, 0.5f, 0.5f), 16105) + 0.020f * gn(V(x * 8.0f, 0.5f, 0.5f), 16106)) / 0.40f); if (in) *in = m;      // 泥的头停在头一排石板上，别漫过前沿
	if (m <= 0.0f) return 0.0f;
	const float back = step01(-1.4f, -3.3f, z); return (0.020f + 0.014f * back) * step01(0.0f, 0.055f, m) + (0.020f + 0.055f * back) * step01(0.0f, 0.9f, m);
}
static float LAND(float x, float z, float y) {
	const float in = step01(-2.30f, -3.00f, z), n = gn(V(x * 0.8f, 0.5f, z * 1.5f), 16111), m = gn(V(x * 2.3f, 0.5f, z * 3.0f), 16112);
	y += in * (0.030f * n + 0.022f * m) + hump(x, z, 1.70f, -3.06f, 0.95f, 0.38f, 0.075f) + hump(x, z, 3.10f, -3.12f, 0.55f, 0.32f, 0.060f) + hump(x, z, 6.85f, -3.06f, 0.85f, 0.40f, 0.085f) + hump(x, z, 5.85f, -3.20f, 0.45f, 0.28f, 0.050f);
	float k; const float f = mudflow(x, z, &k); if (k > 0.0f) y = std::fmax(y, mix(y, -0.006f, step01(0.0f, 0.06f, k)) + f);          // 泥盖在石板上头：从石板面算起
	float s; const float r = std::fabs(RILL.at(x, z, &s)), wide = 0.13f + 0.06f * gn(V(s * 1.9f, 0.5f, 0.5f), 16114);      // 后来的水冲出来的小沟：后头深、窄，越往外越浅越散，断成几汪
	y -= (0.012f + 0.034f * step01(-1.9f, -3.2f, z)) * step01(wide, 0.0f, r + 0.045f * gn(V(x * 5.0f, 0.5f, z * 6.0f), 16113)) * step01(0.05f, 0.24f, k) * mix(1.0f, step01(-0.30f, 0.30f, gn(V(s * 2.3f, 0.5f, 0.5f), 16115)), step01(-2.6f, -2.0f, z));
	return y;
}
static float SPARED(float x, float z) { float k; mudflow(x, z, &k); return 0.5f * step01(-2.0f, -2.6f, z) + 0.35f * step01(0.0f, 0.2f, k); }
static mixes TILT(float x, float z) {
	float k; mudflow(x, z, &k); const float on = step01(0.0f, 0.05f, k), in = step01(-2.2f, -2.9f, z); mixes m{0, 0, 0};
	m.sod = (-0.12f + 0.34f * in) * (1.0f - on) - 0.6f * on; m.grit = (0.10f * (1.0f - in) - 0.06f) * (1.0f - on) - 0.3f * on; m.litter = -0.06f + 0.10f * in + 0.34f * bell(k + 0.02f, 0.06f); m.bar = 0.90f * on; return m;
}
static float BRIGHT(float x, float z) { float k; mudflow(x, z, &k); return 0.18f + 0.30f * step01(0.05f, 0.4f, k); }
static void STONES(std::vector<block>& q) {
	static const float A[9][6] = {{0.030f, 0.860f, -1.760f, 0.002f, 0.004f, 0.006f}, {0.905f, 1.900f, -1.780f, 0.004f, -0.004f, 0.002f}, {1.945f, 2.640f, -1.735f, -0.006f, 0.008f, 0.012f}, {2.690f, 3.700f, -1.785f, 0.000f, 0.004f, 0.006f}, {3.745f, 4.380f, -1.750f, 0.012f, -0.014f, -0.008f}, {4.425f, 5.360f, -1.780f, 0.003f, 0.006f, 0.008f}, {5.405f, 6.020f, -1.740f, -0.010f, 0.012f, 0.014f}, {6.065f, 7.180f, -1.790f, 0.002f, -0.004f, 0.004f}, {7.225f, 7.970f, -1.760f, 0.005f, 0.004f, 0.000f}};
	for (int i = 0; i < 9; i++) flag(q, A[i][0], A[i][1], A[i][2], -1.135f, A[i][3], A[i][4], A[i][5], 0.012f * (rnd1(i, 16121) - 0.5f), 16130 + i, i % 3 == 2 ? 2 : 1, 0.94f + 0.12f * rnd1(i, 16122), i == 1 ? 0.010f : 0.0f, i == 7 ? -0.24f : 0.0f);
	flag(q, 0.420f, 1.380f, -2.420f, -1.840f, -0.002f, 0.010f, 0.020f, 0.014f, 16141, 2, 0.95f);
	flag(q, 1.430f, 2.200f, -2.440f, -1.860f, 0.012f, 0.026f, 0.030f, -0.030f, 16142, 2, 0.98f);
	flag(q, 2.660f, 3.300f, -2.390f, -1.830f, 0.030f, 0.070f, 0.050f, 0.090f, 16143, 3, 0.94f);                    // 泥里露着一个角
	flag(q, 4.560f, 5.300f, -2.430f, -1.850f, 0.024f, -0.060f, 0.040f, -0.060f, 16144, 2, 0.94f);
	flag(q, 6.420f, 7.300f, -2.410f, -1.840f, -0.006f, 0.010f, 0.022f, 0.012f, 16145, 1, 0.96f);
	flag(q, 1.980f, 2.660f, -2.980f, -2.520f, 0.010f, 0.050f, -0.080f, 0.180f, 16146, 2, 0.88f);
	PAVED = (int)q.size();
	// 泥水带下来的几块石头，搁在泥里
	drop_stone(q, 3.950f, -2.080f, V(0.120f, 0.075f, 0.095f), 0.6f, 0.06f, 0.10f, 16151, 0.24f, 0.80f, 1.0f, 3, 0.010f);
	drop_stone(q, 4.960f, -2.900f, V(0.170f, 0.110f, 0.130f), 1.4f, -0.08f, 0.12f, 16152, 0.28f, 0.80f, 1.0f, 3, 0.014f);
	drop_stone(q, 2.420f, -1.960f, V(0.070f, 0.040f, 0.055f), 2.1f, 0.10f, -0.08f, 16153, 0.24f, 0.76f, 1.0f, 2, 0.008f);
	drop_stone(q, 5.520f, -2.200f, V(0.090f, 0.055f, 0.070f), 0.2f, 0.06f, 0.10f, 16154, 0.24f, 0.78f, 1.0f, 2, 0.010f);
	drop_stone(q, 7.480f, -2.820f, V(0.110f, 0.070f, 0.090f), 1.1f, 0.06f, -0.12f, 16155, 0.34f, 0.76f, 1.0f, 2, 0.012f);
	for (int i = 0; i < 30; i++) { const float x = 0.35f + 7.3f * rnd1(i, 16161), z = -1.70f - 1.55f * rnd1(i, 16162), r = 0.012f + 0.030f * std::pow(rnd1(i, 16163), 2.0f); drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 16164), 0.4f * (rnd1(i, 16165) - 0.5f), 0.4f * (rnd1(i, 16166) - 0.5f), 16170 + i, 0.34f, 0.62f + 0.3f * rnd1(i, 16167), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {
	static const float T[11][4] = {{1.420f, -2.940f, 0.046f, 0.180f}, {1.980f, -3.120f, 0.040f, 0.160f}, {0.820f, -2.720f, 0.034f, 0.125f}, {0.300f, -2.180f, 0.030f, 0.090f}, {2.980f, -3.060f, 0.038f, 0.145f}, {6.140f, -2.700f, 0.036f, 0.130f}, {6.640f, -2.960f, 0.050f, 0.195f}, {7.080f, -3.140f, 0.042f, 0.165f}, {7.620f, -2.300f, 0.030f, 0.095f}, {5.620f, -3.120f, 0.036f, 0.140f}, {3.560f, -2.980f, 0.026f, 0.100f}};
	for (int i = 0; i < 11; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.25f + 0.55f * rnd1(i, 16181), 6.28f * rnd1(i, 16182), 16185 + i);
}
#include "inner_skin.hpp"
