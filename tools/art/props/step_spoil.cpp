// 拿旧城的料垒的石阶：十一级，一级一个来路。倒扣的石槽、滚圆的石柱、带卯眼的门楣、接檐水的石水槽、垫在角上的柱础，缝里塞着一摞一摞的碎瓦。四米升两米。
// 谁做的：旧城没人住了以后，后山的人把能搬的石料搬出来修路，哪块合适搁哪儿，没有重新打过。怎么坏的：倒扣的石槽让上头的石头压破了，前脸破了个大窟窿，里头是空的；石水槽头重，往下耷拉。
// 看点：黑乎乎的前脸上认得出东西来：一个圆柱头正对着人，崩了一角，面上斜着一道卯眼；往左是破了口的石槽；右上头伸出来半截石水槽。
#define TAME
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.74f}};
static const int VAR = 38;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.58f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static inline float top_at(int i) { return 0.186f + 0.1815f * i; }
enum { TROUGH = 4, GUTTER = 9, STEPS = 10, LINTEL = 10, SILL = 11 };          // 第几块
static std::vector<block> make() {
	std::vector<block> q; int id = 800;
	for (int i = 0; i < 11; i++) {
		if (i == 7) continue;                                                     // 这一级是石柱
		const float x0 = 0.400f + 0.300f * i, y = top_at(i); float w = 0.440f + 0.050f * (rnd1(i, 2001) - 0.5f), h = 0.090f + 0.018f * rnd1(i, 2002), z = 0.010f + 0.04f * (rnd1(i, 2003) - 0.5f), hz = 0.960f + 0.080f * (rnd1(i, 2004) - 0.5f); float pitch = 0.026f + 0.016f * (rnd1(i, 2005) - 0.5f), snap = 0.0f, dish = 0.022f, rough = 0.26f + 0.24f * rnd1(i, 2006); int broken = i % 3 == 1 ? 2 : 1;
		if (i == 4) { w = 0.580f; h = 0.190f; hz = 0.950f; z = 0.030f; dish = 0.012f; rough = 0.30f; broken = 1; }                  // 倒扣的石槽
		if (i == 9) { w = 0.360f; h = 0.105f; hz = 1.120f; z = 0.170f; pitch = 0.056f; dish = 0.0f; rough = 0.28f; broken = 1; }       // 石水槽，头伸出去，往下耷拉
		if (i == 5) { hz = 0.900f; snap = 0.10f; }
		q.push_back({V(x0 + w * 0.5f, y - h, z), V(w * 0.5f, h, hz), 0.030f * (rnd1(i, 2007) - 0.5f), pitch, 0.020f * (rnd1(i, 2008) - 0.5f), id++, rough, broken, 0, 0.84f + 0.36f * rnd1(i, 2009), dish, snap, i % 2 ? 0.010f : 0.0f, i == 2 ? 0.30f : 0.0f});
	}
	// 门楣：横在左下角当底脚，一面朝外，两个方卯眼。再往上压着一截门槛
	q.push_back({V(1.190f, -0.180f, 0.830f), V(0.660f, 0.135f, 0.150f), 0.020f, 0.0f, 0.022f, id++, 0.24f, 2, 0, 0.92f, 0, 0, 0, 0});
	q.push_back({V(2.330f, 0.290f, 0.840f), V(0.420f, 0.100f, 0.160f), -0.050f, 0.02f, -0.030f, id++, 0.26f, 1, 0, 0.80f, 0, 0, 0, 0.36f});
	// 剩下的地方拿毛石填：躲开那几件
	for (int row = 0; row < 17; row++) {
		const float hr = 0.062f + 0.012f * rnd1(row, 2011), cy = -0.520f + row * 0.142f;
		float x = 0.46f + 0.22f * rnd1(row, 2012);
		for (int k = 0; k < 13; k++) {
			const int s = row * 40 + k; const float w = 0.16f + 0.26f * rnd1(s, 2013), cx = x + w * 0.5f; x += w + 0.008f; if (cx > 3.84f) break;
			const float under = 0.186f + 0.1815f * (cx - 0.40f) / 0.300f - 0.200f, deep = under - cy;
			if (deep < 0.02f || deep > 1.06f) continue;
			auto in = [&](float x0, float x1, float y0, float y1) { return cx + w * 0.35f > x0 && cx - w * 0.35f < x1 && cy + hr * 0.6f > y0 && cy - hr * 0.6f < y1; };
			if (in(0.53f, 1.85f, -0.32f, -0.05f) || in(1.91f, 2.75f, 0.19f, 0.39f) || in(1.58f, 2.18f, 0.53f, 0.95f) || in(2.46f, 2.95f, 1.03f, 1.50f) || in(1.04f, 1.56f, -0.02f, 0.36f) || in(2.94f, 3.22f, 0.98f, 1.24f) || in(2.20f, 2.46f, 0.60f, 0.78f)) continue;
			if (rnd1(s, 2014) < 0.07f) continue;
			q.push_back({V(cx, cy, 0.775f + 0.10f * sqr(sat((deep - 0.3f) / 0.7f)) + 0.06f * (rnd1(s, 2015) - 0.5f)), V(w * 0.5f - 0.004f, hr, 0.17f + 0.04f * rnd1(s, 2016)), 0.10f * (rnd1(s, 2017) - 0.5f), 0.06f * (rnd1(s, 2018) - 0.5f), 0.06f * (rnd1(s, 2019) - 0.5f), id++, 0.74f + 0.2f * rnd1(s, 2020), rnd1(s, 2021) < 0.4f ? 2 : 1, 0, 0.50f + 0.24f * rnd1(s, 2022), 0, 0, 0.012f, 0});
		}
	}
	// 垫缝的碎瓦：一摞一摞，薄薄的，长短不齐
	const float T[3][4] = {{3.075f, 1.115f, 0.845f, 11}, {2.330f, 0.690f, 0.850f, 9}, {0.700f, 0.020f, 0.900f, 6}};
	for (int t = 0; t < 3; t++) for (int i = 0; i < (int)T[t][3]; i++) { const int s = t * 40 + i; q.push_back({V(T[t][0] + 0.030f * (rnd1(s, 2031) - 0.5f), T[t][1] + 0.0215f * (i - 0.5f * T[t][3]), T[t][2] + 0.050f * (rnd1(s, 2032) - 0.5f)), V(0.108f + 0.020f * rnd1(s, 2033), 0.0080f, 0.120f), 0.16f * (rnd1(s, 2034) - 0.5f), 0.05f * (rnd1(s, 2035) - 0.5f), 0.05f * (rnd1(s, 2036) - 0.5f), id++, 0.42f, rnd1(s, 2037) < 0.6f ? 2 : 1, 0, 0.44f + 0.16f * rnd1(s, 2038), 0, 0, 0, 0}); }
	// 滚到坡脚的：石槽破下来的几片，一块带线脚的檐石
	const float F[7][7] = {{2.060f, -0.040f, 1.180f, 0.130f, 0.036f, 0.095f, 0.5f}, {1.840f, -0.330f, 1.330f, 0.085f, 0.034f, 0.070f, -0.6f}, {2.500f, -0.160f, 1.300f, 0.100f, 0.060f, 0.080f, 0.9f}, {3.120f, 0.320f, 1.190f, 0.150f, 0.085f, 0.110f, 0.3f}, {0.820f, -0.440f, 1.330f, 0.110f, 0.070f, 0.090f, 0.2f}, {2.900f, -0.060f, 1.360f, 0.070f, 0.045f, 0.060f, -0.9f}, {1.420f, -0.470f, 1.420f, 0.060f, 0.036f, 0.050f, 1.3f}};
	for (int i = 0; i < 7; i++) q.push_back({V(F[i][0], F[i][1], F[i][2]), V(F[i][3], F[i][4], F[i][5]), F[i][6], 0.35f * (rnd1(i, 2041) - 0.2f), 0.6f * (rnd1(i, 2042) - 0.5f), id++, 0.66f, 2, 0, 0.66f + 0.24f * rnd1(i, 2043), 0, 0, 0.0f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static inline v3 in_block(v3 p, int i) { return to_block(p, BLOCK[i], LAID[i]); }
// 石柱：横躺着，头正对镜头，顶上凿平了当一级；朝镜头的那头斜着一道卯眼，左下角崩了。往里头收细一点
static const v3 CC = {2.705f, 1.4565f - 0.186f, 0.0f};
static const float CR = 0.238f, CZ = 1.045f;
static float shaft(v3 p) {
	const v3 e = p - CC - V(0.012f, -0.020f, 0.0f) * (p.z * 1.0f); const float r = std::hypot(e.x, e.y), far = std::fmax(r - CR, std::fabs(p.z) - CZ); if (far > 0.10f) return far - 0.05f;
	const float a = std::atan2(e.y, e.x), R = CR - 0.010f * sat((0.9f - p.z) / 1.9f) + 0.008f * gn(V(p.z * 1.6f, a * 0.8f, 1.5f), 2051) + 0.0034f * std::cos(a * 20.0f) * step01(-0.25f, 0.20f, gn(V(p.z * 2.2f, a * 1.1f, 3.5f), 2052)) + 0.008f * facets(p, 0.16f, 2053);
	const float lip = 0.018f * step01(CZ - 0.105f, CZ - 0.088f, p.z) * step01(CZ - 0.040f, CZ - 0.055f, p.z);               // 柱头那儿刻过一道圈
	float v = smax(r - R + lip, p.z - CZ + 0.006f * gn(p * 8.0f, 2054) + 0.022f * std::fmax(chips(p, 0.13f, 2055) - 0.05f, 0.0f), 0.012f + 0.008f * sat(gn(p * 6.0f, 2056)));
	v = smax(v, -p.z - CZ + 0.10f, 0.02f);
	v += 0.050f * std::fmax(chips(p, 0.13f, 2057) - 0.03f, 0.0f) * step01(-0.10f, 0.0f, p.z - CZ) * step01(-0.05f, 0.03f, r - R);
	const float flat = e.y - 0.183f - 0.020f * e.x + 0.004f * gn(p * 7.0f, 2058) + 0.003f * facets(p, 0.05f, 2059) + 0.018f * bell(p.z - 0.10f, 0.40f);                                                                          // 顶上凿平，踩出一个洼
	v = smax(v, flat, 0.012f);
	v = smax(v, -0.62f * e.x - 0.78f * e.y - 0.172f - 0.80f * (CZ - p.z) + 0.030f * facets(p, 0.10f, 2060) + 0.008f * gn(p * 18.0f, 2061), 0.008f);              // 柱头左下角崩掉一块，断面斜着进去
	const float sx = 0.82f * (e.x - 0.030f) + 0.57f * (e.y + 0.020f), sy = -0.57f * (e.x - 0.030f) + 0.82f * (e.y + 0.020f);                                  // 卯眼是一道斜着的长槽，不在正中：方的、正中的，圆柱头就成了一枚铜钱
	return smax(v, -std::fmax(std::fmax(std::fabs(sx) - 0.066f - 0.006f * gn(p * 21.0f, 2062), std::fabs(sy) - 0.023f - 0.005f * gn(p * 26.0f, 2063)), CZ - 0.110f - p.z), 0.007f);
}
// 柱础：方座子上一个鼓肚子的圆墩，垫在左边角上
static float plinth(v3 p) {
	const v3 g = into(p - V(1.300f, 0.0f, 0.770f), 0.32f, 0.05f, -0.05f); const float r = std::hypot(g.x, g.z), far = std::fmax(r - 0.40f, std::fabs(g.y - 0.17f) - 0.22f); if (far > 0.08f) return far - 0.03f;
	const float seat = std::fmax(std::fmax(std::fabs(g.x), std::fabs(g.z)) - 0.262f, std::fabs(g.y - 0.055f) - 0.066f), n = 0.007f * gn(g * 5.0f, 2061) + 0.008f * facets(g, 0.12f, 2062);
	const float t = (g.y - 0.225f) / 0.110f, drum = std::fmax(r - 0.200f - 0.050f * std::sqrt(std::fmax(1.0f - t * t, 0.0f)), std::fabs(g.y - 0.225f) - 0.110f);
	float d = std::fmin(smax(seat, seat, 0.0f), smax(drum, drum, 0.0f)) + n;
	return d + 0.040f * std::fmax(chips(g, 0.14f, 2063) - 0.06f, 0.0f);
}
static float cut(v3) { return 9.0f; }
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE; return 0.42f * step01(0.70f, 1.00f, p.x) * step01(3.55f, 3.30f, p.x) * step01(-1.24f, -0.95f, y) * step01(-0.44f, -0.62f, y); }
static float extra(v3 p, int* k) { *k = 4; return std::fmin(shaft(p), plinth(p)); }
// 往石料上掏的：石槽的肚子和前脸上破的窟窿、水槽里那道沟、门楣上两个卯眼、檐口的线脚
static float hollow(v3 p) {
	float d = 9.0f;
	{ const v3 e = in_block(p, TROUGH); if (std::fabs(e.x) < 0.4f && std::fabs(e.y) < 0.3f) {
		const float in = std::fmax(std::fmax(std::fabs(e.x) - 0.205f - 0.03f * e.y, e.y - 0.095f), std::fmax(e.z - 0.862f, -e.z - 0.40f));
		const v3 h = V((e.x - 0.035f) / 1.25f, e.y + 0.075f, 0.0f); const float hole = std::fmax(std::hypot(h.x, h.y) - 0.128f - 0.045f * gn(V(e.x * 7.0f, e.y * 7.0f, 0.5f), 2071) - 0.018f * gn(V(e.x * 22.0f, e.y * 22.0f, e.z * 9.0f), 2072) + 0.16f * (e.z - 0.90f), std::fabs(e.z - 0.90f) - 0.12f);
		d = std::fmin(d, std::fmin(in, hole)); } }
	{ const v3 e = in_block(p, GUTTER - 1); if (std::fabs(e.x) < 0.3f) d = std::fmin(d, std::fmax(std::hypot(e.x + 0.006f * gn(p * 3.0f, 2073), e.y - 0.110f) - 0.082f, -1.4f - e.z)); }
	{ const v3 e = in_block(p, LINTEL); for (float c : {-0.330f, 0.300f}) d = std::fmin(d, std::fmax(std::fmax(std::fabs(e.x - c) - 0.042f, std::fabs(e.y - 0.010f) - 0.062f), 0.075f - e.z)); }
	return d;
}
#define CARVE(p, d) smax(d, -hollow(p), 0.008f)
#define PLUG 0.20f
#define GULLY 0.6f
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.10f, 0.50f); }
static float FRESH(v3 p) { const v3 e = in_block(p, TROUGH); return 0.40f * step01(0.20f, 0.15f, std::hypot((e.x - 0.035f) / 1.25f, e.y + 0.075f)) * step01(0.82f, 0.86f, e.z); }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 3.30f, 0.050f, 1.62f, 0.86f, 1}, {1, 2.05f, 0.022f, 0.52f, 0.16f, 2}, {1, 0.92f, 0.018f, -0.05f, -0.30f, 3}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define ROCK_BED(p) (0.7f * (p).z + 0.4f * (p).x)
#define ROCK_LIP(p) 9.0f
#define ROUGH_PITS 0.26f
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < STEPS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : AT.kind == 4 ? (p.x > 2.0f ? p.y - 1.4565f + 0.01f : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.30f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
