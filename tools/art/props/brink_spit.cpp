// 路沿底下水边上，叁：水退下去，路根底下淤出几片泥滩。头一片挨着路，还埋着一块旧石板；后头两片断开了，一片比一片远、一片比一片小；当中插着一根让水冲来的枯枝。
// 谁做的：水。路基里漏出来的细泥，让水推着一点一点往外铺。怎么坏的：涨一回水矮一截，退一回水长一截。
// 影子：几条长短不一的横道子，从路根一级一级退到水里去，一根细枝子歪着挑出来，跟另两件的石头堆正好相反。
// 头一版是一条弯弯的长泥滩，头上一块石头，看着像趴着一条鳄鱼。长条的一头粗一头细、头上再搁个疙瘩，都会看成活物，别再那么摆。
#define VERGE_TOP 0.06f
#define VERGE_LEN 4.0f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.80f}}
static const int VAR = 33;
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
// 一片滩：正中、半长半宽、往哪边斜、顶多高、边上那道小坎多高
struct shoal { float x, z, a, b, turn, top, lip; };
static const shoal BAR[] = {{0.98f, 1.28f, 0.98f, 0.46f, -0.16f, -0.200f, 0.036f}, {2.44f, 1.98f, 0.84f, 0.26f, 0.12f, -0.258f, 0.020f}, {3.28f, 2.72f, 0.42f, 0.16f, -0.10f, -0.286f, 0.0f}, {1.26f, 2.56f, 0.34f, 0.11f, 0.05f, -0.294f, 0.0f}};
static const int BARS = 4;
static inline float reach(const shoal& q, float u, float v) { const float dx = u - q.x, dz = v - q.z, c = std::cos(q.turn), s = std::sin(q.turn); return std::hypot((c * dx + s * dz) / q.a, (-s * dx + c * dz) / q.b); }
static float LAND(float x, float z, float y) {
	const float u = x + 0.10f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 3301) + 0.035f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 3302), v = z + 0.07f * gn(V(x * 2.0f, 4.5f, z * 2.0f), 3303) + 0.025f * gn(V(x * 7.0f, 4.5f, z * 7.0f), 3304);
	float h = std::fmax(y, apron(x, z, std::hypot((x - 2.10f) / 2.75f, (z - 0.92f) / 3.05f), 3350));
	for (int i = 0; i < BARS; i++) { const float r = reach(BAR[i], u, v); float t = BAR[i].top - 0.018f * r * r - BAR[i].lip * step01(0.78f, 0.90f, r) - 0.42f * sqr(sat((r - 0.94f) / 0.95f)); if (t < -0.325f) t = -0.325f + (i < 2 ? 0.34f : 0.15f) * (t + 0.325f) + (0.034f * gn(V(x * 3.1f, i * 2.7f, z * 3.1f), 3351) + 0.014f * gn(V(x * 8.0f, i * 2.7f, z * 8.0f), 3352) - 0.012f) * step01(0.0f, 0.10f, -0.325f - t); h = std::fmax(h, t); }          // 水线以下的坡放缓到三成：水低一拃的地方，露出来的是滩，不是乌龟背
	return h + 0.013f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 3306) * step01(-0.5f, -0.3f, h) + 0.005f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 3307);
}
static const float STONE_LIT = 0.72f;
static float BRIGHT(float x, float z) { return std::fmax(step01(1.0f, 0.6f, reach(BAR[1], x, z)), 0.40f); }
static float SPARED(float, float) { return 0.35f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.bar = 0.85f; m.sod = -0.5f; m.grit = -0.4f; m.litter = 0.75f * bell(y - 0.055f, 0.016f) - 0.10f; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(0.60f, -0.176f, 1.19f), V(0.330f, 0.060f, 0.220f), -0.30f, 0.16f, 0.20f, 3301, 0.45f, 2, 0, 0.92f, 0.012f, 0, 0.008f, 0.0f});               // 路上掉下来的一块旧石板，左头栽在泥里，右头翘着
	struct bit { float x, z, a, b, c, yaw, deep; }; static const bit B[] = {{1.60f, 1.32f, 0.100f, 0.062f, 0.080f, 1.1f, 0.42f}, {2.90f, 1.94f, 0.120f, 0.074f, 0.095f, -0.5f, 0.36f}, {3.06f, 2.04f, 0.070f, 0.046f, 0.060f, 0.8f, 0.34f}, {2.76f, 2.10f, 0.052f, 0.036f, 0.045f, 0.2f, 0.34f}, {1.36f, 1.62f, 0.056f, 0.040f, 0.048f, -0.9f, 0.40f}};
	for (int i = 0; i < 5; i++) drop_stone(q, B[i].x, B[i].z, V(B[i].a, B[i].b, B[i].c), B[i].yaw, 0.12f, -0.14f, 3310 + i, B[i].deep, 0.72f + 0.2f * rnd1(i, 3311), 1.0f, 2, 0.010f);
	for (int i = 0; i < 20; i++) { const shoal& s = BAR[i % 5 == 4 ? 2 : i % 2]; const float a = 6.28f * rnd1(i, 3314), l = 0.25f + 0.60f * std::sqrt(rnd1(i, 3315)), r = 0.010f + 0.018f * rnd1(i, 3313); drop_stone(q, s.x + l * s.a * std::cos(a), std::fmax(s.z + l * s.b * std::sin(a), 1.0f), V(r * 1.4f, r * 0.8f, r), a * 3.0f, 0.1f, 0.1f, 3330 + i, 0.35f, 0.65f + 0.3f * rnd1(i, 3316), 1.0f, 1, 0); }
}
// 水冲来的枯枝：粗的一头扎在第二片滩里，梢子朝右上挑着，两个岔
static const v3 STICK[] = {V(1.92f, -0.400f, 2.02f), V(2.04f, -0.235f, 1.98f), V(2.20f, -0.125f, 1.95f), V(2.44f, -0.060f, 1.92f), V(2.66f, -0.050f, 1.94f), V(2.86f, 0.012f, 1.97f)};
static const v3 TWIG1[] = {V(2.20f, -0.125f, 1.95f), V(2.19f, -0.050f, 1.99f), V(2.25f, 0.010f, 2.02f), V(2.24f, 0.040f, 2.03f)};
static const v3 TWIG2[] = {V(2.44f, -0.060f, 1.92f), V(2.56f, -0.120f, 1.99f), V(2.70f, -0.140f, 2.05f), V(2.80f, -0.190f, 2.08f)};
static const strand DRIFT[] = {{STICK, 6, 0.0230f, 0.0095f, 11, 1}, {TWIG1, 4, 0.0125f, 0.0085f, 11, 2}, {TWIG2, 4, 0.0125f, 0.0080f, 11, 3}};
static const bool STUCK = (string_up(DRIFT, 3, 0.30f), true);
static float extra(v3 p, int* k) { *k = 10; return cords(p).d; }
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.06f, 0.055f, 0.05f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#define STONE_WALK(id) ((id) < 1)
#include "verge_skin.hpp"
