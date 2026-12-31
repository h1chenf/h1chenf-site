// 塌石那间的水边（十九米长，x -9.6 到 9.6）：左边是泥岸，几处叫水啃进去一口，冲下来的泥一小片一小片摊在水边上；泥里露着半截半截的老石头。
// 右边是上头掉下来的大石头砸的：路沿的石头碎成一大片一大片，往水里斜着栽，越靠近塌石碎得越大。左边软、右边硬，看得出来是哪一头塌的。
// 坐标是那间试验房自己的：路面 0，水面 -0.31。路沿缺多少照那间房原来的走（build_fall.py 的 lip），人走的线不动。x 0 到 2.6、z 2.2 往前空着：那儿有别处的一小堆碎石头。
#include "core.hpp"
#define FLOOR_Y -0.51f
static const box BOX = {{-9.90f, -0.51f, 0.10f}, {9.90f, 0.12f, 3.90f}};
#include "cliff.hpp"
#include "scan.hpp"
static const float WATER = -0.31f;
static const float LIP_[251] = {0.149f,0.114f,0.077f,0.050f,0.032f,0.022f,0.012f,0.007f,0.024f,0.056f,0.089f,0.109f,0.113f,0.124f,0.149f,0.186f,0.223f,0.255f,0.263f,0.236f,0.188f,0.152f,0.139f,0.141f,0.147f,0.139f,0.112f,0.103f,0.115f,0.142f,0.164f,0.159f,0.140f,0.125f,0.122f,0.133f,0.142f,0.135f,0.108f,0.075f,0.060f,0.065f,0.074f,0.077f,0.072f,0.064f,0.065f,0.079f,0.107f,0.133f,0.157f,0.191f,0.239f,0.289f,0.323f,0.314f,0.280f,0.247f,0.232f,0.242f,0.262f,0.262f,0.236f,0.198f,0.175f,0.161f,0.143f,0.115f,0.076f,0.038f,0.019f,0.023f,0.134f,0.370f,0.634f,0.850f,0.941f,0.947f,0.969f,1.020f,1.068f,1.031f,0.871f,0.649f,0.441f,0.296f,0.254f,0.265f,0.248f,0.223f,0.206f,0.200f,0.197f,0.202f,0.216f,0.223f,0.219f,0.200f,0.161f,0.116f,0.077f,0.055f,0.048f,0.034f,0.029f,0.044f,0.077f,0.120f,0.155f,0.167f,0.159f,0.150f,0.143f,0.131f,0.122f,0.125f,0.133f,0.132f,0.123f,0.112f,0.107f,0.111f,0.113f,0.122f,0.142f,0.169f,0.200f,0.227f,0.225f,0.192f,0.149f,0.122f,0.119f,0.142f,0.176f,0.196f,0.197f,0.195f,0.198f,0.209f,0.223f,0.223f,0.203f,0.167f,0.132f,0.118f,0.120f,0.123f,0.118f,0.100f,0.067f,0.042f,0.040f,0.062f,0.089f,0.112f,0.131f,0.148f,0.164f,0.186f,0.205f,0.205f,0.182f,0.147f,0.115f,0.086f,0.078f,0.096f,0.125f,0.158f,0.188f,0.191f,0.164f,0.131f,0.120f,0.130f,0.153f,0.171f,0.161f,0.133f,0.110f,0.102f,0.107f,0.117f,0.134f,0.140f,0.128f,0.105f,0.096f,0.105f,0.114f,0.114f,0.098f,0.098f,0.123f,0.155f,0.174f,0.162f,0.155f,0.157f,0.156f,0.143f,0.111f,0.078f,0.067f,0.082f,0.105f,0.118f,0.132f,0.144f,0.152f,0.158f,0.168f,0.176f,0.176f,0.170f,0.166f,0.166f,0.166f,0.161f,0.152f,0.144f,0.150f,0.163f,0.175f,0.173f,0.159f,0.155f,0.155f,0.154f,0.144f,0.123f,0.105f,0.097f,0.102f,0.112f,0.125f,0.134f,0.134f,0.128f,0.121f,0.115f,0.119f,0.134f,0.152f,0.165f,0.179f,0.180f,0.164f,0.141f,0.117f};      // 路沿缺多少，x 从 -13 起，一格十厘米
static inline float line(float x) { const float t = clampf((x + 13.0f) * 10.0f, 0.0f, 249.99f); const int i = (int)t; return 1.75f - mix(LIP_[i], LIP_[i + 1], t - i); }
static inline float smooth_(float t) { t = sat(t); return t * t * (3 - 2 * t); }
static const v3 LAY = norm(V(-0.10f, 1.0f, 0.16f));
static const int SEED = 33;
static inline float bay(float x, float at, float half) { return smooth_(1.0f - std::fabs(x - at) / half); }
static float eaten(float x) { return 0.62f * bay(x, -8.15f, 0.95f) + 0.34f * bay(x, -5.15f, 1.35f) + 0.52f * bay(x, -2.35f, 0.75f) + 0.16f * gn(V(x * 0.8f, 0, 0), 55); }        // 泥岸叫水啃进去几口；路本来塌的那一口在 -5.9 到 -4.4
static float soil(v3 p) {                                    // 泥岸：上头一小截直的，底下往水里摊开
	const float zz = p.z - line(p.x) - 0.24f + 0.62f * eaten(p.x), s = sat(zz / 0.34f), fan = 0.9f * std::fmax(eaten(p.x), 0.0f) + 0.18f, t = sat((zz - 0.16f) / (0.7f + fan));
	const float h = -0.045f - 0.145f * smooth_(s) - (0.115f - 0.055f * sat(fan)) * smooth_(t * 1.6f) - 0.20f * smooth_(t * 1.4f - 0.45f);
	return (p.y - h + 0.022f * gn(p * V(1.7f, 0, 1.7f), 63) + 0.012f * gn(p * V(5.0f, 0, 5.0f), 65)) * 0.80f;
}
// 泥里露着的老石头：半截半截，歪一点
static const lumpq OLD[] = { knock({{-9.05f, -0.130f, 1.74f}, {0.52f, 0.110f, 0.26f}, 0.04f, 0.05f, 0.03f, 3}), knock({{-7.02f, -0.140f, 1.82f}, {0.66f, 0.120f, 0.28f}, -0.06f, 0.10f, -0.03f, 7}), knock({{-6.25f, -0.225f, 2.06f}, {0.30f, 0.110f, 0.22f}, 0.35f, 0.16f, 0.10f, 13}),
	knock({{-4.75f, -0.275f, 2.02f}, {0.44f, 0.085f, 0.32f}, -0.30f, 0.20f, 0.12f, 17}), knock({{-3.52f, -0.150f, 1.84f}, {0.58f, 0.115f, 0.25f}, 0.05f, 0.08f, 0.04f, 19}), knock({{-1.30f, -0.160f, 1.80f}, {0.40f, 0.120f, 0.26f}, -0.12f, 0.12f, -0.06f, 23}), knock({{-2.05f, -0.300f, 2.44f}, {0.26f, 0.095f, 0.20f}, 0.7f, 0.05f, 0.12f, 29}) };
