// 塌岸（路前头的水边，八米宽）：一道半人高的土岸，脚让水掏空了，正中塌下来半圆的一大片，一圈一圈往水里退，像坐塌的看台。
// 每一圈都裂成几截，各歪各的；最底下化成一摊泥舌头伸进水里。岸边沿有一层草根网着的黑土，土掉了它还探在外头。
// 背光照亮的是每一圈朝天的那一溜，弯弯的几道；立着的土壁全黑。
// 原点在路中线、走路的面上。水面 y = -0.90，台面 -0.60；z 1.58 往后、-0.60 往上空出来给路。两头落到台面，跟旁边一块接。
#include "core.hpp"
#define FLOOR_Y -0.90f
static const box BOX = {{-4.17f, -1.24f, 1.20f}, {4.17f, 0.06f, 4.50f}};
#include "cliff.hpp"
#include "scan.hpp"
static const float WATER = -0.90f, CX = -0.55f, CZ = 3.98f;

static float ends(float x) { return step01(2.55f, 4.0f, std::fabs(x)); }                                                  // 两头往里收、往下落
static float land(float x, float z) { return -0.17f + 0.045f * gn(V(x * 0.8f, 0, z * 0.8f), 3) + 0.018f * gn(V(x * 3.1f, 0, z * 3.1f), 4) - 0.44f * ends(x) - 0.05f * x / 4.0f; }
static float brink(float x) { return 2.72f + (0.20f * gn(V(x * 0.55f, 1, 0), 5) + 0.075f * gn(V(x * 2.2f, 1, 0), 6) + 0.03f * gn(V(x * 6.5f, 1, 0), 7)) * step01(4.1f, 3.2f, std::fabs(x)) - 1.06f * ends(x); }
struct spot { float e, a; };                                  // 离塌口圆心多远（横着压扁）、朝哪个方向（0 是正后头）
static spot at_(v3 p) { float x = (p.x - CX) / 1.30f, z = CZ - p.z; return {std::sqrt(x * x + z * z), std::atan2(x, z)}; }
static float ring(int k, float a) { static const float r[4] = {2.04f, 1.70f, 1.31f, 0.93f}; return r[k] + 0.11f * gn(V(a * 1.7f, k * 3.0f, 0), 11) + 0.035f * gn(V(a * 7.0f, k * 3.0f, 0), 12); }
static const float DROP[3] = {-0.40f, -0.585f, -0.745f};      // 三圈各塌到多低
static float cut(int k, int i) { static const float n[3] = {0.62f, 0.86f, 1.05f}; return (i + 0.42f * (rnd1(i, 31 + k) - 0.5f)) * n[k] + 0.21f * k; }      // 每圈从哪儿裂开（角度）
static float slump(v3 p) {                                    // 塌下来的那几圈
	spot s = at_(p); float d = 9;
	if (s.e > 2.6f) return 0.5f;
	for (int k = 0; k < 3; k++) {
		static const float n[3] = {0.62f, 0.86f, 1.05f};
		int c = (int)std::floor((s.a - 0.21f * k) / n[k] + 0.5f);
		for (int i = c - 1; i <= c + 1; i++) {
			float a0 = cut(k, i), a1 = cut(k, i + 1); if (a1 < -1.7f || a0 > 1.7f) continue;
			float am = (a0 + a1) * 0.5f, r0 = ring(k + 1, s.a), r1 = ring(k, s.a), rm = (r0 + r1) * 0.5f, x = p.x - (CX + 1.30f * rm * std::sin(am)), z = p.z - (CZ - rm * std::cos(am));
			uint32_t h = hsh(k, i, 3, 41); auto R = [&](int q) { return rnd(mixh(h + q)) * 2 - 1; };
			float top = DROP[k] + 0.055f * R(1) - (0.10f + 0.13f * R(2)) * x + (0.05f + 0.14f * R(3)) * z + 0.02f * gn(p * V(2.6f, 0, 2.6f), 43);
			top -= 0.75f * step01(0.95f, 1.60f, std::fabs(am)) + 0.30f * step01(0.2f, 1.0f, std::fabs(s.a)) * step01(0.75f, 1.5f, std::fabs(s.a));                      // 到两边就沉进水里
			float gap = 0.012f + 0.022f * rnd(mixh(h + 9)), lean = 0.10f * (top - p.y);
			float b = std::fmax(std::fmax(s.e - r1 + gap - lean * 0.3f, r0 + gap * 0.5f - s.e - lean * 0.4f), std::fmax(a0 - s.a, s.a - a1) * std::fmax(s.e, 0.4f) + gap);
			d = std::fmin(d, smax(p.y - top, b, 0.030f));
		}
	}
	return d;
}
static float toe(v3 p) {                                      // 泥舌头
	float x = (p.x + 0.35f) / 1.55f, z = p.z - 3.02f, r = std::sqrt(x * x + sqr(z > 0 ? z / 1.05f : z / 0.8f)) + 0.12f * gn(p * V(1.1f, 0, 1.1f), 51);
	float y = -0.795f - 0.115f * r * r + 0.012f * std::sin(r * 19.0f + 3.0f * gn(p * V(1.5f, 0, 1.5f), 52)) * step01(0.4f, 0.9f, r) + 0.022f * fbm(p * V(3.0f, 0, 3.0f), 3, 53);
	return (p.y - y) * 0.85f;
}
static float wall_(v3 p, float top, float back) {             // 岸的立面：back = 往外出了岸线几米。草根网着的头一层探出来，底下凹进去，水线上掏空
	float t = top - p.y, lip = 0.055f + 0.045f * gn(p * V(3.3f, 0, 3.3f), 61) + 0.020f * gn(p * V(11.0f, 0, 11.0f), 62);
	return back - lip * step01(0.095f, 0.070f, t + 0.02f * gn(p * V(5.0f, 0, 5.0f), 63)) + 0.075f * bell(t - 0.17f, 0.09f) + 0.10f * bell(p.y - WATER - 0.03f, 0.10f) - 0.07f * step01(0.25f, 0.65f, t);
}
static const lumpq CLOD[] = { knock({{0.62f, -0.80f, 3.52f}, {0.20f, 0.12f, 0.16f}, 0.5f, 0.2f, 0.2f, 71}), knock({{-1.62f, -0.84f, 3.62f}, {0.26f, 0.13f, 0.20f}, -0.4f, 0.1f, -0.2f, 73}), knock({{-0.25f, -0.83f, 3.95f}, {0.13f, 0.08f, 0.11f}, 1.1f, 0.2f, 0.3f, 75}),
	knock({{1.55f, -0.88f, 3.25f}, {0.17f, 0.11f, 0.13f}, 0.2f, -0.2f, 0.2f, 77}), knock({{2.45f, -0.86f, 3.02f}, {0.22f, 0.13f, 0.17f}, 0.9f, 0.15f, -0.3f, 79}), knock({{-2.95f, -0.90f, 3.05f}, {0.15f, 0.10f, 0.12f}, -0.8f, 0.2f, 0.1f, 81}) };

