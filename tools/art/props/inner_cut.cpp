// 路里头那半边，拾柒（泥路用）：路是从坡脚上挖出来的，里头留着一道不到膝盖高的土坎，塌了两处。
// 谁做的：开路的人，一锄头一锄头往坡里挖。怎么坏的：雨泡软了，坎头连着草皮整块往下坐；右边那处是新塌的，土还堆在脚下。
// 影子：往里一道高高低低的土坎，有的地方立着，有的地方塌成坡；坎脸上半露着几块石头、几条断根；塌土摊出来两大摊。
static const int VAR = 178;
#define INNER_MUD(x) 1.0f
#define VERGE_TOP 0.52f
#define OWN_EXTRA
#include "inner.hpp"
#include "roots.hpp"
// 坎的前沿在哪、多高；塌了的两处往里缩，坡也缓
static inline float slump(float x) { return std::fmax(bell(x - 2.48f, 0.46f), 0.92f * bell(x - 5.92f, 0.36f)); }
static inline float brow(float x) { return -2.42f + 0.20f * gn(V(x * 0.70f, 0.5f, 0.5f), 17801) + 0.11f * gn(V(x * 2.1f, 0.5f, 0.5f), 17802) - 0.62f * bell(x - 2.48f, 0.42f) - 0.46f * bell(x - 5.92f, 0.32f); }
static inline float tall(float x) { return clampf(0.205f + 0.085f * gn(V(x * 0.62f, 0.5f, 0.5f), 17803) + 0.040f * gn(V(x * 1.9f, 2.5f, 0.5f), 17804), 0.110f, 0.320f); }
static inline float back_in(float x, float z) { return brow(x) - z + 0.050f * gn(V(x * 4.4f, 0.5f, z * 4.4f), 17805) + 0.022f * gn(V(x * 11.0f, 0.5f, z * 11.0f), 17806); }      // 正的 = 在坎里头
static inline float heap(float x, float z) {                            // 塌下来的土：两摊，疙疙瘩瘩，边上散
	const float w = 0.16f * gn(V(x * 2.8f, 0.5f, z * 3.6f), 17807) + 0.08f * gn(V(x * 7.5f, 0.5f, z * 9.0f), 17808);
	const float a = step01(1.05f, 0.05f, std::hypot((x - 2.54f) / 0.94f, (z + 2.74f) / 0.86f) + w), b = step01(1.05f, 0.05f, std::hypot((x - 5.86f) / 0.72f, (z + 2.58f) / 0.86f) + w);
	return (0.112f * a + 0.132f * b) * (1.0f + 0.55f * gn(V(x * 5.5f, 0.5f, z * 6.5f), 17809));
}
static float LAND(float x, float z, float y) {
	const float d = back_in(x, z), s = slump(x), steep = mix(0.13f, 0.50f, s), up = step01(0.0f, steep, d) * step01(-3.86f, -3.22f, z);
	const float in = step01(-1.75f, -2.4f, z), n = gn(V(x * 0.9f, 0.5f, z * 1.5f), 17811), m = gn(V(x * 2.8f, 0.5f, z * 3.4f), 17812);
	const float ledge = 0.026f * step01(-0.12f, 0.12f, gn(V(x * 1.4f, d * 9.0f, 0.5f), 17813)) * bell(d - 0.05f, 0.05f);                       // 坎脸不是一刀切：半腰上掉了一层
	y += in * (0.016f * n + 0.014f * m) + (tall(x) * (1.0f + 0.10f * n) - 0.050f) * up - ledge * (1.0f - s) + 0.020f * m * up;
	y -= 0.022f * bell(d + 0.16f, 0.09f) * (1.0f - s) * step01(0.0f, 0.4f, gn(V(x * 0.8f, 6.5f, 0.5f), 17814) + 0.15f);                            // 坎脚踩出来的浅沟，断断续续，汪一点水
	y += 0.020f * bell(z + 1.92f, 0.20f) * step01(-0.10f, 0.22f, gn(V(x * 0.95f, 9.5f, 0.5f), 17815)) * loose(x);                                      // 坎脚的水汪断开：有的地方垫高了一层
	return y + heap(x, z) * (1.0f - 0.55f * up);
}
static float SPARED(float x, float z) { const float d = back_in(x, z); return 0.40f * step01(-1.5f, -2.0f, z) * step01(-0.05f, -0.16f, d) * step01(0.05f, 0.0f, heap(x, z)) + 0.20f * step01(0.35f, 0.55f, d); }      // 坎脸上不让雨冲，免得冲成帘子
static mixes TILT(float x, float z) {
	const float d = back_in(x, z), face = step01(-0.02f, 0.03f, d) * step01(mix(0.15f, 0.50f, slump(x)), 0.06f, d), top = step01(0.10f, 0.24f, d) * (1.0f - 0.7f * slump(x)), h = step01(0.015f, 0.05f, heap(x, z)); mixes m{0, 0, 0};
	m.sod = -0.30f + 0.75f * top - 0.30f * face + 0.10f * h; m.grit = 0.03f + 0.10f * h - 0.12f * top + 0.05f * face; m.litter = -0.06f + 0.20f * top + 0.16f * bell(d + 0.10f, 0.08f); return m;
}
static float BRIGHT(float x, float z) { return mix(0.75f, 0.20f, step01(-1.5f, -2.3f, z)) + 0.10f * step01(0.02f, 0.08f, heap(x, z)); }
// 断根：从坎脸上钻出来，搭在土上，梢子撕断了
static const v3 R1[] = {V(1.02f, 0.150f, -2.980f), V(1.10f, 0.158f, -2.700f), V(1.20f, 0.112f, -2.500f), V(1.34f, 0.052f, -2.360f), V(1.52f, 0.030f, -2.240f)};
static const v3 R2[] = {V(3.92f, 0.180f, -2.960f), V(3.86f, 0.186f, -2.640f), V(3.76f, 0.124f, -2.420f), V(3.70f, 0.058f, -2.300f)};
static const v3 R3[] = {V(4.62f, 0.170f, -2.980f), V(4.52f, 0.176f, -2.660f), V(4.38f, 0.098f, -2.440f), V(4.20f, 0.046f, -2.330f), V(3.96f, 0.032f, -2.260f)};
static const v3 R4[] = {V(6.72f, 0.160f, -2.960f), V(6.80f, 0.160f, -2.640f), V(6.94f, 0.088f, -2.430f), V(7.12f, 0.044f, -2.310f)};
static const v3 R5[] = {V(3.90f, 0.150f, -2.560f), V(4.02f, 0.110f, -2.440f), V(4.06f, 0.056f, -2.350f)};
static const root ROOT[] = {{R1, 5, 0.030f, 0.009f, 1, 171}, {R2, 4, 0.026f, 0.009f, 2, 172}, {R3, 5, 0.034f, 0.009f, 1, 173}, {R4, 4, 0.024f, 0.008f, 2, 174}, {R5, 3, 0.013f, 0.006f, 0, 175}};
static const int NRT = sizeof(ROOT) / sizeof(ROOT[0]);
static const bool GROWN = grow(ROOT, NRT);
static float extra(v3 p, int* k) { on_root o; *k = 20; return p.z > -1.9f || p.y < -0.12f ? 9.0f : roots(p, &o); }
static void STONES(std::vector<block>& q) {
	PAVED = 0;
	// 坎脸上半露着的：长边顺着坎，埋进去大半
	static const float F[6][6] = {{0.78f, 0.080f, 0.130f, 0.070f, 0.10f, 0.05f}, {1.72f, 0.110f, 0.180f, 0.085f, -0.08f, 0.10f}, {3.42f, 0.070f, 0.110f, 0.060f, 0.12f, -0.06f}, {4.86f, 0.105f, 0.200f, 0.095f, 0.05f, 0.04f}, {5.22f, 0.160f, 0.090f, 0.055f, -0.15f, 0.12f}, {6.98f, 0.095f, 0.150f, 0.080f, 0.08f, -0.08f}};
	for (int i = 0; i < 6; i++) q.push_back({V(F[i][0], F[i][1], brow(F[i][0]) - 0.055f), V(F[i][2], F[i][3], 0.105f), F[i][4], 0.08f, F[i][5], 17820 + i, 0.95f, 3, 0.0f, 0.74f + 0.14f * rnd1(i, 17819), 0.0f, 0.0f, 0.010f, 0.0f});
	// 跟着塌土滚下来的
	drop_stone(q, 2.920f, -2.020f, V(0.165f, 0.095f, 0.125f), 0.7f, 0.08f, 0.10f, 17831, 0.30f, 0.80f, 1.0f, 3, 0.012f);
	drop_stone(q, 2.260f, -2.280f, V(0.100f, 0.060f, 0.080f), 1.7f, -0.10f, 0.12f, 17832, 0.28f, 0.76f, 1.0f, 2, 0.010f);
	drop_stone(q, 5.480f, -2.080f, V(0.120f, 0.075f, 0.090f), 0.3f, 0.10f, -0.10f, 17833, 0.30f, 0.80f, 1.0f, 3, 0.010f);
	drop_stone(q, 6.260f, -1.940f, V(0.075f, 0.045f, 0.060f), 2.2f, 0.08f, 0.10f, 17834, 0.30f, 0.76f, 1.0f, 2, 0.008f);
	for (int i = 0; i < 44; i++) { const bool h = i % 3; const float c = i % 2 ? 2.56f : 5.84f, x = h ? c + 1.5f * (rnd1(i, 17841) - 0.5f) : 0.30f + 7.4f * rnd1(i, 17841), z = h ? -1.85f - 0.75f * rnd1(i, 17842) : -1.20f - 1.2f * rnd1(i, 17842), r = 0.012f + 0.034f * std::pow(rnd1(i, 17843), 2.0f); if (back_in(x, z) > 0.0f) continue; drop_stone(q, x, z, V(r * 1.3f, r * 0.85f, r), 6.28f * rnd1(i, 17844), 0.4f * (rnd1(i, 17845) - 0.5f), 0.4f * (rnd1(i, 17846) - 0.5f), 17850 + i, 0.34f, 0.62f + 0.3f * rnd1(i, 17847), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {                              // 坎头上一把一把，前沿的往外耷拉；塌下来的草皮上也带着两把
	for (int i = 0, k = 0; i < 80 && k < 26; i++) {
		const float x = 0.70f + 6.6f * rnd1(i, 17881), z = brow(x) - 0.10f - 0.80f * rnd1(i, 17882), d = back_in(x, z); if (d < 0.07f || z < -3.45f || slump(x) > 0.55f) continue; const bool lip = d < 0.26f; if (!lip && rnd1(i, 17886) < 0.35f) continue; k++;
		tuft_at(q, x, z, 0.026f + 0.022f * rnd1(i, 17883), lip ? 0.090f + 0.080f * rnd1(i, 17884) : 0.120f + 0.130f * rnd1(i, 17884), lip ? 0.60f + 0.40f * rnd1(i, 17885) : 0.20f + 0.40f * rnd1(i, 17885), lip ? 1.57f + 1.4f * (rnd1(i, 17887) - 0.5f) : 6.28f * rnd1(i, 17887), 17900 + i);
	}
	static const float T[5][4] = {{2.180f, -2.520f, 0.034f, 0.110f}, {2.700f, -2.420f, 0.030f, 0.095f}, {6.180f, -2.340f, 0.032f, 0.105f}, {0.560f, -2.420f, 0.030f, 0.100f}, {7.460f, -2.480f, 0.034f, 0.120f}};
	for (int i = 0; i < 5; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.55f + 0.35f * rnd1(i, 17891), 6.28f * rnd1(i, 17892), 17990 + i);
}
static float soil_near(v3 p) { return land(p); }
static float trodden(v3) { return 0.0f; }
static float peeled(v3 p, const on_root& o) { const float v = 0.55f * gn(V(o.along * 2.4f, o.which * 2.3f, o.ca * 1.1f), 17895) + 0.25f * gn(V(o.along * 7.0f, o.which * 2.3f, o.ca * 2.6f), 17896); return step01(-0.04f, 0.05f, v - 0.12f - 0.35f * step01(0.09f, 0.0f, soil_near(p))); }
static float extra_skin(v3 p, float d, int) { on_root o; roots(p, &o); if (o.which < 0) return d; RT = o; return root_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { on_root o; roots(p, &o); if (o.which < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; RT = o; Paint c = root_paint(p, n, flow, cave, edge); c.alb = c.alb * 0.72f; return c; }
#include "inner_skin.hpp"