// 砸碎了的：一大片一大片往水里斜，越往右越大
static const lumpq SHARD[] = { knock({{0.12f, -0.150f, 1.72f}, {0.74f, 0.120f, 0.34f}, 0.16f, 0.14f, -0.05f, 31}), knock({{1.62f, -0.185f, 1.70f}, {0.80f, 0.125f, 0.42f}, -0.14f, 0.24f, 0.06f, 37}), knock({{3.20f, -0.140f, 1.78f}, {0.86f, 0.150f, 0.46f}, 0.20f, 0.17f, -0.07f, 41}),
	knock({{4.45f, -0.250f, 2.30f}, {0.72f, 0.130f, 0.56f}, -0.42f, 0.30f, 0.13f, 43}), knock({{5.62f, -0.155f, 1.86f}, {0.92f, 0.180f, 0.55f}, 0.10f, 0.13f, 0.09f, 47}), knock({{7.10f, -0.265f, 2.48f}, {0.98f, 0.150f, 0.70f}, 0.36f, 0.27f, -0.14f, 53}), knock({{8.60f, -0.140f, 1.92f}, {1.15f, 0.210f, 0.62f}, -0.10f, 0.11f, 0.05f, 59}),
	knock({{3.62f, -0.360f, 2.92f}, {0.34f, 0.120f, 0.26f}, 0.8f, 0.1f, 0.15f, 61}), knock({{5.66f, -0.345f, 3.02f}, {0.42f, 0.130f, 0.30f}, -0.6f, 0.12f, -0.12f, 67}), knock({{9.25f, -0.340f, 2.98f}, {0.46f, 0.140f, 0.34f}, 0.5f, 0.1f, 0.10f, 71}) };
