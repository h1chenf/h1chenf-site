// 路里头那半边，拾伍：后沿原先压着一排大条石，半米来深、一米多长一块，当路边的坎用，外头就是水。六块剩了五块：一块翻到水里去了，豁着一大口；挨着豁口的那块也滑开了半掌；右头一块裂成两截。
// 谁做的：修路的人专门从别处抬来的大料，比铺路的石板厚一倍，面上錾得平。怎么坏的：水从底下掏，条石自己太沉，先往后头坐。
// 影子：路面平平的，最里头一条粗线，断了一处，歪了一处。条石的面跟路一样平，不高起来。
static const int VAR = 172;
#define INNER_SEA
#define CLAY(x, z) (0.10f * step01(-1.8f, -2.5f, z) * step01(-2.62f, -2.50f, z))
#define POND_LEAST 0.0120f
#include "inner.hpp"
static inline float bay(float x) { const float u = std::fabs((x - 3.62f) / 0.78f + 0.24f * gn(V(x * 1.9f, 0.5f, 0.5f), 17201) + 0.08f * gn(V(x * 6.5f, 0.5f, 0.5f), 17202)); return step01(1.35f, 0.35f, u); }
static inline float shore(float x) { return -3.06f + 0.05f * gn(V(x * 1.9f, 0.5f, 0.5f), 17203) + 0.78f * bay(x); }
static inline float inland(float x, float z) { return z - shore(x) + 0.04f * gn(V(x * 4.7f, 0.5f, z * 4.7f), 17204) + 0.02f * gn(V(x * 13.0f, 0.5f, z * 13.0f), 17205); }
static float LAND(float x, float z, float y) {
	static const float K[][2] = {{-0.95f, -0.575f}, {-0.55f, -0.470f}, {-0.30f, -0.350f}, {-0.12f, -0.210f}, {0.00f, -0.120f}, {0.16f, -0.060f}, {0.44f, -0.030f}};
	const float k = knots(K, 7, clampf(inland(x, z), -0.95f, 0.44f));
	y = std::fmin(y - 0.026f * step01(-2.3f, -2.7f, z), k) + 0.012f * gn(V(x * 1.9f, 0.5f, z * 2.6f), 17206) * step01(-1.8f, -2.2f, z);
	y -= 0.014f * bell(z + 2.44f, 0.10f);                                                                                                  // 条石跟前积水的一道洼
	return y;
}
static float SPARED(float x, float z) { return 0.45f * step01(-1.9f, -2.4f, z) * step01(-0.10f, 0.10f, inland(x, z)); }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float s = inland(x, z); m.sod = -0.22f; m.grit = 0.16f + 0.16f * bell(s + 0.05f, 0.22f); m.litter = -0.08f + 0.14f * bell(z + 2.46f, 0.06f); return m; }
static float BRIGHT(float, float) { return 0.18f; }
// 一块大条石：左右从哪到哪、后沿、前沿，面多高，厚
static inline void kerb(std::vector<block>& q, float x0, float x1, float z0, float z1, float up, float roll, float pitch, float yaw, int seed, int broken, float tone, float split = 0.0f) {
	const float hy = 0.145f; q.push_back({V(0.5f * (x0 + x1), up - hy, 0.5f * (z0 + z1)), V(0.5f * (x1 - x0), hy, 0.5f * (z1 - z0)), yaw, pitch, roll, seed, 0.26f, broken, 0.0f, tone, 0.0f, 0.0f, 0.010f, split});
}
static void STONES(std::vector<block>& q) {
	// 头一排：八块，窄一点长一点
	static const float A[8][6] = {{0.030f, 0.740f, -1.700f, 0.002f, 0.004f, 0.006f}, {0.785f, 2.010f, -1.735f, 0.003f, -0.004f, -0.004f}, {2.055f, 2.900f, -1.690f, -0.006f, 0.012f, 0.010f}, {2.945f, 3.560f, -1.745f, -0.012f, -0.018f, -0.016f}, {3.605f, 4.780f, -1.710f, 0.000f, 0.006f, -0.012f}, {4.825f, 5.500f, -1.760f, 0.004f, -0.008f, 0.008f}, {5.545f, 6.830f, -1.705f, -0.003f, 0.003f, 0.004f}, {6.875f, 7.970f, -1.740f, 0.002f, 0.003f, 0.002f}};
	for (int i = 0; i < 8; i++) flag(q, A[i][0], A[i][1], A[i][2], -1.135f, A[i][3], A[i][4], A[i][5], 0.010f * (rnd1(i, 17211) - 0.5f), 17220 + i, i % 3 == 2 ? 2 : 1, 0.94f + 0.12f * rnd1(i, 17212), i == 1 ? 0.012f : 0.0f, i == 6 ? 0.18f : 0.0f);
	// 第二排：当中这一段早先是夯紧的碎石子，只剩几块石板
	flag(q, 0.420f, 1.260f, -2.330f, -1.775f, -0.006f, 0.008f, 0.010f, 0.012f, 17231, 2, 0.94f);
	flag(q, 1.310f, 1.960f, -2.300f, -1.780f, -0.014f, -0.020f, 0.014f, -0.030f, 17232, 2, 0.90f);
	flag(q, 4.560f, 5.560f, -2.340f, -1.800f, -0.004f, 0.006f, 0.008f, 0.020f, 17233, 1, 1.00f, 0.0f, 0.32f);
	flag(q, 6.480f, 7.180f, -2.310f, -1.775f, -0.012f, 0.022f, 0.012f, 0.000f, 17234, 2, 0.92f);
	flag(q, 3.140f, 3.940f, -2.300f, -1.780f, -0.050f, 0.020f, -0.140f, 0.060f, 17235, 2, 0.90f);          // 豁口跟前的一块，往水里歪
	// 后沿那排大条石
	kerb(q, 0.330f, 1.560f, -2.985f, -2.530f,  0.004f,  0.004f, -0.008f,  0.010f, 17241, 1, 0.96f);
	kerb(q, 1.590f, 2.760f, -2.960f, -2.520f,  0.000f, -0.006f, -0.020f, -0.012f, 17242, 2, 0.92f);
	kerb(q, 4.560f, 5.700f, -3.090f, -2.640f, -0.030f,  0.030f, -0.060f,  0.055f, 17243, 2, 0.90f);          // 滑开了的
	kerb(q, 5.750f, 6.420f, -2.970f, -2.525f, -0.004f, -0.010f, -0.012f, -0.008f, 17244, 1, 0.98f);
	kerb(q, 6.455f, 7.640f, -2.990f, -2.535f,  0.002f,  0.004f, -0.010f,  0.006f, 17245, 1, 0.94f, 0.16f);
	PAVED = (int)q.size();
	q.push_back({V(3.560f, -0.280f, -3.210f), V(0.580f, 0.145f, 0.225f), 0.22f, -0.42f, 0.10f, 17251, 0.26f, 2, 0, 0.86f, 0, 0, 0.010f, 0});          // 翻下去的那块
	drop_stone(q, 2.980f, -2.560f, V(0.130f, 0.065f, 0.090f), 0.5f, 0.10f, 0.14f, 17252, 0.62f, 0.78f, 0.9f, 3, 0.010f);          // 豁口里剩的垫石
	drop_stone(q, 4.240f, -2.420f, V(0.150f, 0.070f, 0.100f), 1.8f, -0.10f, 0.10f, 17253, 0.60f, 0.76f, 1.0f, 3, 0.010f);
	drop_stone(q, 3.300f, -2.640f, V(0.085f, 0.050f, 0.070f), 2.7f, 0.10f, -0.12f, 17254, 0.52f, 0.72f, 1.0f, 2, 0.008f);
	for (int i = 0; i < 90; i++) {                                     // 垫路的碎石子：当中那一段露着
		const float x = 0.40f + 7.2f * rnd1(i, 17261), z = -1.80f - 0.72f * rnd1(i, 17262), r = 0.010f + 0.022f * std::pow(rnd1(i, 17263), 2.4f); if (gn(V(x * 0.9f, 0.5f, z * 0.9f), 17268) < -0.06f) continue;
		drop_stone(q, x, z, V(r * 1.35f, r * 0.75f, r), 6.28f * rnd1(i, 17264), 0.4f * (rnd1(i, 17265) - 0.5f), 0.4f * (rnd1(i, 17266) - 0.5f), 17270 + i, 0.40f, 0.56f + 0.3f * rnd1(i, 17267), 1.0f, 1, 0);
	}
}
static void GRASS(std::vector<tuft>& q) {
	static const float T[5][4] = {{0.290f, -2.440f, 0.026f, 0.075f}, {2.160f, -2.440f, 0.024f, 0.070f}, {2.620f, -2.100f, 0.020f, 0.050f}, {5.720f, -2.430f, 0.024f, 0.065f}, {7.720f, -2.520f, 0.028f, 0.080f}};
	for (int i = 0; i < 5; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.25f + 0.55f * rnd1(i, 17371), 6.28f * rnd1(i, 17372), 17375 + i);
}
#include "inner_skin.hpp"
