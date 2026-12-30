// 洞顶一块·钟乳石沿着一道斜缝长：水只从那道缝里渗，所以石头也只沿着它长。一根特别长的，两根中的，断了两根，剩下一堆细的，疏密不匀。
// 石头不是蜡：身上是往里凹的竖沟，沟和沟之间是利脊；一节一节，节口往外翻一道棱；头是尖的；断口平，看得见一圈一圈的纹。
// 四米宽，原点在最长那根的尖底下，洞顶的底面大约在 1.70。两头往上折。
#include "core.hpp"
static const box BOX = {{-2.24f, -0.06f, -1.00f}, {2.24f, 2.62f, 1.02f}};
#include "erode.hpp"
#include "cave.hpp"

static float bed(v3 p) { return p.y + 0.09f * p.x + 0.05f * gn(p * 0.6f, 71) + 0.015f * gn(p * 2.1f, 72); }
static const float ROOF = 1.72f;
// 那道缝：从左后头斜到右前头
static inline float seam_z(float x) { return -0.02f + 0.20f * x + 0.10f * gn(V(x * 0.9f, 0.3f, 0.7f), 21) + 0.03f * gn(V(x * 3.0f, 0.3f, 0.7f), 22); }

// 一根：在哪儿（顺着缝的 x，离缝多远）、多长、根有多粗、尖往哪边歪多少、几道沟、断没断（断了就是断在那儿的一截桩子）
struct drip { float x, off, len, r, bx, bz; int flutes; float cut; int seed; };
static const drip D[] = {
	{-1.66f,  0.02f, 0.34f, 0.050f,  0.02f, 0.00f, 5, 0.0f,  1},
	{-1.38f, -0.02f, 0.74f, 0.140f, -0.03f, 0.01f, 7, 0.40f, 2},      // 断了的
	{-1.21f,  0.06f, 0.17f, 0.036f,  0.01f, 0.00f, 5, 0.0f,  3},
	{-0.97f, -0.04f, 0.50f, 0.060f,  0.03f, 0.00f, 6, 0.0f,  4},
	{-0.86f,  0.05f, 0.21f, 0.038f,  0.00f, 0.00f, 5, 0.0f,  5},
	{-0.40f,  0.00f, 1.70f, 0.215f,  0.13f, 0.04f, 9, 0.0f,  6},      // 最长的一根
	{-0.60f,  0.05f, 0.66f, 0.095f,  0.05f, 0.01f, 6, 0.0f, 16},      // 并在它左边长的，尖贴着它
	{-0.13f,  0.06f, 0.96f, 0.100f,  0.03f, 0.02f, 7, 0.0f,  7},      // 右边一根中的
	{ 0.05f, -0.05f, 0.28f, 0.044f,  0.01f, 0.00f, 5, 0.0f,  8},
	{ 0.19f,  0.03f, 0.13f, 0.034f,  0.00f, 0.00f, 5, 0.0f,  9},
	{ 0.46f, -0.02f, 0.22f, 0.044f,  0.02f, 0.00f, 6, 0.0f, 10},
	{ 1.02f,  0.00f, 0.95f, 0.165f,  0.05f, 0.00f, 8, 0.23f, 12},     // 断得只剩个根
	{ 1.27f,  0.04f, 0.15f, 0.036f,  0.00f, 0.00f, 5, 0.0f, 11},
	{ 1.45f,  0.03f, 0.52f, 0.066f, -0.02f, 0.00f, 6, 0.0f, 13},
	{ 1.58f, -0.03f, 0.19f, 0.036f,  0.00f, 0.00f, 5, 0.0f, 14},
	{ 1.74f,  0.02f, 0.10f, 0.034f,  0.01f, 0.00f, 5, 0.0f, 15},
};
struct on_drip { int i; float t, r, R, ang; bool face; };                          // 在哪一根上、走到几成、离轴心多远、那儿有多粗、朝哪边、是不是断口
static float drip_d(v3 p, const drip& k, on_drip* at = nullptr) {
	const float y0 = ROOF + 0.06f, t = (y0 - p.y) / k.len;                              // 0 在根上，1 在尖上
	v3 c = V(k.x + k.bx * t * t, 0, seam_z(k.x) + k.off + k.bz * t * t);
	float wob = 0.10f * k.r / 0.1f;
	float ex = p.x - c.x - wob * 0.12f * gn(V(p.y * 5.0f, 0.2f, k.seed * 1.7f), 31), ez = p.z - c.z - wob * 0.12f * gn(V(p.y * 5.0f, 5.2f, k.seed * 1.7f), 32);
	float r = std::sqrt(ex * ex + ez * ez), a = std::atan2(ez, ex);
	if (r > k.r * 2.4f + 0.10f || t > 1.25f) return std::fmax(r - k.r * 2.0f, p.y - y0 - 0.3f) > 0.02f ? std::sqrt(sqr(std::fmax(r - k.r * 1.6f, 0.0f)) + sqr(std::fmax(y0 - k.len - p.y, 0.0f))) * 0.9f + 0.01f : 0.02f;
	// 一节一节：每节上细下粗，到节口翻出一道棱再收回去
	float q = std::pow(sat(t), 0.86f) * k.len / (0.075f + 0.75f * k.r) + 0.30f * gn(V(a * 0.8f, k.seed * 2.3f, 0), 33);
	int n = (int)std::floor(q); float f = q - n, strong = 0.4f + 0.9f * rnd1(n, k.seed + 40);
	float node = 0.13f * strong * (f * f - 0.35f);
	float lump = 1.0f + 0.13f * gn(V(p.y * 2.6f / (0.4f + k.len), 0.7f, k.seed * 1.1f), 36) + 0.10f * bell(t - 0.16f, 0.10f) - 0.10f * bell(t - 0.34f, 0.09f);
	float R = k.r * lump * (0.10f + 0.90f * std::pow(sat(1.0f - t), 0.80f)) * (1.0f + node) + 0.75f * k.r * sqr(sqr(sat(1.0f - t * k.len / (0.10f + 0.9f * k.r))));      // 根上往外摊开
	R *= sat((1.04f - t) * 9.0f);
	// 竖沟：往里凹，沟和沟之间是利脊；顺着往下慢慢转
	float w = a * k.flutes / 6.2831853f + 0.35f * t + 0.22f * gn(V(a * 1.3f, t * 2.0f, k.seed * 0.9f), 34), g = std::fabs(w - std::floor(w) - 0.5f) * 2;       // 1 在脊上
	R *= 1.0f - (0.20f * step01(0.0f, 0.25f, t) + 0.06f) * (1.0f - sqr(g)) * (0.5f + rnd1((int)std::floor(w + 64), k.seed + 60));
	float d = (r - R) * 0.72f;
	bool face_ = false;
	if (k.cut > 0) {                                                                // 断口：斜着断的，不平
		float lie = (p.y - (y0 - k.cut * k.len)) + 0.35f * ex * (k.seed % 2 ? 1 : -1) - 0.20f * ez + 0.012f * facets(p, 0.06f, 35);
		face_ = -lie > d; d = smax(d, -lie, 0.006f);
	}
	if (at) *at = {k.seed, t, r, R, a, face_};
	return d;
}
static float roof(v3 p) {
	v3 w = p + V(gn(p * 1.2f, 1), 0.4f * gn(p * 1.2f + V(31, 0, 0), 2), gn(p * 1.2f + V(0, 47, 0), 3)) * 0.06f;
	float b = bed(w);
	// 底面：一层一层掉下来过，几块平的，高低错开；缝那儿往下鼓出一道石脊
	shard s = shards(w.x, w.z, -2.6f, -1.4f, 2.6f, 1.4f, 6, 61, 0.25f, 0.1f, [](float, float, float a, float c) { return step01(1.0f, 0.4f, std::fmin(a, c)); });
	float under = ROOF + 0.05f + shard_out(s, w.x, w.z, 0.16f, 0.25f, -0.14f, -0.03f) - 0.10f * sqr(w.x * 0.5f);
	float sz = seam_z(w.x), keel = std::fabs(w.z - sz);
	under -= (0.085f + 0.05f * gn(V(w.x * 1.7f, 0.2f, 0.2f), 41)) * sqr(sat(1.0f - keel / 0.13f)) + 0.03f * sat(1.0f - keel / 0.35f);
	under += 0.05f * bell(keel, 0.010f) * step01(-0.1f, 0.3f, gn(V(w.x * 2.2f, 3.2f, 0.2f), 42));
	under += 0.75f * sqr(step01(1.62f, 2.14f, std::fabs(p.x) + 0.08f * gn(V(p.x, p.z * 1.4f, 0.4f), 43)));
	float d = (under - w.y) * 0.8f;
	// 前头的断面：三层厚石头，一层比一层伸得短，每层自己断几截；中间夹一条薄的，掏进去
	const float cutb[4] = {1.0f, 2.02f, 2.13f, 2.34f};
	int lay = b < cutb[1] ? 0 : b < cutb[2] ? 1 : b < cutb[3] ? 2 : 3;
	static const float OUT[4] = {0.74f, 0.44f, 0.62f, 0.50f}, WIDE[4] = {1.05f, 0.33f, 0.72f, 0.9f};
	float q = w.x / WIDE[lay] + 3.7f * lay + 0.10f * gn(V(w.x * 2.0f, b * 3.0f, 0.3f), 46);
	auto edge = [&](int i) { return i + 0.70f * (rnd1(i, 80 + lay) - 0.5f) + 0.22f * (b - 2.0f) * (rnd1(i, 90 + lay) - 0.5f) * 4.0f; };
	int i = (int)std::floor(q); if (q < edge(i)) i--; else if (q >= edge(i + 1)) i++;
	float e0 = q - edge(i), e1 = edge(i + 1) - q, mid = (e0 - e1) * 0.5f * WIDE[lay];
	float front = OUT[lay] + 0.09f * gn(V(w.x * 0.8f, lay * 3.0f, 0.4f), 44) + 0.20f * (rnd1(i, 100 + lay) - 0.55f) + 0.30f * (rnd1(i, 110 + lay) - 0.5f) * mid;
	front -= 0.05f * bell(std::fmin(e0, e1) * WIDE[lay], 0.022f) + 0.03f * bell(b - cutb[1], 0.02f) + 0.03f * bell(b - cutb[3], 0.018f);
	front += 0.020f * facets(w * V(1, 1.4f, 0.5f), 0.24f, 47);
	d = smax(d, (w.z - front) * 0.8f, 0.022f);
	d = smax(d, -0.86f - p.z, 0.03f);
	d = smax(d, p.y - 2.44f, 0.03f);
	d = std::fmax(d, std::fabs(p.x) - 2.15f);
	return d + 0.010f * facets(p, 0.20f, 73);
}
static float shape(v3 p) {
	float d = roof(p), e = 9.0f;
	if (p.y < ROOF + 0.25f) for (const drip& k : D) e = smin(e, drip_d(p, k), 0.020f);
	return smin(d, e, 0.055f);
}
extern "C" void prepare() {
	const float c = QUICK ? 0.014f : 0.009f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.0f);
	redistance(G, 4);
	keep_big(G);
	redistance(G, 2);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const float FLOOD = 1.12f;                                                 // 地底涨过一回水，淹到这儿：底下半截发暗
static on_drip which(v3 p, float* far = nullptr) {
	on_drip best{0, 0, 9, 1, 0, false}; float d = 9;
	for (const drip& k : D) { on_drip a{0, 0, 9, 1, 0, false}; float e = drip_d(p, k, &a); if (e < d && a.i) { d = e; best = a; } }
	if (far) *far = d;
	return best;
}
static float stemmed(v3 p) { float d; which(p, &d); return step01(0.030f, 0.008f, d) * step01(ROOF + 0.10f, ROOF - 0.06f, p.y); }      // 是不是钟乳石（不是洞顶的岩石）
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), 0.70f, 0.05f, 0.8f, 141}};
static const seam SEAM[] = {{2.22f, 0.018f, 0.018f, 171}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float dry(v3 p, float flow) { return 0.5f; }
static float polish(v3 p) { return 0.55f * stemmed(p); }
static float flood(v3 p) { return step01(FLOOD + 0.012f, FLOOD - 0.004f, p.y + 0.012f * gn(V(p.x * 3.0f, 0.2f, p.z * 3.0f), 93)); }
static float gloom(v3 p) { return 0.0f; }
#define FLOOD_Y FLOOD
static const float FILM = 1.0f;
static const float PITS = 0.2f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
