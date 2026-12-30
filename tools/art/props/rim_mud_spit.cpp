// 水边·地底的泥滩，往外伸一截的那块：水拐弯的地方淤出来一条泥沙嘴，低低地伸进水里，越走越细，头上往右弯过去。水退一回就绕着它留一圈印子。嘴头上搁浅了一块大石头，从当中裂开，一半往外倒了；跟前让水淘出一个窝。
// 人身后卧着一块水磨圆了的大石头，半截埋着，背水的那边拖着一条淤泥尾巴。
// 右边沙嘴和岸当中兜着一小汪静水。接口跟 rim_mud 一样。人踩的面是 y = 0，水面在 -0.60，底下做到 -0.98。
#include "core.hpp"
static const box BOX = {{-2.24f, -1.04f, -1.30f}, {2.24f, 0.62f, 5.10f}};
// 小水沟走的折线：x、z、多宽
#define RUNS_A {1.30f, 0.34f, 0.014f}, {1.12f, 0.66f, 0.020f}, {1.26f, 1.00f, 0.024f}, {1.02f, 1.36f, 0.032f}, {1.10f, 1.72f, 0.045f}, {0.92f, 2.10f, 0.070f}
#define RUNS_B {1.56f, 0.86f, 0.012f}, {1.44f, 1.10f, 0.016f}, {1.24f, 1.24f, 0.022f}
#define RUNS_C {-1.50f, 0.90f, 0.014f}, {-1.58f, 1.30f, 0.020f}, {-1.46f, 1.80f, 0.034f}, {-1.60f, 2.40f, 0.060f}
// 滴水砸的坑
#define PITS_ {-0.50f, 0.36f, 0.056f}, {-0.66f, 0.50f, 0.036f}, {-0.36f, 0.52f, 0.028f}, {-0.60f, 0.24f, 0.020f}
// 陷在泥里的石头
#define FALLS \
	{{ 0.06f, -0.560f, 3.60f}, {0.24f, 0.090f, 0.18f},  0.46f,  0.12f,  0.10f, 45, 0.022f}, \
	{{-0.24f, -0.520f, 3.26f}, {0.13f, 0.085f, 0.11f}, -0.40f,  0.16f,  0.20f, 32, 0.03f}, \
	{{ 0.60f, -0.590f, 3.98f}, {0.14f, 0.080f, 0.11f},  0.70f,  0.10f,  0.14f, 33, 0.03f}, \
	{{-0.86f, -0.400f, 1.72f}, {0.10f, 0.070f, 0.08f},  0.20f,  0.20f, -0.10f, 34, 0.03f}, \
	{{ 1.62f, -0.200f, 1.12f}, {0.22f, 0.130f, 0.17f}, -0.60f,  0.12f,  0.18f, 35, 0.05f}, \
	{{ 1.40f, -0.560f, 2.34f}, {0.16f, 0.100f, 0.12f},  0.40f, -0.10f,  0.12f, 36, 0.04f}, \
	{{-1.30f, -0.040f, -0.20f}, {0.12f, 0.065f, 0.09f},  0.90f,  0.10f,  0.16f, 37, 0.03f}, \
	{{-0.02f, -0.480f, 2.96f}, {0.06f, 0.045f, 0.05f},  0.10f,  0.20f,  0.10f, 38, 0.02f}, \
	{{-0.94f,  0.060f, -0.98f}, {0.56f, 0.300f, 0.30f},  0.12f,  0.06f, -0.24f, 46, 0.05f},
