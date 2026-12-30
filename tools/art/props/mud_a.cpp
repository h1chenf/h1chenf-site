// 沟汊滩（水里的一片泥滩，九米宽、六米深）：退了水露出来的一层薄泥，几乎是平的，让水割出一棵树一样的沟：
// 一条弯弯的大沟从左后流到右前，两边岔出小沟，小沟再岔出更细的，越往梢头越窄越浅。大沟里有水，映着天；泥面又湿又亮，是一粒一粒的碎光。
// 四边都没进水里，跟旁边不用接。原点还是路中线、走路的面上：水面 y = -0.90，泥滩在路前头 z 3.3 到 9.3。
#include "core.hpp"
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
	// 大沟：从右前的口子倒着往左后走，越往里越窄
	CREEKS.push_back(wander(3.75f, 9.25f, 3.1416f + 0.62f, 10.6f, 0.36f, 0.055f, 2.7f, 0.92f, 41));
	CREEKS.push_back(wander(-3.10f, 9.20f, -1.5708f + 0.30f, 5.4f, 0.21f, 0.030f, 1.7f, 0.95f, 63));                 // 左边另一条小的，自己进水
	uint32_t h = 977;
	for (int one = 0; one < 2; one++) {
	const creek trunk = CREEKS[one]; float next = one ? 0.5f : 0.9f; int side = 1;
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
static std::vector<float> MAP; static const float CELL = 0.010f; static int MX, MZ;
static float isle(float x, float z) {                          // 离四边还有多远（米），里头是正的：外圈歪歪扭扭
	float q = 0.55f * gn(V(x * 0.42f, 0, z * 0.42f), 21) + 0.20f * gn(V(x * 1.3f, 0, z * 1.3f), 22) + 0.06f * gn(V(x * 4.0f, 0, z * 4.0f), 23);
	float ex = 4.25f - std::fabs(x), ez = std::fmin(z - 3.35f, 9.15f - z);
	return std::fmin(ex, ez) + q;
}
static void paint_map() {
	grow();
	MX = (int)((BOX.hi.x - BOX.lo.x) / CELL) + 2; MZ = (int)((BOX.hi.z - BOX.lo.z) / CELL) + 2; MAP.assign((size_t)MX * MZ, 0.0f);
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
		float far = sat((Z - 3.35f) / 5.8f), y = -0.800f - 0.115f * far + 0.070f * gn(V(X * 0.50f, 0, Z * 0.7f), 31) + 0.030f * gn(V(X * 1.5f, 0, Z * 1.9f), 32) + 0.007f * gn(V(X * 5.0f, 0, Z * 5.0f), 33);
		float deep = 0.030f + 0.30f * w, bank = 0.020f + 0.12f * w, wob = 0.018f * gn(V(X * 9.0f, 0, Z * 9.0f), 34) * sat(w * 12.0f);
		y += 0.014f * sat(w * 9.0f) * bell(d - 0.05f, 0.05f);                                                      // 沟沿上淤起来一点
		y -= deep * step01(bank, -bank * 1.3f, d + wob) * (1.0f + 0.25f * step01(0.0f, -w, d));
		y -= 0.34f * step01(0.30f, -0.45f, isle(X, Z));                                                              // 四边没进水里
		MAP[k] = y;
	}
}
static float ground(float x, float z) {
	float u = clampf((x - BOX.lo.x) / CELL, 0, MX - 1.001f), v = clampf((z - BOX.lo.z) / CELL, 0, MZ - 1.001f); int i = (int)u, j = (int)v; u -= i; v -= j;
	const float* q = &MAP[(size_t)j * MX + i];
	return mix(mix(q[0], q[1], u), mix(q[MX], q[MX + 1], u), v);
}
static const lumpq CLOD[] = { knock({{-1.35f, -0.83f, 4.55f}, {0.19f, 0.08f, 0.14f}, 0.5f, 0.1f, 0.1f, 71}), knock({{0.62f, -0.86f, 5.35f}, {0.14f, 0.07f, 0.11f}, -0.4f, 0.1f, -0.1f, 73}), knock({{2.35f, -0.85f, 4.35f}, {0.23f, 0.09f, 0.16f}, 1.1f, 0.1f, 0.1f, 75}) };
static float base(v3 p) {
	float d = (p.y - ground(p.x, p.z)) * 0.80f;
	for (const lumpq& b : CLOD) d = smin(d, lump_d(p, b, 0.04f) + 0.012f * chips(p, 0.10f, 45), 0.03f);              // 岸上冲下来的几块土，泡软了
	return d;
}
static float fresh(v3 p) { return 0.0f; }
static const earth& MAIN() { static const earth c{coat("excavated_soil_wall", 0.16f, 0.6f, 0.0f, 0.2f, 0.5f, 0.8f, 0.5f), coat("damp_beach_sand_02", 0.60f, 1.4f, 65.0f, 0.3f, 0.1f, 1.7f, 0.7f), 0.55f, 0.85f}; return c; }
#include "dress.hpp"
extern "C" void prepare() {
	EDGE = 0.25f;
	paint_map();
	quarry(BOX, {0.018f, 0.0085f, 1.5f, 0, 0, 0.045f, 0.8f}, base, [](v3 p, v3 n) { return 0.0f; });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("damp_sand", 0.12f, 0.9f, 20.0f, 0.4f, 0.9f, 0.45f, 0.5f); return c; }
static const float TONE = 1.0f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
static float under(v3 p) { return 9.0f; }
static float wet_at(v3 p) { return sat(0.62f + 0.50f * step01(0.055f, 0.0f, p.y - WATER + 0.02f * gn(p * V(2.4f, 0.5f, 2.4f), 411)) + 0.35f * gn(p * V(0.9f, 0, 0.9f), 413)); }
#define OWN_SKIN
#include "soil.hpp"
#include "kernels.hpp"
#include "peek.hpp"
