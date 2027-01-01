// 路脚坡，壹：淤泥。大水从左头漫过来，把泥推到路根底下堆着，像雪让风推到墙根：左边拖得老长，右边陡，顶上正好跟路沿一般高。
// 谁做的：那场大水。怎么坏的：路面上的雨水从这个低处淌下来，把坡上的细泥带走了一层，冲下来的几块石头陷在泥里，出不来了；坡脚左边又塌了一口。
// 影子：路沿底下那条黑到这儿让一坡泥盖住了，长长地往左下斜下去，坡上星星点点陷着五块石头，一块大的。坡上横着一溜水退下去时候留的枯枝。
// 坡上别开黑沟：光坡上只要有一道黑的，人就要去认它是什么（弯的像蛇，劈叉的像角）。水走过的地方只比旁边低两厘米，不黑。
#define VERGE_TOP 0.03f
#define VERGE_LEN 4.8f
#define VERGE_BOX {{-0.05f, -1.04f, 0.86f}, {VERGE_LEN + 0.05f, VERGE_TOP, 4.05f}}
static const int VAR = 189;
#include "core.hpp"
#include "block.hpp"
#include "foot.hpp"
// 水走过的那一道：从路沿上下来，绕过大石头往下散开；y 里带的是低下去多少
static const trail RILL = {{2.90f, 0.006f, 0.86f}, {2.86f, 0.016f, 1.30f}, {2.72f, 0.022f, 1.78f}, {2.62f, 0.024f, 2.26f}, {2.56f, 0.020f, 2.80f}, {2.36f, 0.012f, 3.40f}, {2.24f, 0.004f, 4.00f}};
// 陷在泥里的五块石头：左右、里外、半长、半高、半厚、转多少、往前倒、往右歪。一大四小，不排队：大的一块边上靠着一块最小的
struct sunk { float x, z; v3 half; float yaw, pitch, roll, deep; };
static const sunk CAUGHT[] = {{3.14f, 2.38f, {0.215f, 0.135f, 0.165f}, 0.62f, 0.34f, 0.06f, 0.66f}, {2.44f, 1.44f, {0.082f, 0.055f, 0.066f}, -0.50f, 0.30f, -0.10f, 0.60f}, {2.70f, 2.06f, {0.125f, 0.080f, 0.098f}, 1.10f, 0.32f, 0.10f, 0.66f}, {3.80f, 1.92f, {0.145f, 0.092f, 0.112f}, -0.30f, 0.30f, -0.14f, 0.66f}, {2.86f, 2.64f, {0.070f, 0.046f, 0.058f}, 0.20f, 0.30f, 0.10f, 0.50f}};
// 坡脚塌的那一口
static const trail BITE = {{0.30f, 0, 2.62f}, {0.72f, 0, 2.34f}, {1.22f, 0, 2.28f}, {1.66f, 0, 2.52f}, {1.92f, 0, 2.96f}};
static inline float drift(float x, float z) {                             // 泥坡：顶上那一截在 2.15 到 3.55，左边缓右边陡；越往外越往左边歪
	const float v = z - 1.0f, u = x + 0.28f * std::fmax(v, 0.0f) + 0.15f * gn(V(x * 0.9f, 0.5f, z * 0.8f), 18901) + 0.05f * gn(V(x * 2.6f, 0.5f, z * 2.2f), 18902);
	return ramp(z + 0.10f * gn(V(x * 1.1f, 0.5f, 0.5f), 18903)) + flanks(u, 2.15f, 3.62f, 0.235f, 0.52f) + 0.045f * gn(V(x * 0.95f, 0.5f, z * 1.1f), 18904) + 0.020f * gn(V(x * 2.5f, 0.5f, z * 2.9f), 18905);
}
static float LAND(float x, float z, float y) {
	float h = drift(x, z), s, deep; const float t = RILL.at(x, z, &s, &deep), w = 0.150f + 0.050f * gn(V(s * 1.9f, 0.5f, 0.5f), 18906) + 0.060f * step01(0.8f, 2.4f, s), e = std::fabs(t) + 0.030f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 18907);
	h -= deep * step01(w + 0.14f, w - 0.10f, e);                                                                          // 边上缓缓地下去，没有沟沿
	for (const sunk& q : CAUGHT) { const float r = q.half.x, u = (z - q.z) / r, v = (x - q.x) / r, c = std::hypot(u, v); if (c > 3.5f) continue; h += r * (0.16f * bell(std::hypot(v * 0.8f, u + 1.05f), 0.75f) - 0.05f * bell(c - 1.15f, 0.40f) * step01(-0.6f, 0.5f, u)); }          // 上坡那头让泥拥着，下坡那头让水掏了一圈
	float b; const float g = BITE.at(x, z, &b) * -1.0f + 0.05f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 18908) + 0.018f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 18909), on = step01(0.05f, 0.45f, b) * step01(BITE.end() - 0.05f, BITE.end() - 0.45f, b);            // 塌下去的那一口：往外的那边低下去一拃
	h -= on * (0.080f * step01(-0.02f, 0.060f, g + 0.10f * gn(V(x * 1.9f, 4.5f, z * 1.9f), 18919)) * step01(1.05f, 0.30f, g) - 0.050f * bell(g - 0.42f, 0.20f) * (0.7f + 0.6f * gn(V(x * 4.0f, 0.5f, z * 4.0f), 18910)));
	const float l = h / 0.041f + 0.55f * gn(V(x * 0.8f, 0.5f, z * 0.8f), 18911), f = l - std::floor(l); h += 0.0075f * (step01(0.60f, 0.98f, f) - f) * step01(-0.05f, 0.25f, gn(V(x * 0.9f, 3.5f, z * 0.9f), 18912));          // 水退一回留一道印，断断续续
	return std::fmax(y, h) + 0.006f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 18913);
}
static const float STONE_LIT = 0.66f;
#define STONE_DIM 0.46f
#define STONE_LEAN 0.10f
static inline float streak(float x, float z) { return step01(0.52f, 0.20f, std::fabs((z - 1.72f) + 0.42f * (x - 2.5f) + 0.12f * gn(V(x * 1.3f, 0.5f, z * 1.3f), 18914))); }          // 一条斜着穿过去的亮：从右上头到左下头
static float BRIGHT(float x, float z) { return std::fmax(mix(0.74f, 1.0f, streak(x, z)) * mix(1.0f, 0.36f, step01(2.1f, 3.4f, x + 0.2f * (z - 1.0f))), 0.90f * step01(0.23f, 0.15f, std::hypot(x - CAUGHT[0].x, z - CAUGHT[0].z))); }          // 右半边的坡朝着太阳，不压就比左半边亮一格，跟人抢
static float SPARED(float x, float z) { const float t = std::fabs(RILL.at(x, z)); return 0.16f * step01(0.0f, 0.35f, gn(V(x * 0.9f, 7.5f, z * 0.9f), 18917) + 0.10f) * step01(0.10f, 0.45f, t) * step01(3.55f, 3.10f, x); }          // 坡上到处冲沟就成了一把梳子
// 水退下去留的那一溜枯枝烂叶：斜着压在坡上
static const trail WRACK = {{0.35f, 0, 1.58f}, {1.10f, 0, 1.66f}, {1.90f, 0, 1.55f}, {2.60f, 0, 1.68f}};
static mixes TILT(float x, float z) {
	mixes m{0, 0, 0}; float s; const float t = std::fabs(RILL.at(x, z)), k = std::fabs(WRACK.at(x, z, &s));
	m.sod = -0.55f + 0.50f * step01(0.9f, 0.2f, x) * step01(1.3f, 1.8f, z); m.grit = -0.16f + 0.20f * step01(0.30f, 0.08f, t + 0.06f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 18918)); m.litter = -0.16f + 0.75f * bell(k + 0.03f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 18915), 0.085f) * step01(0.0f, 0.3f, s) * step01(WRACK.end(), WRACK.end() - 0.4f, s); m.bar = 0.34f * step01(0.0f, 0.3f, gn(V(x * 0.7f, 5.5f, z * 0.9f), 18916) + 0.15f) * step01(0.10f, 0.25f, t); return m;
}
static void STONES(std::vector<block>& q) {
	for (int i = 0; i < 5; i++) { const sunk& c = CAUGHT[i]; drop_stone(q, c.x, c.z, c.half, c.yaw, c.pitch, c.roll, 18923 + i * 3, c.deep, 0.80f + 0.05f * (i % 3), 1.0f, i == 4 ? 2 : 3, i == 4 ? 0.0f : 0.012f); }
	drop_stone(q, 1.38f, 2.86f, V(0.150f, 0.085f, 0.105f), -0.5f, 0.12f, 0.16f, 18921, 0.40f, 0.80f, 1.0f, 3, 0.012f);         // 塌下去的时候带下来的
	drop_stone(q, 0.92f, 3.06f, V(0.085f, 0.055f, 0.070f), 0.9f, 0.10f, 0.20f, 18922, 0.42f, 0.76f, 1.0f, 2, 0.0f);
	for (int i = 0; i < 40; i++) {                                        // 水走过的地方露出来的石子，越往下散得越开
		const float s = 0.30f + (RILL.end() - 0.7f) * rnd1(i, 18930), o = (0.22f + 0.26f * s / RILL.end()) * (rnd1(i, 18931) + rnd1(i, 18937) - 1.0f); const v3 c = RILL.pos(s); const float a = RILL.yaw(s), r = 0.009f + 0.017f * std::pow(rnd1(i, 18932), 2.0f);
		drop_stone(q, c.x - o * std::sin(a), c.z + o * std::cos(a), V(r * 1.3f, r * 0.7f, r), 6.28f * rnd1(i, 18933), 0.4f * (rnd1(i, 18934) - 0.5f), 0.4f * (rnd1(i, 18935) - 0.5f), 18940 + i, 0.30f, 0.64f + 0.3f * rnd1(i, 18936), 1.0f, 1, 0);
	}
}
static std::vector<tuft> plant() {
	static const float T[9][4] = {{0.34f, 1.96f, 0.045f, 0.20f}, {0.62f, 1.52f, 0.040f, 0.16f}, {0.20f, 1.42f, 0.040f, 0.18f}, {0.98f, 1.22f, 0.034f, 0.13f}, {0.50f, 2.44f, 0.042f, 0.19f}, {4.30f, 1.36f, 0.040f, 0.17f}, {4.10f, 2.16f, 0.036f, 0.14f}, {1.42f, 1.98f, 0.026f, 0.09f}, {3.72f, 2.62f, 0.032f, 0.12f}}; std::vector<tuft> q;
	for (int i = 0; i < 9; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.25f + 0.5f * rnd1(i, 18991), 6.28f * rnd1(i, 18992), 18995 + i);
	return q;
}
extern "C" int stubs(float* out, int cap) { static const std::vector<tuft> T = plant(); return hand_over(T, out, cap); }
// 搭在枯枝堆上的两根长树枝
#include "strand.hpp"
static v3 TWIG_A[] = {{0.52f, 0.004f, 1.52f}, {1.00f, 0.030f, 1.66f}, {1.52f, 0.012f, 1.60f}, {2.04f, 0.050f, 1.66f}}, TWIG_B[] = {{1.22f, 0.002f, 1.84f}, {1.52f, 0.022f, 1.64f}, {1.74f, 0.075f, 1.42f}};          // y 先写离地多高，摆的时候加上地面
static const strand TWIG[] = {{TWIG_A, 4, 0.017f, 0.009f, 10, 1}, {TWIG_B, 3, 0.012f, 0.007f, 10, 2}};
static bool hang() { for (v3& q : TWIG_A) q.y += set_on(q.x, q.z); for (v3& q : TWIG_B) q.y += set_on(q.x, q.z); string_up(TWIG, 2, 0.45f); return true; }
static const bool HUNG = hang();
static float extra(v3 p, int* k) { *k = 10; return cords(p).d; }
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.06f, 0.055f, 0.05f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "verge_skin.hpp"
