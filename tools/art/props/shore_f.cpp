// 崖脚前一间的水边（十四米长，x -3.0 到 11.2）：一整层厚石头，水从底下掏进去一道黑槽，石头一长截一长截地断，断开的地方有一截栽进水里、有一截只剩半边。
// 跟崖脚后那条（shore_d、e，一层一层薄的斜石坎）不是一种：这条厚、整、上沿磨圆了，一条宽窄不一的黑槽贴着水。坐标是那间试验房自己的：路面 0，水面 -0.38。
// 路沿缺多少照那间房原来的走（build_shore.py 的 lip），人走的线不动。它前头那段塌进水里的木头路沿（x 1.2 到 3.4）是别处的，那儿矮下去给它让地方。
#include "core.hpp"
#define FLOOR_Y -0.58f
static const box BOX = {{-3.30f, -0.58f, 0.10f}, {11.40f, 0.12f, 3.60f}};
#include "cliff.hpp"
#include "scan.hpp"
static const float WATER = -0.38f;
static const float LIP_[201] = {0.239f,0.229f,0.215f,0.217f,0.236f,0.258f,0.254f,0.221f,0.179f,0.144f,0.134f,0.133f,0.121f,0.111f,0.113f,0.135f,0.158f,0.167f,0.163f,0.155f,0.161f,0.164f,0.157f,0.145f,0.134f,0.124f,0.104f,0.091f,0.094f,0.110f,0.129f,0.143f,0.143f,0.133f,0.127f,0.132f,0.135f,0.130f,0.117f,0.108f,0.130f,0.165f,0.189f,0.186f,0.155f,0.129f,0.113f,0.104f,0.087f,0.062f,0.055f,0.070f,0.100f,0.123f,0.119f,0.107f,0.103f,0.120f,0.160f,0.204f,0.229f,0.227f,0.212f,0.203f,0.188f,0.178f,0.182f,0.194f,0.192f,0.171f,0.149f,0.138f,0.146f,0.167f,0.184f,0.186f,0.180f,0.179f,0.180f,0.186f,0.201f,0.222f,0.240f,0.246f,0.240f,0.226f,0.214f,0.214f,0.214f,0.204f,0.181f,0.153f,0.126f,0.111f,0.113f,0.128f,0.138f,0.143f,0.140f,0.129f,0.116f,0.108f,0.098f,0.106f,0.135f,0.176f,0.198f,0.189f,0.162f,0.136f,0.132f,0.168f,0.213f,0.237f,0.232f,0.215f,0.220f,0.242f,0.267f,0.278f,0.260f,0.225f,0.202f,0.199f,0.207f,0.210f,0.205f,0.184f,0.149f,0.113f,0.082f,0.062f,0.061f,0.079f,0.099f,0.090f,0.061f,0.037f,0.036f,0.074f,0.128f,0.169f,0.186f,0.186f,0.187f,0.189f,0.185f,0.172f,0.151f,0.140f,0.146f,0.155f,0.153f,0.131f,0.096f,0.073f,0.078f,0.103f,0.127f,0.144f,0.156f,0.161f,0.164f,0.170f,0.165f,0.160f,0.163f,0.175f,0.184f,0.182f,0.176f,0.173f,0.180f,0.202f,0.215f,0.205f,0.177f,0.158f,0.161f,0.188f,0.232f,0.272f,0.285f,0.277f,0.260f,0.243f,0.232f,0.229f,0.226f,0.219f,0.207f,0.191f,0.181f,0.181f,0.185f,0.183f,0.173f,0.168f,0.165f,0.161f,0.153f};      // 路沿缺多少，x 从 -4 起，一格十厘米
static inline float line(float x) { const float t = clampf((x + 4.0f) * 10.0f, 0.0f, 199.99f); const int i = (int)t; return 1.75f - mix(LIP_[i], LIP_[i + 1], t - i); }
static inline float smooth_(float t) { t = sat(t); return t * t * (3 - 2 * t); }
static const v3 LAY = norm(V(-0.02f, 1.0f, 0.10f));
static const int SEED = 21;
// 一截一截的厚石头：从 x0 到 x1，比路沿多出来 out，顶低多少，右头再低多少（往水里栽），往前翻多少
struct block { float x0, x1, out, low, sag, roll, skew; int s; };
static const block K_[] = { {-3.6f, -0.35f, 0.42f, 0.030f, 0.02f, 0.03f, 0.10f, 11}, {-0.28f, 1.05f, 0.62f, 0.055f, 0.10f, 0.08f, -0.22f, 13}, {1.20f, 3.45f, 0.10f, 0.150f, 0.02f, 0.05f, 0.15f, 17}, {3.52f, 7.05f, 0.58f, 0.025f, -0.02f, 0.04f, 0.20f, 19},
	{7.22f, 8.10f, 0.95f, 0.150f, 0.16f, 0.22f, -0.35f, 23}, {8.18f, 11.6f, 0.36f, 0.040f, 0.03f, 0.02f, 0.25f, 29} };
