// 沟汊滩（水里的一片泥滩，九米宽、六米深）：退了水露出来的一层薄泥，让水割出几棵树一样的沟：
// 镜头贴着水面往里看，横着的沟全让泥埂挡住，所以大沟都顺着往里走，左一弯右一弯地退到岸根下，弯里一截一截亮着水；两边岔出小沟，越往梢头越窄。
// 泥面不是一张平板：一坨一坨微微鼓着，低的地方汪着一层水膜，平得像镜子，映着天；鼓起来的泥疙瘩是黑的，顶上一粒一粒碎光。
// 四边都没进水里，跟旁边不用接。原点还是路中线、走路的面上：水面 y = -0.90，泥滩在路前头 z 3.3 到 9.3。
#include "core.hpp"
#define FLOOR_Y -1.15f
static const box BOX = {{-4.70f, -1.20f, 3.10f}, {4.70f, -0.70f, 9.50f}};
#include "cliff.hpp"
#include "scan.hpp"
static const float WATER = -0.90f;

// ---------------- 沟：先走出一条条折线，再摊到一厘米一格的平面图上 ----------------
struct creek { std::vector<v3> p; };                           // x、z 是位置，y 是半宽
static std::vector<creek> CREEKS;
static float turnrnd(uint32_t& h) { h = mixh(h + 0x9e37u); return rnd(h); }
// 从 a 起朝 dir（弧度）走 len 米，弯成一段一段的弓；半宽从 w0 变到 w1
static creek wander(float x, float z, float dir, float len, float w0, float w1, float wave, float bend, uint32_t h) {
	creek c; const float ds = 0.03f; const int n = std::max(3, (int)(len / ds)); float ph = turnrnd(h) * 6.283f, a2 = turnrnd(h) * 50.0f;
	for (int i = 0; i <= n; i++) {
		float s = i * ds, t = (float)i / n, w = wave * (0.75f + 0.5f * (0.5f + gn(V(s * 0.5f, a2, 0), 7)));
		float th = dir + bend * std::sin(ph + s / w * 6.283f) + 0.55f * gn(V(s * 1.3f / wave, a2, 3), 9);
		c.p.push_back(V(x, mix(w0, w1, std::pow(t, 0.8f)) * (1.0f + 0.35f * gn(V(s * 2.6f, a2, 5), 13)), z));
		x += std::cos(th) * ds; z += std::sin(th) * ds;
	}
	return c;
}
static void grow() {
	// 大沟从前头的口子倒着往里走，越往里越窄
	CREEKS.push_back(wander(1.55f, 9.35f, -1.5708f - 0.20f, 8.6f, 0.50f, 0.060f, 3.1f, 1.02f, 41));
	CREEKS.push_back(wander(-2.75f, 9.35f, -1.5708f + 0.25f, 6.6f, 0.27f, 0.035f, 2.0f, 1.00f, 63));
	CREEKS.push_back(wander(3.95f, 8.90f, -1.5708f + 0.10f, 4.4f, 0.17f, 0.028f, 1.5f, 0.90f, 87));
	const float lead[3] = {0.8f, 0.5f, 0.4f};
	uint32_t h = 977;
	for (int one = 0; one < 3; one++) {
	const creek trunk = CREEKS[one]; float next = lead[one]; int side = 1;
	for (size_t i = 0; i + 5 < trunk.p.size(); i++) {
		float s = i * 0.03f; if (s < next) continue;
		next = s + mix(0.45f, 1.15f, turnrnd(h)); side = turnrnd(h) < 0.75f ? -side : side;
		v3 a = trunk.p[i], b = trunk.p[i + 4]; float dir = std::atan2(b.z - a.z, b.x - a.x) + side * mix(0.75f, 1.25f, turnrnd(h)), len = mix(0.9f, 2.6f, turnrnd(h)) * (0.65f + 0.35f * a.y / 0.3f), w = std::fmin(a.y * 0.55f, mix(0.05f, 0.12f, turnrnd(h)));
		creek t = wander(a.x, a.z, dir, len, w, 0.014f, 0.95f, 0.75f, mixh(h + 5)); CREEKS.push_back(t);
		float nx = 0.22f; int sd = side;
		for (size_t j = 0; j + 5 < t.p.size(); j++) {
			float q = j * 0.03f; if (q < nx) continue;
			nx = q + mix(0.14f, 0.42f, turnrnd(h)); sd = -sd;
			v3 c = t.p[j], d = t.p[j + 4]; float dr = std::atan2(d.z - c.z, d.x - c.x) + sd * mix(0.7f, 1.2f, turnrnd(h));
			CREEKS.push_back(wander(c.x, c.z, dr, mix(0.18f, 0.75f, turnrnd(h)) * (1.1f - q / len * 0.7f), std::fmin(c.y * 0.6f, 0.030f), 0.006f, 0.38f, 0.6f, mixh(h + 7)));
		}
	}
	}
}
static std::vector<float> MAP, WET; static const float CELL = 0.010f; static int MX, MZ;
// 泥滩的样子：几片大小不一的泥连在一起，前头伸出两条泥舌，边上散着两小片。x、z 是中心，rx、rz 是半径
struct lobe { float x, z, rx, rz, turn; };
static const lobe LOBE[] = { {-1.55f, 5.15f, 2.55f, 1.55f, 0.10f}, {1.75f, 4.95f, 1.75f, 1.30f, -0.12f}, {3.35f, 6.25f, 0.95f, 0.75f, 0.5f}, {-2.35f, 7.55f, 1.75f, 0.62f, -0.22f}, {0.55f, 7.05f, 1.35f, 0.85f, 0.35f}, {2.45f, 8.35f, 1.15f, 0.42f, 0.18f}, {-4.05f, 6.55f, 0.36f, 0.26f, 0.3f}, {-0.35f, 8.80f, 0.62f, 0.22f, -0.1f} };
static float isle(float x, float z) {                          // 离四边还有多远（米），里头是正的：外圈歪歪扭扭
	x += 0.34f * gn(V(x * 0.8f, 0, z * 0.8f), 25) + 0.12f * gn(V(x * 2.3f, 0, z * 2.3f), 26); z += 0.34f * gn(V(x * 0.8f, 5, z * 0.8f), 27) + 0.12f * gn(V(x * 2.3f, 5, z * 2.3f), 28);
	float d = 9.0f;
	for (const lobe& o : LOBE) {
		float c = std::cos(o.turn), s = std::sin(o.turn), u = (x - o.x) * c + (z - o.z) * s, v = (z - o.z) * c - (x - o.x) * s, k0 = std::sqrt(sqr(u / o.rx) + sqr(v / o.rz)), k1 = std::sqrt(sqr(u / (o.rx * o.rx)) + sqr(v / (o.rz * o.rz)));
		d = smin(d, k0 < 1e-4f ? -std::fmin(o.rx, o.rz) : k0 * (k0 - 1.0f) / std::fmax(k1, 1e-4f), 0.32f);
	}
	float edge = std::fmin(std::fmin(4.60f - std::fabs(x), z - 3.22f), 9.36f - z);
	return std::fmin(-d + 0.17f * gn(V(x * 1.4f, 0, z * 1.6f), 22) + 0.08f * gn(V(x * 3.4f, 0, z * 3.4f), 23) + 0.035f * gn(V(x * 9.0f, 0, z * 9.0f), 24), edge);
}
static void paint_map() {
	grow();
	MX = (int)((BOX.hi.x - BOX.lo.x) / CELL) + 2; MZ = (int)((BOX.hi.z - BOX.lo.z) / CELL) + 2; MAP.assign((size_t)MX * MZ, 0.0f); WET = MAP;
	std::vector<float> D((size_t)MX * MZ, 9.0f), W((size_t)MX * MZ, 0.01f);        // 离沟边多远（沟里是负的）、那条沟半宽多少
	for (const creek& c : CREEKS) for (size_t i = 0; i + 1 < c.p.size(); i++) {
		v3 a = c.p[i], b = c.p[i + 1]; const float R = a.y + 0.22f;
		int x0 = clampi((int)((std::fmin(a.x, b.x) - R - BOX.lo.x) / CELL), 0, MX - 1), x1 = clampi((int)((std::fmax(a.x, b.x) + R - BOX.lo.x) / CELL), 0, MX - 1), z0 = clampi((int)((std::fmin(a.z, b.z) - R - BOX.lo.z) / CELL), 0, MZ - 1), z1 = clampi((int)((std::fmax(a.z, b.z) + R - BOX.lo.z) / CELL), 0, MZ - 1);
		float ux = b.x - a.x, uz = b.z - a.z, uu = std::fmax(ux * ux + uz * uz, 1e-8f);
		for (int z = z0; z <= z1; z++) for (int x = x0; x <= x1; x++) {
			float px = BOX.lo.x + x * CELL - a.x, pz = BOX.lo.z + z * CELL - a.z, t = sat((px * ux + pz * uz) / uu), w = mix(a.y, b.y, t), d = std::sqrt(sqr(px - ux * t) + sqr(pz - uz * t)) - w;
			size_t k = (size_t)z * MX + x; if (d < D[k]) D[k] = d, W[k] = w;
		}
	}
	#pragma omp parallel for
	for (int z = 0; z < MZ; z++) for (int x = 0; x < MX; x++) {
		size_t k = (size_t)z * MX + x; float X = BOX.lo.x + x * CELL, Z = BOX.lo.z + z * CELL, d = D[k], w = W[k];
		// 泥面：一坨一坨鼓着；低处汪着水膜，水膜是平的
		float far = sat((Z - 3.35f) / 5.8f), lie = -0.785f - 0.105f * far + 0.050f * gn(V(X * 0.45f, 0, Z * 0.6f), 31) + 0.022f * gn(V(X * 1.3f, 0, Z * 1.6f), 32);
		float mud = lie + 0.030f * fbm(V(X * 2.6f, 0, Z * 3.2f), 3, 33) + 0.008f * fbm(V(X * 11.0f, 0, Z * 13.0f), 2, 35), film = lie + 0.016f * gn(V(X * 0.8f, 3, Z * 1.1f), 37) - 0.001f;
		float deep = 0.030f + 0.32f * w, bank = 0.020f + 0.13f * w, wob = 0.018f * gn(V(X * 9.0f, 0, Z * 9.0f), 34) * sat(w * 12.0f);
		mud += 0.016f * sat(w * 9.0f) * bell(d - 0.05f, 0.05f);                                                    // 沟沿上淤起来一点
		film -= 0.05f * step01(0.16f, 0.0f, d);                                                                      // 挨着沟的地方存不住水
		float y = std::fmax(mud, film);
		y -= deep * step01(bank, -bank * 1.3f, d + wob) * (1.0f + 0.25f * step01(0.0f, -w, d));
		float shore = isle(X, Z), nip = sat(0.5f + 1.6f * gn(V(X * 1.1f, 9, Z * 1.1f), 38));                          // 四边没进水里：多半是缓缓地没下去，有几段让水啃出一道小坎
		y = mix(y, WATER - 0.006f + 0.10f * (y - lie), step01(0.42f, 0.02f, shore) * mix(1.0f, 0.35f, nip)); y -= 0.26f * step01(0.05f, -0.50f, shore) + 0.030f * nip * step01(0.05f, 0.01f, shore);
		WET[k] = sat((film - mud) * 260.0f) * step01(0.02f, 0.05f, d);
		MAP[k] = y;
	}
}
static const bool MAPPED = (paint_map(), true);              // 上色的时候也要查，形状是从缓存里读的那回也得有
static float look_up(const std::vector<float>& m, float x, float z) {
	float u = clampf((x - BOX.lo.x) / CELL, 0, MX - 1.001f), v = clampf((z - BOX.lo.z) / CELL, 0, MZ - 1.001f); int i = (int)u, j = (int)v; u -= i; v -= j;
	const float* q = &m[(size_t)j * MX + i];
	return mix(mix(q[0], q[1], u), mix(q[MX], q[MX + 1], u), v);
}
static float ground(float x, float z) { return look_up(MAP, x, z); }
static float film(v3 p) { return look_up(WET, p.x, p.z); }                                                          // 水膜：1 是汪着水的平面
static const lumpq CLOD[] = { knock({{-0.55f, -0.79f, 3.95f}, {0.19f, 0.08f, 0.14f}, 0.5f, 0.1f, 0.1f, 71}), knock({{-3.45f, -0.82f, 4.70f}, {0.14f, 0.07f, 0.11f}, -0.4f, 0.1f, -0.1f, 73}), knock({{2.75f, -0.80f, 4.25f}, {0.23f, 0.09f, 0.16f}, 1.1f, 0.1f, 0.1f, 75}) };
static float base(v3 p) {
	float d = (p.y - ground(p.x, p.z)) * 0.80f;
	for (const lumpq& b : CLOD) d = smin(d, lump_d(p, b, 0.05f) - 0.020f * crumbs(p, 0.10f, 45), 0.03f);              // 岸上冲下来的几块土，泡软了
	return d;
}
static float fresh(v3 p) { return 0.0f; }
static const earth& MAIN() { static const earth c{coat("excavated_soil_wall", 0.16f, 0.6f, 0.0f, 0.2f, 0.5f, 0.8f, 0.5f), coat("damp_beach_sand_02", 0.60f, 1.4f, 65.0f, 0.3f, 0.1f, 1.7f, 0.7f), 0.55f, 0.85f}; return c; }
#include "dress.hpp"
extern "C" void prepare() {
	EDGE = 0.25f; SHUT = 0;
	quarry(BOX, {0.018f, 0.0085f, 1.5f, 0, 0, 0.045f, 0.8f}, base, [](v3 p, v3 n) { return 0.0f; });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("damp_sand", 0.12f, 0.9f, 20.0f, 0.4f, 0.9f, 0.45f, 0.5f); return c; }
