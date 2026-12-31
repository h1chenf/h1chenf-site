// 路前头的地，第八件：抄近道踩出来的小路。贴着路沿的脚斜着下来，弯弯地往左下去，走到当中碰上一块大石头，分成两股绕过去，又并到一块。踩得实，雨渗不下去，一路都是湿的。
// 谁做的：没人修，走的人多了就有了。只在下坡那一截垫了三块石头，防滑。
// 怎么坏的：绕石头右边那股是后来才有的，因为左边那股踩成了烂泥；烂泥里扔着一块石头、半块旧石板，都陷下去了。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 102;
#define VERGE_TOP -0.10f
#include "verge.hpp"
static const trail PATH = {{6.85f, 0, 1.05f}, {6.25f, 0, 1.40f}, {5.62f, 0, 1.92f}, {4.95f, 0, 2.75f}, {4.62f, 0, 3.80f}, {3.70f, 0, 4.90f}, {2.72f, 0, 5.95f}, {2.62f, 0, 7.20f}, {2.02f, 0, 8.80f}, {1.72f, 0, 10.70f}};
static const trail FORK = {{4.66f, 0, 3.70f}, {4.42f, 0, 4.75f}, {4.06f, 0, 5.75f}, {3.42f, 0, 6.55f}, {2.66f, 0, 7.10f}};          // 后来绕出来的那一股
static inline float crest(float s, float under) {                          // 贴着路脚斜着下来的那一截
	static const float K[][2] = {{0.0f, -0.150f}, {0.50f, -0.225f}, {1.00f, -0.365f}, {1.50f, -0.500f}, {2.00f, -0.615f}, {2.60f, -0.690f}};
	int i = 0; while (i < 4 && s > K[i + 1][0]) i++;
	return mix(mix(K[i][1], K[i + 1][1], sat((s - K[i][0]) / (K[i + 1][0] - K[i][0]))), under, step01(1.9f, 2.7f, s));
}
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.35f, 3.5f, z * 1.35f), 10208), v = z + 0.24f * gn(V(x * 1.35f, 6.5f, z * 1.35f), 10208);
	const float n = gn(V(u * 1.20f, 0.5f, v * 0.95f), 10209) + 0.45f * gn(V(u * 3.0f, 0.5f, v * 2.5f), 10218) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 10219);
	return step01(0.00f, 0.20f, n) * (0.50f + 0.9f * sat(n));
}
// 离路心多远（两股里近的那股），顺着走了多远，这儿的路多宽
static inline float lane(float x, float z, float* s, float* w, int* k) {
	float a, b; const float t = PATH.at(x, z, &a), u = FORK.at(x, z, &b);
	const float wa = 0.200f + 0.045f * gn(V(a * 0.9f, 0.5f, t > 0 ? 3.5f : 8.5f), 10210) + 0.018f * gn(V(a * 3.4f, 0.5f, t > 0 ? 3.5f : 8.5f), 10211) + 0.10f * bell(a - 5.9f, 0.55f), wb = 0.155f + 0.035f * gn(V(b * 1.0f, 0.5f, u > 0 ? 13.5f : 18.5f), 10210) + 0.014f * gn(V(b * 3.6f, 0.5f, u > 0 ? 13.5f : 18.5f), 10211);
	if (std::fabs(u) - wb < std::fabs(t) - wa) { *s = b; *w = wb; *k = 1; return u; }
	*s = a; *w = wa; *k = 0; return t;
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 2.8f, z); float s, w; int k; const float t = lane(x, z, &s, &w, &k), e = std::fabs(t) - w;
	y += far * (0.055f * gn(V(x * 0.55f, 0.5f, z * 0.42f), 10203) + 0.030f * gn(V(x * 1.5f, 0.5f, z * 1.15f), 10204) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 10205));
	const float flat = y - 0.050f;
	y += far * (0.050f + 0.150f * tufts(x, z)) * step01(0.02f, 0.30f, e);                                    // 两边的草皮高出来，墩子一片一片的
	y += far * (0.200f * bell(std::hypot((x - 6.55f) / 1.05f, (z - 7.35f) / 1.10f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 10206), 0.80f) + 0.240f * bell(std::hypot((x - 5.10f) / 1.60f, (z - 9.70f) / 0.75f) + 0.22f * gn(V(x * 1.2f, 4.5f, z * 1.2f), 10206), 0.80f));
	// 踩下去的：底是平的，两边是陡的；左边那股中间踩成了一摊烂泥
	const float bog = k ? 0.0f : bell(s - 5.9f, 0.60f), deep = 0.048f + 0.022f * gn(V(s * 0.8f, k * 7.7f, 0.5f), 10212) + 0.050f * bog, soft = 0.018f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 10213) + 0.034f * bog * gn(V(x * 6.0f, 0.5f, z * 6.0f), 10214);
	y = mix(y, std::fmin(y, flat - deep + soft + 0.020f * sqr(t / w)), step01(0.045f, -0.035f, e));
	y += far * 0.026f * bell(e - 0.075f, 0.060f) * (0.5f + gn(V(s * 2.2f, t > 0 ? 2.5f : 6.5f, k * 3.0f), 10215));                  // 沿上挤出来的泥
	// 鞋印：前掌一个、后跟一个，一左一右；烂泥那一段又深又乱
	if (k == 0) for (int i = 0; i < 22; i++) {
		const float a = 1.9f + 0.40f * i + 0.12f * (rnd1(i, 10216) - 0.5f), o = 0.075f * (i & 1 ? 1.0f : -1.0f) + 0.05f * (rnd1(i, 10217) - 0.5f), ds = s - a, dt = t - o; if (std::fabs(ds) > 0.20f || std::fabs(dt) > 0.09f) continue;
		const float toe = std::sqrt(sqr((ds - 0.055f) / 0.070f) + sqr(dt / 0.042f)), heel = std::sqrt(sqr((ds + 0.070f) / 0.042f) + sqr(dt / 0.034f)), q = std::fmin(toe, heel * 1.05f), d = 0.012f + 0.014f * rnd1(i, 10220) + 0.026f * bell(a - 5.9f, 0.6f);
		y -= d * step01(1.12f, 0.80f, q); y += 0.35f * d * bell(q - 1.42f, 0.26f);
	}
	// 下坡那一截：贴着路脚堆出来的一道斜坡，右头高、左头低，靠镜头这边陡一点
	const float r = PATH.at(x, z, &s), top = crest(s, y - 0.0f), wide = 0.20f + 0.10f * gn(V(s * 1.6f, r > 0 ? 3.5f : 7.5f, 0.5f), 10221), slump = std::pow(std::fmax(std::fabs(r) - wide, 0.0f), 1.15f) * (0.78f + 0.34f * gn(V(x * 2.2f, 0.5f, z * 2.2f), 10222)) - 0.026f * step01(0.10f, 0.26f, std::fabs(r));
	return mix(smax(y, top - slump + 0.022f * gn(V(x * 3.4f, 0.5f, z * 3.4f), 10223) + 0.012f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 10224), 0.10f), y, step01(2.0f, 2.8f, s));
}
static float WATER(float, float) { return -9.0f; }
static const float STONE_LIT = 0.72f;
static float BRIGHT(float x, float z) { float s, w; int k; const float t = std::fabs(lane(x, z, &s, &w, &k)); return step01(w + 0.10f, w - 0.02f, t + 0.05f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 10230) + 0.03f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 10231)) * (k ? 0.72f : 1.0f); }
static float SPARED(float x, float z) { float s, w; int k; const float t = std::fabs(lane(x, z, &s, &w, &k)); return (t < w + 0.05f ? 0.25f : 1.0f) * mix(1.0f, 0.3f, tufts(x, z)); }
static mixes TILT(float x, float z) {
	float s, w; int k; const float e = std::fabs(lane(x, z, &s, &w, &k)) - w; mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.34f * step01(0.0f, 0.16f, e) - 0.95f * step01(0.05f, -0.03f, e) - 0.12f * step01(2.0f, 1.5f, z);
	m.grit = 0.16f * step01(0.0f, -0.06f, e) * step01(0.05f, 0.30f, gn(V(x * 1.7f, 0.5f, z * 1.7f), 10232)) - 0.18f;
	m.litter = 0.14f * bell(e - 0.10f, 0.10f) - 0.05f;
	return m;
}
#define STONE_LEAN 0.10f
static void STONES(std::vector<block>& q) {
	// 下坡垫的三块：大小、斜法各是各的，当中那块踩翻了一头
	static const struct { float s, o, along, across, thick, turn, pitch, roll; } STEP[] = {{0.36f, -0.02f, 0.135f, 0.225f, 0.050f, 0.14f, 0.04f, 0.05f}, {0.98f, 0.05f, 0.165f, 0.190f, 0.060f, -0.24f, 0.06f, 0.20f}, {1.62f, -0.04f, 0.125f, 0.245f, 0.046f, 0.30f, 0.03f, -0.04f}};
	for (int i = 0; i < 3; i++) { const auto& k = STEP[i]; const float w = PATH.yaw(k.s); const v3 c = PATH.pos(k.s); q.push_back({V(c.x - k.o * std::sin(w), crest(k.s, -0.66f) - 0.012f, c.z + k.o * std::cos(w)), V(k.along, k.thick, k.across), w + k.turn, k.pitch, k.roll, 10238 + i, 0.64f, 1 + i % 3, 0, 0.72f + 0.05f * i, 0, 0, i == 1 ? 0.0f : 0.012f, 0.0f}); }
	drop_stone(q, 3.92f, 5.05f, V(0.300f, 0.215f, 0.250f), 0.5f, 0.10f, 0.16f, 10241, 0.30f, 0.80f, 1.0f, 3, 0.016f, 0.30f);          // 绕的就是它
	drop_stone(q, 3.52f, 5.36f, V(0.120f, 0.080f, 0.095f), -0.6f, 0.12f, -0.20f, 10242, 0.30f, 0.84f, 1.0f, 2, 0.012f);
	drop_stone(q, 2.78f, 5.72f, V(0.200f, 0.045f, 0.150f), 0.9f, 0.14f, 0.10f, 10243, 0.42f, 0.80f, 0.9f, 2, 0.008f, 0.0f, 0.02f);          // 陷在烂泥里的半块旧石板
	drop_stone(q, 2.66f, 6.28f, V(0.105f, 0.060f, 0.085f), -0.3f, -0.10f, 0.14f, 10244, 0.40f, 0.86f, 1.0f, 2, 0.0f);
	for (int i = 0; i < 26; i++) {                                                                       // 小路两边踢出去的
		const float s = 1.6f + (PATH.end() - 2.6f) * rnd1(i, 10250), o = (rnd1(i, 10251) < 0.5f ? -1.0f : 1.0f) * (0.27f + 0.30f * std::pow(rnd1(i, 10252), 1.5f)), w = PATH.yaw(s), r = 0.028f + 0.050f * std::pow(rnd1(i, 10253), 1.8f); const v3 c = PATH.pos(s); const float x = c.x - o * std::sin(w), z = c.z + o * std::cos(w); if (x < 0.5f || x > 7.5f || z < 1.7f || z > 10.0f) continue;
		drop_stone(q, x, z, V(r * (1.1f + 0.5f * rnd1(i, 10254)), r * (0.55f + 0.3f * rnd1(i, 10255)), r), 6.28f * rnd1(i, 10256), 0.4f * (rnd1(i, 10257) - 0.5f), 0.4f * (rnd1(i, 10258) - 0.5f), 10260 + i, 0.30f, 0.74f + 0.2f * rnd1(i, 10259), 1.0f, 2, 0.0f);
	}
	for (int i = 0; i < 26; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 10290), z = 1.75f + 8.1f * rnd1(i, 10291); float s, w; int k; if (std::fabs(lane(x, z, &s, &w, &k)) < w + 0.3f) continue;
		const float r = 0.030f + 0.095f * std::pow(rnd1(i, 10292), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 10293)), r * (0.55f + 0.3f * rnd1(i, 10294)), r), 6.28f * rnd1(i, 10295), 0.4f * (rnd1(i, 10296) - 0.5f), 0.4f * (rnd1(i, 10297) - 0.5f), 10300 + i, 0.25f + 0.25f * rnd1(i, 10298), 0.65f + 0.3f * rnd1(i, 10299), 1.0f, 1, 0.0f);
	}
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"
