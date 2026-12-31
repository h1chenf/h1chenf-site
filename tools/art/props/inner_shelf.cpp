// 路里头那半边，拾肆：底下是一整片天生的石台子，水磨了不知道多少年，面上滑溜溜的，几道裂缝斜着穿过去，缝里汪着水。修路的人省了石板，只把头里那点高的凿掉。
// 谁做的：天生的，人只动了挨着路的那一尺。怎么坏的：石头顺着裂缝一块一块往后头的水里掉，后沿缺了三大块，掉得最近的那一块还看得见新茬。
// 影子：一片平石头，当中几道斜着的黑缝；后沿一截一截地缺，缺口的边是直的、斜的，跟石板那件圆着往里舔的口子不一样。没有一处高过路面。
static const int VAR = 171;
#define INNER_SEA
#include "inner.hpp"
#define OWN_EXTRA
// 竖着的裂缝两组：一组长，差不多顺着路、往右头斜着往里走；一组短，横着断。缝把石台子分成大小很不一样的几块
struct slot_ { float x0, z0, x1, z1, wide; int seed; };
static const slot_ LONG[] = {{0.90f, -1.62f, 3.55f, -2.08f, 0.020f, 1}, {3.55f, -2.08f, 7.30f, -2.36f, 0.034f, 2}, {1.30f, -2.44f, 4.10f, -2.86f, 0.014f, 3}};
static const slot_ CROSS[] = {{2.34f, -1.12f, 2.86f, -3.10f, 0.012f, 4}, {4.62f, -1.12f, 4.18f, -2.20f, 0.010f, 5}, {5.06f, -2.16f, 5.62f, -3.20f, 0.026f, 6}, {6.38f, -1.12f, 6.02f, -2.30f, 0.016f, 7}, {3.40f, -2.05f, 3.72f, -3.10f, 0.016f, 8}};
static inline float off_line(float x, float z, const slot_& j, float* t) {          // 离这道缝多远，带正负（正的在里头那边）；t 顺着走了几成
	const float dx = j.x1 - j.x0, dz = j.z1 - j.z0, l = std::hypot(dx, dz), u = ((x - j.x0) * dx + (z - j.z0) * dz) / (l * l); if (t) *t = u;
	const float s = u * l; return ((x - j.x0) * dz - (z - j.z0) * dx) / l + 0.055f * gn(V(s * 1.5f, 0.5f, j.seed * 1.7f), 17101) + 0.022f * gn(V(s * 6.0f, 0.5f, j.seed * 1.7f), 17102) + 0.008f * gn(V(s * 21.0f, 0.5f, j.seed * 1.7f), 17103);
}
static inline float gap_at(float x, float z, float* deep) {                         // 离最近的缝的边多远：负的在缝里
	float d = 9.0f; *deep = 0.0f;
	auto one = [&](const slot_& j) { float t; const float o = off_line(x, z, j, &t), w = j.wide * (0.55f + 0.9f * sat(0.5f + gn(V(t * 5.0f, 3.5f, j.seed * 2.3f), 17104))) * step01(-0.02f, 0.10f, t) * step01(1.02f, 0.88f, t), e = std::fabs(o) - w - (w < 0.002f ? 0.02f : 0.0f); if (e < d) { d = e; *deep = 0.05f + 2.4f * w; } };
	for (const slot_& j : LONG) one(j); for (const slot_& j : CROSS) one(j); return d;
}
// 后沿：一截一截断开的，每截一条直边，朝向各不一样
static inline float shore(float x) {
	static const float K[][3] = {{0.0f, -2.95f, -2.95f}, {1.05f, -2.98f, -2.86f}, {1.92f, -2.30f, -2.44f}, {2.80f, -2.98f, -3.08f}, {3.66f, -2.16f, -2.02f}, {4.72f, -2.70f, -2.92f}, {5.66f, -3.04f, -2.90f}, {6.34f, -2.44f, -2.34f}, {7.02f, -2.92f, -2.96f}, {8.2f, -2.95f, -2.95f}};
	const float u = x + 0.05f * gn(V(x * 2.4f, 0.5f, 0.5f), 17105); int i = 0; while (i < 8 && u > K[i + 1][0]) i++;
	const float t = (u - K[i][0]) / (K[i + 1][0] - K[i][0]), a = mix(K[i][1], K[i][2], t), w = 0.10f, e = K[i + 1][0] - u; const float b = K[i + 1][1];
	return mix(a, b, step01(w, 0.0f, e)) + 0.030f * gn(V(x * 3.1f, 0.5f, 0.5f), 17106) + 0.014f * gn(V(x * 9.0f, 0.5f, 0.5f), 17107);
}
static inline float reach(float x, float z) { return std::fmax(0.86f + 0.10f * (z + 1.8f) - x, x - 7.16f + 0.14f * (z + 1.8f)) + 0.10f * gn(V(x * 1.9f, 0.5f, z * 2.4f), 17108) + 0.04f * gn(V(x * 6.0f, 0.5f, z * 6.5f), 17109); }          // 石台子露到哪儿：里头是负的
static float LAND(float x, float z, float y) {
	static const float K[][2] = {{-0.95f, -0.575f}, {-0.55f, -0.450f}, {-0.30f, -0.330f}, {-0.10f, -0.190f}, {0.04f, -0.090f}, {0.18f, -0.040f}, {0.40f, -0.024f}};
	const float k = knots(K, 7, clampf(z - shore(x), -0.95f, 0.40f)); y = std::fmin(y - 0.024f * step01(-2.3f, -2.8f, z), k);
	return y - 0.120f * step01(0.10f, -0.16f, reach(x, z));                     // 石台子底下的土不露出来
}
static float SPARED(float x, float z) { return 0.4f * step01(-2.0f, -2.5f, z) * step01(-0.10f, 0.10f, z - shore(x)); }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; m.sod = -0.30f; m.grit = 0.10f + 0.18f * bell(reach(x, z), 0.12f); m.litter = -0.10f; return m; }
static float BRIGHT(float x, float z) { return reach(x, z) < 0.05f ? 0.80f : 0.18f; }
static inline float ply(v3 p) { return p.y + 0.030f * (p.x - 4.0f) - 0.045f * (p.z + 2.0f) + 0.016f * gn(p * 1.1f, 17111) + 0.005f * gn(p * 5.0f, 17112); }          // 层往里头斜下去
// 水窝子：石头面上让石子转出来的圆窝，边不圆
struct bowl { float x, z, rx, rz, deep; int seed; };
static const bowl BOWL[] = {{2.02f, -1.96f, 0.200f, 0.150f, 0.060f, 1}, {5.42f, -1.72f, 0.270f, 0.170f, 0.075f, 2}, {5.86f, -1.96f, 0.110f, 0.090f, 0.050f, 3}, {3.10f, -2.52f, 0.170f, 0.150f, 0.055f, 4}};
static float rock(v3 p) {
	const float r = reach(p.x, p.z); if (r > 0.30f) return 0.7f * r;
	float deep; const float g = gap_at(p.x, p.z, &deep);
	// 一块一块高低差一点：让缝分开的每块自己歪自己的
	float t; const float a = off_line(p.x, p.z, p.x < 3.55f ? LONG[0] : LONG[1], &t), side = step01(-0.012f, 0.012f, a); int col = 0; for (int i = 0; i < 5; i++) { float u; if (off_line(p.x, p.z, CROSS[i], &u) < 0.0f) col += 1 << i; }
	const auto lift = [&](int s) { const int k = col * 2 + s; return 0.044f * (rnd1(k, 17121) - 0.66f) + 0.018f * (p.x - 4.0f) * (rnd1(k, 17122) - 0.5f) + 0.040f * (p.z + 2.0f) * (rnd1(k, 17123) - 0.30f); };
	float top = -0.004f + mix(lift(0), lift(1), side) * step01(-1.16f, -1.50f, p.z) + 0.017f * gn(V(p.x * 1.4f, 0.5f, p.z * 1.9f), 17124) + 0.008f * gn(V(p.x * 4.6f, 0.5f, p.z * 5.4f), 17125) - 0.012f * step01(-2.0f, -2.9f, p.z);
	// 石头是一层一层两指厚的：面上揭掉了几片，留下弯弯曲曲的小台
	const auto leaf = [&](float at, float k, int s) { return step01(-0.012f, 0.012f, gn(V(p.x * k, 0.5f, p.z * 1.7f * k), s) - at + 0.16f * gn(V(p.x * 4.3f, 0.5f, p.z * 5.6f), s + 1) + 0.05f * gn(V(p.x * 14.0f, 0.5f, p.z * 16.0f), s + 2)); };
	top -= (0.017f * leaf(0.05f, 0.75f, 17135) + 0.013f * leaf(0.12f, 1.25f, 17138)) * step01(-1.22f, -1.55f, p.z);
	// 水顺着往后淌，磨出来的几道浅槽
	top -= 0.013f * step01(0.09f, 0.015f, std::fabs(gn(V(p.x * 1.5f + 0.6f * p.z, 0.5f, p.z * 0.5f), 17126))) * step01(-1.7f, -2.3f, p.z);
	for (const bowl& b : BOWL) { const float e = std::hypot((p.x - b.x) / b.rx, (p.z - b.z) / b.rz) + 0.16f * gn(V(p.x * 3.0f, 0.5f, p.z * 3.6f), 17127 + b.seed); top -= b.deep * (1.0f - sqr(std::fmin(e, 1.0f))) * step01(1.04f, 0.90f, e); }
	const float s = p.z - shore(p.x), chip = 0.030f * facets(p * V(1.0f, 1.6f, 1.0f), 0.20f, 17128) + 0.010f * facets(p, 0.075f, 17129);
	float d = smax(smax(0.8f * r + 0.6f * chip, p.z + 1.145f + 0.030f * gn(V(p.x * 1.7f, 0.5f, 0.5f), 17130) + 0.050f * std::fmax(chips(p, 0.16f, 17131), 0.0f), 0.03f), p.y - top, 0.018f);
	d = smax(d, -s + chip, 0.030f);                                          // 后沿齐着断下去，底下一层比上头多出来一点
	const float low = smax(smax(0.8f * r, -(s + 0.26f + 0.10f * gn(V(p.x * 1.9f, 0.5f, 0.5f), 17132)) + chip, 0.03f), p.y + 0.165f + 0.03f * gn(V(p.x * 1.1f, 0.5f, p.z * 1.1f), 17133), 0.025f);
	d = std::fmin(d, low);
	return smax(d, -std::fmax(g + 0.006f * chips(p, 0.05f, 17134) - 0.030f * std::fmax(chips(p, 0.14f, 17141) - 0.05f, 0.0f) * step01(-0.05f, 0.0f, p.y - top), -deep - (p.y - top)), 0.022f);          // 缝边上一片一片崩着口
}
static float extra(v3 p, int* k) { *k = 4; return rock(p); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
static void STONES(std::vector<block>& q) {
	flag(q, 0.030f, 0.800f, -1.780f, -1.135f, 0.002f, 0.004f, 0.004f, 0.004f, 17141, 1, 1.00f);
	flag(q, 7.200f, 7.970f, -1.765f, -1.135f, 0.003f, -0.003f, 0.006f, 0.000f, 17142, 1, 0.98f);
	flag(q, 0.380f, 0.940f, -2.420f, -1.840f, -0.010f, 0.012f, -0.030f, 0.030f, 17143, 2, 0.94f);
	flag(q, 7.030f, 7.660f, -2.440f, -1.830f, -0.012f, -0.016f, -0.040f, -0.020f, 17144, 2, 0.94f);
	PAVED = (int)q.size();
	// 掉下去的：两大块斜着泡在水里，一块刚掉的搁在缺口里
	q.push_back({V(2.360f, -0.300f, -2.880f), V(0.340f, 0.085f, 0.230f), 0.20f, -0.26f, 0.14f, 17151, 0.45f, 2, 0, 0.84f, 0, 0, 0.012f, 0});
	q.push_back({V(4.120f, -0.230f, -2.640f), V(0.360f, 0.090f, 0.230f), -0.26f, -0.20f, -0.12f, 17152, 0.45f, 2, 0, 0.90f, 0, 0, 0.012f, 0});
	q.push_back({V(6.700f, -0.310f, -2.860f), V(0.260f, 0.080f, 0.200f), 0.36f, -0.16f, 0.20f, 17153, 0.50f, 3, 0, 0.82f, 0, 0, 0.012f, 0});
	drop_stone(q, 0.960f, -2.060f, V(0.080f, 0.045f, 0.060f), 0.7f, 0.10f, 0.10f, 17154, 0.30f, 0.76f, 0.9f, 2, 0.008f);
	for (int i = 0; i < 9; i++) { const bowl& b = BOWL[i % 4]; const float r = 0.010f + 0.016f * rnd1(i, 17161), x = b.x + b.rx * 0.9f * (rnd1(i, 17162) - 0.5f), z = b.z + b.rz * 0.7f * (rnd1(i, 17163) - 0.6f); q.push_back({V(x, -0.012f - b.deep + r * 0.7f, z), V(r * 1.25f, r * 0.8f, r), 6.28f * rnd1(i, 17164), 0.2f, 0.1f, 17170 + i, 0.20f, 0, 0, 0.70f, 0, 0, 0, 0}); }          // 窝里剩的石子
}
static void GRASS(std::vector<tuft>& q) {
	static const float T[4][4] = {{0.260f, -2.560f, 0.026f, 0.075f}, {0.980f, -2.520f, 0.022f, 0.060f}, {7.040f, -1.800f, 0.018f, 0.045f}, {7.740f, -2.620f, 0.028f, 0.080f}};
	for (int i = 0; i < 4; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.25f + 0.55f * rnd1(i, 17181), 6.28f * rnd1(i, 17182), 17185 + i);
}
#define HUSH_ROCK 1
#define STONE_LEAN 0.16f
#define ROCK_BED(p) ply(p)
#define ROCK_LIP(p) (0.10f - ply(p))
#define ROUGH_PITS 0.18f
#include "inner_skin.hpp"