static float bank(v3 z) {
	float top = land(z.x, z.z); spot s = at_(z);
	float front = wall_(z, top, z.z - brink(z.x)), scar = wall_(z, top, ring(0, s.a) - s.e);                      // 出了岸线、进了塌口，都是空的
	return smax(z.y - top, std::fmax(front, scar), 0.016f);
}
static float broken(v3 p) { spot s = at_(p); return step01(0.55f, 0.05f, std::fmin(std::fabs(p.z - brink(p.x)), std::fabs(ring(0, s.a) - s.e))); }
static const shards S = shatter(V(0, -0.7f, 2.4f), V(4.6f, 1.1f, 2.2f), V(0.02f, 1, 0.05f), 7, {V(1.1f, 0.9f, 0.8f), V(0.26f, 0.40f, 0.20f), 0.045f, 5.0f, 0.45f, 0.10f}, 83, broken);
static float base(v3 p) {
	v3 w = warped(p, 0.9f, 0.045f, 1);
	float d = cracked(w, S, bank);
	d = std::fmin(d, slump(w));
	d = smin(d, toe(p), 0.05f);
	d += 0.008f * chips(p, 0.30f, 21) + 0.026f * fbm(p * 1.6f, 3, 77);
	for (const lumpq& b : CLOD) d = smin(d, lump_d(p, b, 0.07f), 0.018f);
	if (d < 0.12f && d > -0.12f) {                             // 断口、土台的边都是疙瘩：大的一拳，小的一指节；往水里去就化开了
		float dry = step01(-0.90f, -0.76f, p.y); v3 q = p + V(gn(p * 4.0f, 86), gn(p * 4.0f, 87), gn(p * 4.0f, 88)) * 0.03f;
		d -= dry * (0.034f * crumbs(q * V(1.0f, 1.25f, 1.0f), 0.135f, 91) + 0.016f * crumbs(q, 0.056f, 92));
	}
	// 路底下那一溜：两头高低前后都一样，跟旁边的接得上
	float at = 1.80f + 0.10f * gn(p * V(0.9f, 1.4f, 0.9f), 61) * step01(4.1f, 3.4f, std::fabs(p.x));
	d = smin(d, smax(p.z - at, p.y + 0.64f, 0.05f), 0.04f);
	d = smin(d, p.y - WATER + 0.07f + 0.10f * (p.z - 1.8f) + 0.03f * gn(p * V(1.3f, 0, 1.3f), 65), 0.06f);
	return carve(d, std::fmax(p.z - 1.58f, -0.605f - p.y), 0.012f);
}
static float fresh(v3 p) { return 0.0f; }

static const earth& MAIN() { static const earth c{coat("excavated_soil_wall", 0.30f, 1.0f, 0.0f, 0.2f, 0.5f, 1.15f, 0.5f), coat("brown_mud_03", 0.24f, 1.0f, 25.0f, 0.3f, 0.1f, 0.9f, 0.5f), 0.45f, 0.80f}; return c; }
#include "dress.hpp"
extern "C" void prepare() {
	EDGE = 0.10f; SHUT = 0.05f;
	quarry(BOX, {0.020f, 0.0085f, 1.8f, 1100, 0.0013f, 0.045f, 0.8f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * step01(WATER, WATER + 0.10f, p.y); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("brown_mud_03", 0.06f, 0.7f, 70.0f, 0.4f, 0.9f, 0.6f, 0.4f); return c; }
static const float TONE = 2.2f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
static float under(v3 p) {
	spot s = at_(p);
	if (s.e > ring(0, s.a) - 0.05f) return land(p.x, p.z) - p.y;
	int k = s.e > ring(1, s.a) ? 0 : (s.e > ring(2, s.a) ? 1 : 2);
	return DROP[k] + 0.03f - p.y;
}
static float wet_at(v3 p) { return step01(0.24f, 0.04f, p.y - WATER + 0.05f * gn(p * V(1.4f, 0.5f, 1.4f), 411) + 0.02f * gn(p * 6.0f, 412)); }
#define OWN_SKIN
#include "soil.hpp"
#include "kernels.hpp"
#include "peek.hpp"