static float stones(v3 p) { float d = 9; for (const lumpq& q : OLD) if (len(p - q.at) < q.far + 0.4f) d = std::fmin(d, lump_d(p, q)); for (const lumpq& q : SHARD) if (len(p - q.at) < q.far + 0.4f) d = std::fmin(d, lump_d(p, q)); return d; }
static float form(v3 p) {                                    // 砸碎的那头，路底下的石头也裂着
	const float f = p.z - line(p.x) + 0.06f + 0.26f * (notches(p.x + 40.0f + 0.2f * p.z, 0.95f, 73) - 0.5f) + 0.12f * p.y, top = p.y + 0.040f + 0.05f * notches(p.x + 40.0f, 0.8f, 75);
	return smax(smax(top, f, 0.02f), -0.55f - p.x + 0.4f * (p.z - 1.0f) + 0.3f * (notches(p.z + 20.0f, 0.4f, 77) - 0.5f), 0.05f);
}
static float broken(v3 p) { return sat(0.85f * step01(0.35f, 0.05f, std::fabs(p.z - line(p.x))) * step01(0.0f, 4.0f, p.x + 1.0f)); }
static const shards S = shatter(V(4.5f, -0.25f, 1.6f), V(5.8f, 0.6f, 1.6f), LAY, -6, {V(1.5f, 0.6f, 1.1f), V(0.34f, 0.16f, 0.28f), 0.034f, 6.0f, 0.22f, 0.05f}, SEED, broken);
static float base(v3 p) {
	const v3 w = warped(p, 1.5f, 0.030f, 1);
	float d = p.x > -1.6f ? cracked(w, S, form) : 9.0f;
	d = std::fmin(d, stones(w) + 0.016f * chips(p, 0.30f, 43)); d += 0.016f * fbm(p * 0.9f, 2, 77);
	const float dig = 0.20f * step01(0.2f, 2.2f, p.x);      // 右头没有泥，只在水底下垫着
	d = smin(d, soil(p) + dig, 0.030f);
	d = smax(d, 0.22f - p.z, 0.02f);
	return smax(d, std::fmax(-9.62f - p.x + 0.25f * (p.z - 1.5f), p.x - 9.62f + 0.25f * (p.z - 1.5f)) + 0.12f * (notches(p.z + 20.0f, 0.5f, 203) - 0.5f), 0.02f);
}
static float fresh(v3 p) { return 0; }
static float wetsoil(v3 p) { return soil(p) + 0.20f * step01(0.2f, 2.2f, p.x); }
#define LULL(p) (V(0.5f, 0.30f, 0.8f) * step01(0.02f, 0.12f, wetsoil(p)))
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", -0.2f, V(46.0f, 5.4f, 0), V(41.0f, 5.0f, 0), V(52.0f, 5.0f, 0), 11.0f, -6.0f, 0.95f, 0.50f, 0.080f); return c; }
extern "C" void prepare() {
	EDGE = 0.55f; SHUT = 0.05f;
	hew(BOX, {0.026f, 0.0105f, 1.5f, 600, 0.0010f, 0.050f, 1.0f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * step01(WATER, WATER + 0.08f, p.y) * mix(0.18f, 1.0f, step01(0.02f, 0.10f, stones(p))); });      // 斜着的石片上雨水少冲点，不然一道一道像褶子
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("dry_riverbed_rock", 0.10f, 1.0f, 20.0f, 0.4f, 0.9f, 0.9f, 0.3f); return c; }
static const float TONE = 0.60f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#define OWN_SKIN
#include "hide.hpp"
static float skin(v3 p) { return hide_skin(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = hide_paint(p, n, flow, ao, cave, edge);
	const float mud = step01(0.05f, 0.012f, wetsoil(p) + 0.02f * gn(p * 3.0f, 301));
	c.alb = c.alb * mix(1.0f, 0.66f, mud); c.rough = mix(c.rough, 0.86f, 0.8f * mud); c.damp *= mix(1.0f, 0.6f, mud);
	const float up = p.y - WATER + 0.018f * gn(p * V(2.1f, 0.4f, 2.1f), 302), slime = step01(0.060f, 0.025f, up), splash = step01(0.22f, 0.06f, up);
	c.alb = c.alb * mix(1.0f, mix(0.36f, 0.62f, mud), slime) * mix(1.0f, 0.80f, splash); c.rough = clampf(mix(c.rough, 0.46f, 0.7f * slime), 0.40f, 1.0f); c.damp = sat(0.65f * c.damp + 0.40f * slime + 0.12f * splash);
	return c;
}
#include "kernels.hpp"
#include "peek.hpp"