static float slabs(v3 p, float* joint = nullptr) {
	float d = 9;
	for (const block& b : K_) {
		const float zz = p.z - line(p.x), u = (p.x - b.x0) / (b.x1 - b.x0), up = p.y + b.low + b.sag * u + b.roll * std::fmax(zz, -0.6f);
		const float a = b.x0 - p.x + b.skew * (zz - 0.2f) + 0.10f * (notches(p.z + 20.0f, 0.42f, b.s) - 0.5f), c = p.x - b.x1 - b.skew * (zz - 0.2f) * 0.6f + 0.10f * (notches(p.z + 20.0f, 0.37f, b.s + 1) - 0.5f);
		const float cut = 0.24f * bell(p.y - WATER - 0.05f - 0.04f * gn(V(p.x * 0.7f, 0, b.s * 1.0f), 31), 0.070f) * (0.15f + 1.2f * step01(-0.18f, 0.28f, gn(V(p.x * 0.42f, 0, b.s * 1.0f), 33)));          // 水掏进去的那道
		const float f = zz - b.out + 0.20f * (notches(p.x + 40.0f + 0.1f * p.z, 1.7f, b.s + 2) - 0.4f) + 0.07f * (notches(p.x + 40.0f, 0.5f, b.s + 3) - 0.5f) + 0.10f * gn(V(p.x * 0.6f, 0, 0), b.s) + cut;
		const float e = smax(smax(up, f * 0.93f, 0.055f), smax(a, c, 0.02f), 0.035f);                     // 上沿磨圆
		if (joint && e < d) *joint = std::fmin(std::fabs(a), std::fabs(c));
		d = std::fmin(d, e);
	}
	return d;
}
static const lumpq BITS[] = { knock({{0.62f, -0.430f, 2.72f}, {0.50f, 0.150f, 0.36f}, 0.35f, 0.16f, -0.10f, 41}), knock({{4.62f, -0.400f, 2.66f}, {0.62f, 0.140f, 0.40f}, -0.22f, 0.24f, 0.08f, 43}), knock({{6.66f, -0.470f, 2.86f}, {0.30f, 0.150f, 0.24f}, 0.9f, 0.05f, 0.12f, 47}),
	knock({{9.55f, -0.430f, 2.52f}, {0.44f, 0.150f, 0.30f}, 0.25f, 0.10f, 0.14f, 53}), knock({{-1.65f, -0.460f, 2.62f}, {0.36f, 0.150f, 0.28f}, -0.5f, 0.10f, 0.10f, 59}) };
static float form(v3 p) { return std::fmin(slabs(p), smax(p.z - line(p.x) - 0.02f + 0.10f * gn(V(p.x * 0.9f, p.y * 2.0f, 0), 61), p.y + 0.060f, 0.03f)); }
static float broken(v3 p) { float j = 9; slabs(p, &j); return sat(0.75f * step01(0.32f, 0.05f, j) + 0.12f * step01(0.20f, 0.42f, gn(p * V(0.7f, 0.4f, 0.7f), 97))); }
static const shards S = shatter(V(4.05f, -0.25f, 1.7f), V(7.8f, 0.6f, 1.7f), LAY, 4, {V(3.2f, 0.9f, 1.5f), V(0.36f, 0.16f, 0.28f), 0.024f, 2.5f, 0.12f, 0.06f}, SEED, broken);
static float mud(v3 p) { const float s = sat((p.z - line(p.x) - 0.25f) / 1.1f); return (p.y + 0.37f + 0.17f * smooth_(s) + 0.03f * gn(p * V(1.9f, 0, 1.9f), 103)) * 0.95f; }      // 水底下一薄层，只为接住石头的脚
static float base(v3 p) {
	const v3 w = warped(p, 1.7f, 0.035f, 1);
	float d = cracked(w, S, form) + 0.022f * chips(p * V(0.8f, 1.4f, 0.9f), 0.95f, 21) + 0.016f * fbm(p * 0.8f, 2, 77);
	for (const lumpq& q : BITS) d = std::fmin(d, lump_d(w, q) + 0.014f * chips(p, 0.30f, 43));
	d = smin(d, mud(p), 0.02f);
	d = smax(d, 0.22f - p.z, 0.02f);
	return smax(d, std::fmax(-3.12f - p.x + 0.25f * (p.z - 1.5f), p.x - 11.2f + 0.25f * (p.z - 1.5f)) + 0.12f * (notches(p.z + 20.0f, 0.5f, 203) - 0.5f), 0.02f);
}
static float fresh(v3 p) { return 0; }
#define LULL(p) (V(0.5f, 0.35f, 0.9f) * step01(0.02f, 0.12f, mud(p)))
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", -0.2f, V(28.5f, 4.6f, 0), V(24.0f, 5.0f, 0), V(33.0f, 5.0f, 0), 9.0f, 2.0f, 1.00f, 0.50f, 0.085f); return c; }
extern "C" void prepare() {
	EDGE = 0.55f; SHUT = 0.05f;
	hew(BOX, {0.026f, 0.0100f, 1.5f, 700, 0.0009f, 0.060f, 1.0f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * step01(WATER, WATER + 0.10f, p.y); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.12f, 1.0f, 20.0f, 0.4f, 0.6f, 0.9f, 0.3f); return c; }
static const float TONE = 0.60f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#define OWN_SKIN
#include "hide.hpp"
static float skin(v3 p) { return hide_skin(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = hide_paint(p, n, flow, ao, cave, edge);
	const float up = p.y - WATER + 0.022f * gn(p * V(2.1f, 0.4f, 2.1f), 302), slime = step01(0.095f, 0.050f, up), splash = step01(0.28f, 0.08f, up);
	c.alb = c.alb * mix(1.0f, 0.36f, slime) * mix(1.0f, 0.80f, splash); c.rough = clampf(mix(c.rough, 0.46f, 0.7f * slime), 0.40f, 1.0f); c.damp = sat(0.65f * c.damp + 0.40f * slime + 0.12f * splash);
	const float top = step01(0.30f, 0.75f, n.y) * (1.0f - slime);                                                // 朝天的湿面接着逆光，跟天一样亮：压一压，主美要 5 格以内。前脸不动，本来就黑
	c.alb = c.alb * mix(1.0f, 0.42f, top); c.rough = mix(c.rough, 0.95f, 0.9f * top); c.damp *= mix(1.0f, 0.2f, top);
	return c;
}
#include "kernels.hpp"
#include "peek.hpp"
