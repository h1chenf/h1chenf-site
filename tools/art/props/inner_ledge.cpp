// 路里头那半边，叁：山石自己从土里露出来。修路的人没绕开，把挡路的那一截凿平了，当成路面；再往里凿不动的，一层一层留在那儿，成了一溜矮台子，坐得下人。
// 谁做的：天生的石层，路这边一半是人凿的，面上还留着一道一道斜錾印。怎么坏的：雨顺着层缝往里灌，冬天一冻，掰下来几块，就近躺着。
// 影子：路面往里抬起两三级矮台子，断断续续，每级底下一道黑；左右两头是石板，照着石头的边现敲的。
static const int VAR = 160;
#include "inner.hpp"
#define OWN_EXTRA
static inline float ragged(float x, float z, int s) { return 0.11f * gn(V(x * 1.9f, 0.5f, z * 2.4f), s) + 0.045f * gn(V(x * 6.0f, 0.5f, z * 6.5f), s + 1); }
static inline float reach(float x, float z) { return std::fmax(2.36f - 0.16f * (z + 1.8f) - x, x - 5.70f - 0.22f * (z + 1.8f)) + ragged(x, z, 16001); }      // 山石露到哪儿：里头是负的
static float LAND(float x, float z, float y) {
	const float in = step01(-2.30f, -2.95f, z), n = gn(V(x * 0.8f, 0.5f, z * 1.5f), 16011), m = gn(V(x * 2.3f, 0.5f, z * 3.0f), 16012);
	y += in * (0.028f * n + 0.022f * m) + hump(x, z, 1.05f, -3.02f, 0.80f, 0.36f, 0.055f) + hump(x, z, 6.85f, -3.04f, 0.85f, 0.38f, 0.070f) + hump(x, z, 5.95f, -2.72f, 0.42f, 0.32f, 0.040f);
	return y + 0.060f * step01(0.35f, -0.25f, reach(x, z)) * step01(-2.75f, -3.25f, z);                                                   // 石头后头积的土
}
static float SPARED(float, float z) { return 0.5f * step01(-2.0f, -2.6f, z); }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float in = step01(-2.2f, -2.9f, z); m.sod = -0.12f + 0.36f * in; m.grit = 0.12f * (1.0f - in) - 0.06f + 0.20f * bell(reach(x, z), 0.12f); m.litter = -0.06f + 0.14f * in; return m; }
static float BRIGHT(float x, float z) { return reach(x, z) < 0.05f ? 0.80f : 0.18f; }
// 石层：往右一点点低下去，往里一点点抬
static inline float ply(v3 p) { return p.y + 0.022f * (p.x - 4.0f) + 0.040f * (p.z + 2.4f) + 0.014f * gn(p * 1.2f, 16021) + 0.005f * gn(p * 5.0f, 16022); }
struct shelf { float top, thick, front, x0, x1; int seed; };
static const shelf SHELF[] = {{0.066f, 0.075f, -2.235f, 2.55f, 5.78f, 1}, {0.128f, 0.066f, -2.500f, 2.30f, 5.02f, 2}, {0.188f, 0.064f, -2.800f, 2.78f, 4.36f, 3}};
static float face(float x, float y, const shelf& s) {                  // 这一层的前脸在哪儿：顺着竖节理一段一段错开
	const float w = 0.56f + 0.26f * rnd1(s.seed, 16031), q = x / w + s.seed * 0.43f + 0.10f * gn(V(x * 0.8f, y * 6.0f, s.seed * 1.7f), 16032); const int i = (int)std::floor(q); const float g = q - i;
	const float a = rnd1(i * 7 + s.seed * 31 + 400, 16033) - 0.5f, b = rnd1((i + 1) * 7 + s.seed * 31 + 400, 16033) - 0.5f;
	return s.front + 0.26f * mix(a, b, step01(0.860f, 0.985f, g)) + 0.08f * (g - 0.5f) * (rnd1(i + s.seed * 13 + 400, 16034) - 0.5f);
}
static float rock(v3 p) {
	if (p.x < 1.7f || p.x > 6.6f) return std::fmax(1.8f - p.x, p.x - 6.5f) + 0.05f;
	const float l = ply(p), x = p.x + 0.045f * gn(p * 2.3f, 16041), z = p.z + 0.040f * gn(p * 2.1f, 16042), chip = 0.034f * facets(p * V(1.0f, 1.6f, 1.0f), 0.22f, 16043) + 0.011f * facets(p, 0.075f, 16044);
	// 凿平的那一截：面平，路脚这边齐着石板
	const float bare = 0.7f * reach(p.x, p.z), wave = 0.011f * gn(V(p.x * 1.6f, 0.5f, p.z * 2.0f), 16045) + 0.004f * gn(V(p.x * 5.0f, 0.5f, p.z * 6.0f), 16046)
		+ 0.017f * (step01(-0.012f, 0.012f, p.x - 3.05f + 1.75f * (p.z + 1.2f) + 0.22f * gn(V(p.x * 1.1f, 0.5f, p.z * 1.7f), 16035) + 0.05f * gn(V(p.x * 5.0f, 0.5f, p.z * 5.0f), 16036)) - 0.5f);                 // 凿平的面上还斜着留了一道层与层的小台
	auto split_ = [&](float x0, float lean, float w, int s) { return 0.7f * std::fabs(p.x - x0 - lean * (p.z + 1.7f) + 0.07f * gn(V(p.z * 3.0f, 0.5f, s * 1.7f), 16047) + 0.018f * gn(V(p.z * 11.0f, 0.5f, s * 1.7f), 16047)) - w * step01(-0.5f, 0.2f, gn(V(p.z * 2.3f, 3.5f, s * 2.3f), 16048)); };
	const float crack_ = std::fmin(split_(4.42f, 0.95f, 0.011f, 1), split_(3.30f, -1.30f, 0.007f, 2));
	float d = smax(smax(std::fmax(bare, -p.z - 2.95f), p.z + 1.150f + 0.035f * gn(V(p.x * 1.7f, 0.5f, 0.5f), 16049) + 0.055f * std::fmax(chips(V(p.x, p.y, p.z), 0.16f, 16050), 0.0f), 0.03f), p.y - 0.003f - wave, 0.020f);
	d = smax(d, -std::fmax(crack_, -0.055f - p.y), 0.010f);
	for (const shelf& s : SHELF) {
		const float jw = 0.62f + 0.24f * rnd1(s.seed, 16051), jq = (x + 0.25f * z + 0.05f * gn(V(z * 2.2f, s.seed * 1.3f, 0.5f), 16052)) / jw + s.seed * 0.37f + 50.0f; const int ji = (int)std::floor(jq); const float jg = jq - ji, jd = std::fmin(jg, 1.0f - jg) * jw; const int jn = jg < 0.5f ? ji : ji + 1;
		const float lift = 0.028f * (rnd1(ji + s.seed * 57, 16053) - 0.5f) + 0.050f * (jg - 0.5f) * (rnd1(ji + s.seed * 57, 16054) - 0.45f), slit = rnd1(jn + s.seed * 57, 16055) < 0.72f ? 0.006f + 0.026f * sqr(rnd1(jn + s.seed * 57, 16056)) : -0.02f;
		const float gone = s.seed == 2 ? 0.30f * step01(3.36f, 3.44f, x) * step01(3.98f, 3.90f, x) : s.seed == 1 ? 0.22f * step01(4.92f, 5.00f, x) * step01(5.52f, 5.44f, x) : 0.0f;                                       // 掰掉了的那两块
		const float fr = z - face(x, p.y, s) + gone + chip, e = std::fmax(s.x0 - x + 0.20f * gn(V(z * 1.9f, 0.5f, s.seed * 1.1f), 16057), x - s.x1 + 0.20f * gn(V(z * 1.9f, 0.5f, s.seed * 3.1f), 16058)) + chip, bk = -p.z - 3.55f + 0.16f * gn(V(x * 1.3f, 0.5f, s.seed * 2.1f), 16059);
		const float y = std::fmax(l - s.top - lift + 0.009f * gn(p * V(4.0f, 0, 4.0f), 16060) + 0.25f * sqr(sat((-p.z - 2.95f) / 0.6f)), s.top - s.thick - 0.030f - l);
		d = std::fmin(d, smax(smax(smax(std::fmax(fr * 0.9f, bk), e, 0.03f), y, 0.012f + 0.014f * sat(gn(p * 3.0f, 16061))), (slit - jd) * 0.9f, 0.012f));
	}
	return d;
}
static float extra(v3 p, int* k) { *k = 4; return rock(p); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
static void STONES(std::vector<block>& q) {
	flag(q, 0.030f, 0.960f, -1.765f, -1.135f, 0.003f, 0.004f, 0.004f, 0.004f, 16070, 1, 1.00f);
	flag(q, 1.010f, 1.640f, -1.790f, -1.130f, -0.006f, -0.012f, 0.012f, -0.006f, 16071, 2, 0.94f);
	flag(q, 1.685f, 2.300f, -1.740f, -1.140f, 0.004f, 0.010f, 0.006f, 0.060f, 16072, 3, 1.02f);
	flag(q, 5.800f, 6.560f, -1.770f, -1.130f, 0.002f, -0.008f, 0.010f, -0.040f, 16073, 2, 0.98f, 0.0f, 0.24f);
	flag(q, 6.610f, 7.200f, -1.745f, -1.140f, -0.010f, 0.012f, 0.004f, 0.010f, 16074, 2, 0.92f);
	flag(q, 7.250f, 7.970f, -1.780f, -1.135f, 0.003f, 0.002f, 0.006f, 0.000f, 16075, 1, 1.00f);
	flag(q, 0.420f, 1.180f, -2.420f, -1.845f, -0.008f, -0.016f, 0.024f, 0.020f, 16076, 2, 0.94f);
	flag(q, 1.230f, 2.090f, -2.390f, -1.830f, 0.004f, 0.008f, 0.012f, -0.030f, 16077, 2, 0.98f);
	flag(q, 6.420f, 7.330f, -2.440f, -1.840f, -0.006f, 0.012f, 0.022f, 0.014f, 16078, 1, 0.95f);
	PAVED = (int)q.size();
	// 从台子上掰下来的
	drop_stone(q, 3.700f, -2.090f, V(0.215f, 0.034f, 0.105f), 0.18f, 0.05f, 0.07f, 16081, 0.10f, 0.92f, 0.6f, 3, 0.010f);
	drop_stone(q, 5.250f, -2.140f, V(0.150f, 0.036f, 0.095f), -0.30f, 0.10f, -0.14f, 16082, 0.12f, 0.88f, 0.7f, 3, 0.010f);
	drop_stone(q, 6.020f, -2.060f, V(0.095f, 0.045f, 0.070f), 0.90f, 0.10f, 0.10f, 16083, 0.30f, 0.80f, 0.9f, 2, 0.010f);
	drop_stone(q, 1.820f, -2.640f, V(0.120f, 0.075f, 0.095f), 1.70f, -0.08f, 0.12f, 16084, 0.34f, 0.78f, 1.0f, 3, 0.012f);
	for (int i = 0; i < 26; i++) { const float x = 0.35f + 7.3f * rnd1(i, 16091), z = -1.90f - 1.30f * rnd1(i, 16092), r = 0.012f + 0.028f * std::pow(rnd1(i, 16093), 2.0f); if (reach(x, z) < 0.02f) continue; drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 16094), 0.4f * (rnd1(i, 16095) - 0.5f), 0.4f * (rnd1(i, 16096) - 0.5f), 16100 + i, 0.34f, 0.62f + 0.3f * rnd1(i, 16097), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {
	static const float T[10][4] = {{2.200f, -2.480f, 0.034f, 0.120f}, {1.520f, -2.840f, 0.044f, 0.170f}, {0.880f, -3.060f, 0.040f, 0.150f}, {0.260f, -2.600f, 0.030f, 0.100f}, {5.980f, -2.420f, 0.034f, 0.120f}, {6.220f, -2.860f, 0.046f, 0.180f}, {6.980f, -3.000f, 0.042f, 0.165f}, {7.520f, -2.300f, 0.030f, 0.095f}, {5.480f, -2.980f, 0.036f, 0.140f}, {7.700f, -2.820f, 0.032f, 0.120f}};
	for (int i = 0; i < 10; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.25f + 0.55f * rnd1(i, 16121), 6.28f * rnd1(i, 16122), 16125 + i);
}
#define HUSH_ROCK 1
#define STONE_LEAN 0.16f
#define ROCK_BED(p) ply(p)
#define ROCK_LIP(p) (0.10f - ply(p))
#define ROUGH_PITS 0.25f
// 凿平的面上一道一道斜錾印，断断续续；人走得多的地方磨没了
#define ROCK_MARK(p, n) adze(p, n)
static float adze(v3 p, v3 n);
#include "inner_skin.hpp"
static float adze(v3 p, v3 n) {
	if (n.y < 0.80f || p.y > 0.030f) return 0.0f;
	const float a = 0.94f, s = p.x * std::cos(a) + p.z * std::sin(a), t = -p.x * std::sin(a) + p.z * std::cos(a) + 0.012f * gn(V(p.x * 3.0f, 0.5f, p.z * 3.0f), 16131), w = 0.042f, q = t / w; const int i = (int)std::floor(q); const float g = q - i;
	return 0.0040f * std::pow(std::fmax(std::sin(3.14159265f * g), 0.0f), 1.5f) * step01(-0.15f, 0.25f, gn(V(s * 6.0f + rnd1(i, 16132) * 40.0f, i * 0.7f, 2.5f), 16133)) * (0.6f + 0.8f * rnd1(i, 16134)) * step01(-1.35f, -1.75f, p.z);
}