static const float TONE = 0.80f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
static float under(v3 p) { return 9.0f; }
static float wet_at(v3 p) { return sat(0.55f + 0.50f * step01(0.055f, 0.0f, p.y - WATER + 0.02f * gn(p * V(2.4f, 0.5f, 2.4f), 411)) + 0.35f * gn(p * V(0.9f, 0, 0.9f), 413)); }
#define OWN_SKIN
#define OWN_SOIL
#include "soil.hpp"
static float skin(v3 p) {                                     // 水膜上头没有凹凸
	v3 in = V(clampf(p.x, BOX.lo.x, BOX.hi.x), clampf(p.y, BOX.lo.y, BOX.hi.y), clampf(p.z, BOX.lo.z, BOX.hi.z)); float d = G.at(in), w = film(in);
	return w > 0.02f && std::fabs(d) < 0.08f && len(p - in) < 1e-5f ? mix(hide_skin(p), (p.y - ground(p.x, p.z)) * 0.9f, w) : hide_skin(p);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = soil_paint(p, n, flow, ao, cave, edge); float w = film(p);
	c.alb = c.alb * mix(1.0f, 0.45f, w); c.rough = mix(c.rough, 0.07f, w); c.damp = mix(c.damp, 1.0f, w);
	return c;
}
#include "kernels.hpp"
#include "peek.hpp"
