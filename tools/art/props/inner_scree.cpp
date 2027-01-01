// 路里头那半边，拾捌（泥路用）：山上滚下来的碎石头，摊成一片，大的停在后头，小的一直滚到人脚边。
// 谁做的：没人做，崖自己掉的。怎么坏的：一年掉一点，掉一回多一层；底下的让泥埋了，上头的还是新茬，棱子割手。
// 影子：两堆参差的石头，右后头一堆大、左边一堆小，当中隔开一米多的空地，只滚过来几颗；往前越来越小、越来越稀。左边那堆里斜插着一块扁石头，底下是黑的。
// 石头冲着镜头的那面全是黑的，摊成一长溜就是人小腿后头横着一道黑；所以分成两堆，一堆不过一米半，矮的多、高的少。
static const int VAR = 179;
#define INNER_MUD(x) 1.0f
#define VERGE_TOP 0.48f
#define KNOCKS 520
#include "inner.hpp"
// 往哪儿堆：两个扇形，尖都在后头
static inline float fan(float x, float z) {                            // 1 = 扇子尖上，0 = 滚不到的地方
	const float a = 0.30f * gn(V(x * 0.9f, 0.5f, z * 1.4f), 17901) + 0.14f * gn(V(x * 2.9f, 0.5f, z * 3.8f), 17902), p = std::hypot((6.00f - x) / 0.84f, (z + 3.70f) * 1.30f), q = std::hypot((3.55f - x) / 0.78f, (z + 3.72f) * 1.50f);
	return std::fmax(step01(2.45f, 0.25f, p + a), 0.70f * step01(2.15f, 0.30f, q + a));
}
static float LAND(float x, float z, float y) {
	const float in = step01(-1.70f, -2.50f, z), f = fan(x, z), n = gn(V(x * 0.9f, 0.5f, z * 1.6f), 17911), m = gn(V(x * 2.7f, 0.5f, z * 3.6f), 17912), k = gn(V(x * 6.5f, 0.5f, z * 7.5f), 17913);
	return y + in * (0.024f * n + 0.018f * m) + step01(-1.45f, -2.2f, z) * step01(-3.86f, -3.20f, z) * f * (0.090f + 0.040f * m + 0.022f * k) + hump(x, z, 1.55f, -3.05f, 0.72f, 0.32f, 0.045f);
}
static float SPARED(float x, float z) { return 0.35f * step01(-1.5f, -2.0f, z) * (1.0f - 0.7f * fan(x, z)); }
static mixes TILT(float x, float z) { const float in = step01(-1.9f, -2.6f, z), f = fan(x, z); mixes m{0, 0, 0}; m.sod = -0.28f + 0.44f * in * (1.0f - f) - 0.3f * f; m.grit = 0.03f + 0.50f * f; m.litter = -0.06f + 0.12f * in * (1.0f - f); return m; }
static float BRIGHT(float x, float z) { return mix(0.75f, 0.22f, step01(-1.5f, -2.3f, z)); }
static void STONES(std::vector<block>& q) {
	PAVED = 0;
	// 一层压一层：先放三块最大的（一大两小，挤在一处），再一颗一颗往下落，落在石头上的就搁在石头上
	static const float B[4][8] = {{6.22f, -2.98f, 0.270f, 0.120f, 0.200f, 0.42f, 0.30f, -0.34f}, {5.74f, -2.74f, 0.195f, 0.085f, 0.160f, -0.62f, 0.20f, 0.22f}, {6.36f, -2.44f, 0.140f, 0.075f, 0.115f, 1.20f, -0.14f, 0.14f}, {3.62f, -2.52f, 0.215f, 0.034f, 0.150f, 0.42f, 0.36f, 0.24f}};
	std::vector<v3> put; std::vector<float> lid; int id = 0;                  // put: 左右、多大、前后；lid: 顶上多高
	for (const auto& b : B) { const float y = set_on(b[0], b[1]) + b[3] * (id == 3 ? 1.30f : id == 0 ? -0.10f : 0.20f); q.push_back({V(b[0], y, b[1]), V(b[2], b[3], b[4]), b[5], b[6], b[7], 17920 + id, 0.98f, 4, 0.0f, 0.74f + 0.16f * rnd1(id, 17919), 0.0f, 0.0f, 0.012f, id == 0 ? -0.25f : 0.0f}); put.push_back(V(b[0], std::fmax(b[2], b[4]), b[1])); lid.push_back(y + 0.75f * b[3]); id++; }
	for (int i = 0, n = 0; i < 2600 && n < 128; i++) {
		const float x = 1.05f + 6.35f * rnd1(i, 17931), z = -1.55f - 1.85f * rnd1(i, 17932), f = fan(x, z); if (rnd1(i, 17933) > 0.05f + 1.05f * f * f) continue;
		const float r = (0.024f + 0.084f * std::pow(f, 1.6f)) * (0.42f + 1.05f * std::pow(rnd1(i, 17934), 2.4f)); float base = set_on(x, z) - 0.30f * r; bool clash = false; int under = 0;
		for (size_t k = 0; k < put.size(); k++) { const v3& o = put[k]; const float d = std::hypot(x - o.x, z - o.z); if (d < 0.36f * (r + o.y)) { clash = true; break; } if (d < 0.72f * (r + o.y)) { if (r < 0.75f * o.y && lid[k] - 0.5f * r > base) base = lid[k] - 0.42f * r; under++; } }
		if (clash || under > 2 || base > 0.26f) continue; put.push_back(V(x, r, z)); n++;
		const float hy = r * (0.50f + 0.32f * rnd1(i, 17936)); lid.push_back(base + 1.6f * hy);
		q.push_back({V(x, base + 0.80f * hy, z), V(r * (1.10f + 0.55f * rnd1(i, 17935)), hy, r * (0.78f + 0.25f * rnd1(i, 17937))), 6.28f * rnd1(i, 17938), 0.75f * (rnd1(i, 17939) - 0.5f), 0.75f * (rnd1(i, 17940) - 0.5f), 17950 + i, 0.95f, 3, 0.0f, 0.58f + 0.38f * rnd1(i, 17942), 0.0f, 0.0f, r > 0.06f ? 0.008f : 0.0f, 0.0f});
	}
	for (int i = 0; i < 26; i++) { const float x = 0.30f + 7.4f * rnd1(i, 17943), z = -1.20f - 0.9f * rnd1(i, 17944), r = 0.010f + 0.024f * std::pow(rnd1(i, 17945), 2.0f); drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 17946), 0.4f * (rnd1(i, 17947) - 0.5f), 0.4f * (rnd1(i, 17948) - 0.5f), 18900 + i, 0.34f, 0.62f + 0.3f * rnd1(i, 17949), 1.0f, 2, 0); }
}
static void GRASS(std::vector<tuft>& q) {                              // 石头缝里钻出来的，多半长在扇子边上
	static const float T[13][4] = {{1.220f, -2.980f, 0.044f, 0.185f}, {1.700f, -3.120f, 0.040f, 0.165f}, {2.240f, -2.760f, 0.034f, 0.125f}, {0.720f, -2.620f, 0.034f, 0.120f}, {2.960f, -3.020f, 0.036f, 0.145f}, {4.060f, -2.560f, 0.026f, 0.095f}, {4.920f, -3.140f, 0.034f, 0.150f}, {5.560f, -2.660f, 0.024f, 0.100f}, {6.300f, -3.160f, 0.040f, 0.175f}, {7.040f, -2.960f, 0.044f, 0.180f}, {7.380f, -2.520f, 0.032f, 0.110f}, {3.300f, -2.360f, 0.024f, 0.080f}, {6.980f, -2.420f, 0.026f, 0.090f}};
	for (int i = 0; i < 13; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.25f + 0.55f * rnd1(i, 17991), 6.28f * rnd1(i, 17992), 17995 + i);
}
#include "inner_skin.hpp"