#define OWN_SEED 80.0f
#define OWN_SLOPE
#define OWN_STONE
#define OWN_BACK
#include "rim_mud.hpp"
static float own_back(float x, float z) {                                              // 大石头背水那边的淤泥尾巴
	const float wx = x + 0.06f * gn(V(x * 2.0f, 0.3f, z * 2.4f), 521), foot = -0.60f - 0.20f * sat((x + 0.4f) / 1.6f) + 0.08f * gn(V(x * 1.7f, 0.7f, 0.2f), 523), t = sat((foot - z) / 0.42f);
	return (0.145f * step01(-1.00f, -0.62f, wx) * std::pow(sat(1.0f - (wx + 0.62f) / 1.60f), 1.1f) + 0.07f * step01(-1.66f, -1.36f, wx) * step01(-0.8f, -1.1f, wx)) * t * t * (3.0f - 2.0f * t);
}
// 嘴头上那块大石头：整块按一个样子做，照一道歪歪的裂崩开，大半块棱都磨圆了，歪着陷在泥里，断口朝右接着光；崩下来的小半块倒在旁边
static float own_stone(v3 p) {
	const v3 c = V(0.18f, -0.520f, 3.60f); const float far = len(p - c); if (far > 1.2f) return far - 0.85f;
	static const fallen W = {{0, 0, 0}, {0.50f, 0.250f, 0.32f}, 0.46f, 0.20f, 0.12f, 71, 0.090f};
	auto rift = [](v3 q) { return dot(q, norm(V(0.90f, 0.20f, 0.24f))) - 0.150f + 0.026f * facets(q, 0.23f, 501) + 0.020f * gn(q * 3.0f, 502); };
	auto worn = [](v3 q) { return fallen_d(q, W) + 0.046f * gn(q * 2.4f, 503) + 0.012f * gn(q * 7.0f, 504); };
	const v3 a = p - c, b = p - V(0.70f, -0.535f, 3.70f);
	static const fallen W2 = {{0, 0, 0}, {0.23f, 0.165f, 0.20f}, -0.30f, 0.16f, -0.22f, 64, 0.060f};
	const float small = smax(fallen_d(b, W2) + 0.026f * gn(b * 4.0f, 505) + 0.008f * gn(b * 11.0f, 506), dot(b, norm(V(-0.84f, 0.46f, 0.14f))) - 0.115f + 0.018f * facets(b, 0.14f, 507), 0.026f);
	return std::fmin(smax(worn(a), rift(a), 0.030f), small);
}
static float own_slope(float h, float x, float z) {
	if (z < 0.7f) return h;
	// 嘴的中线：一段弯过去的弧，t 从根到尖
	const float wx = x + 0.10f * gn(V(x * 0.9f, 0.3f, z * 0.9f), 491) + 0.035f * gn(V(x * 3.0f, 0.3f, z * 3.0f), 492);
	float best = 9.0f, at = 0.0f, side = 0.0f;
	const float ax = -0.72f, az = 0.9f, bx = -0.62f, bz = 3.0f, cx = 0.95f, cz = 4.45f;
	for (int i = 0; i <= 10; i++) { const float t = i / 10.0f, u = 1.0f - t, d = std::hypot(wx - u * u * ax - 2 * u * t * bx - t * t * cx, z - u * u * az - 2 * u * t * bz - t * t * cz); if (d < best) { best = d; at = t; } }
	for (int i = 0; i < 4; i++) {                                                         // 再往准里挪几下：不然坡上有一道道折线
		const float t = at, u = 1.0f - t, dx = u * u * ax + 2 * u * t * bx + t * t * cx - wx, dz = u * u * az + 2 * u * t * bz + t * t * cz - z, tx = 2 * u * (bx - ax) + 2 * t * (cx - bx), tz = 2 * u * (bz - az) + 2 * t * (cz - bz);
		const float bend = tx * tx + tz * tz + 2 * dx * (ax - 2 * bx + cx) + 2 * dz * (az - 2 * bz + cz);
		at = sat(t - (dx * tx + dz * tz) / std::fmax(bend, 0.3f * (tx * tx + tz * tz)));
		best = std::hypot(dx, dz); side = step01(-0.06f, 0.06f, (dz * tx - dx * tz) / std::sqrt(tx * tx + tz * tz));
	}
	const float wide = mix(0.66f, 0.27f, at) * (1.0f + 0.22f * gn(V(at * 4.0f, 0.5f, 0.5f), 493)), q = best / wide * mix(0.92f, 1.18f, side);              // 靠右（里湾）陡一点
	const float crest = mix(-0.20f, -0.555f, std::pow(at, 0.72f)) + 0.03f * gn(V(at * 5.0f, 0.2f, 0.9f), 494) - 0.35f * std::fmax(at - 0.93f, 0.0f), spit = crest - 0.105f * q * q / (1.0f + 0.22f * q) - 0.30f * sqr(std::fmax(q - 1.45f, 0.0f));
	return smax(h, spit, 0.05f);
}
