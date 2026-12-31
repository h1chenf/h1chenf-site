// 路沿底下水边上，拾壹：路脚的一溜碎石，八米长。路沿年年往下掉渣，大的掉得远，小的堆在根上；堆得有高有低，两处低到水底下去了。
// 谁做的：铺路的石头自己碎下来的。怎么坏的：冬天缝里的水一冻，边上就崩一片。
// 影子：贴着路脚一条毛毛糙糙的低边，一粒一粒的棱角，跟泥的那件一硬一软；同样不抢眼，专门化开那条直黑线。
#define NO_EXTRA
#define VERGE_TOP 0.02f
#define VERGE_LEN 8.0f
#define VERGE_BOX {{-0.05f, -0.72f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 2.55f}}
#define KNOCKS 420
static const int VAR = 135;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
static inline float out_(float x) { return 0.50f + 0.34f * gn(V(x * 0.62f, 0.5f, 0.5f), 13501) + 0.20f * gn(V(x * 1.7f, 3.5f, 0.5f), 13502) - 0.55f * bell(x - 2.55f, 0.36f) - 0.50f * bell(x - 5.75f, 0.30f) + 0.30f * bell(x - 4.10f, 0.60f); }
static inline float high_(float x) { return -0.205f + 0.055f * gn(V(x * 0.8f, 6.5f, 0.5f), 13503); }
static float LAND(float x, float z, float y) {
	const float w = std::fmax(out_(x), 0.05f), v = std::fmax(z - 0.98f + 0.07f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 13504), 0.0f), h = high_(x) - 0.17f * std::pow(v / w, 0.85f) - 0.28f * step01(0.95f, 1.7f, v / w);
	return std::fmax(y, h) + 0.020f * gn(V(x * 3.6f, 0.5f, z * 3.6f), 13505) + 0.011f * gn(V(x * 10.0f, 0.5f, z * 10.0f), 13506);
}
static const float STONE_LIT = 0.66f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.46f, 0.16f, std::fabs((z - 1.40f) + 0.17f * (x - 4.2f) + 0.10f * gn(V(x * 1.1f, 0.5f, 0.5f), 13507))); }
static float SPARED(float, float) { return 0.15f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = -0.55f + 0.30f * step01(0.08f, 0.12f, y); m.grit = 0.52f; m.litter = -0.08f; return m; }
static void STONES(std::vector<block>& q) {
	// 掉得远的几块大的：都是路沿石上崩下来的角，平的一面朝哪儿的都有
	struct big { float x, z, a, b, c, yaw, pitch, roll, tone, split; }; static const big B[] = {{0.72f, 1.46f, 0.190f, 0.105f, 0.130f, 0.30f, 0.20f, -0.22f, 0.92f, 0.0f}, {1.74f, 1.76f, 0.140f, 0.090f, 0.110f, -0.70f, 0.12f, 0.18f, 0.80f, 0.0f}, {3.30f, 1.40f, 0.120f, 0.085f, 0.095f, 0.90f, 0.10f, -0.14f, 0.86f, 0.0f}, {3.92f, 1.98f, 0.225f, 0.100f, 0.150f, -0.24f, 0.14f, -0.12f, 0.90f, 0.22f}, {4.72f, 1.62f, 0.130f, 0.090f, 0.100f, 0.55f, 0.22f, 0.24f, 0.78f, 0.0f}, {6.42f, 1.40f, 0.165f, 0.095f, 0.120f, -0.40f, 0.10f, -0.26f, 0.88f, 0.0f}, {7.20f, 1.74f, 0.110f, 0.080f, 0.090f, 0.20f, 0.18f, 0.12f, 0.76f, 0.0f}, {2.62f, 1.30f, 0.100f, 0.120f, 0.085f, 0.60f, 0.08f, 0.10f, 0.82f, 0.0f}};
	int id = 13510; for (const big& b : B) { const float g = std::fmax(set_on(b.x, b.z), -0.44f); q.push_back({V(b.x, g + 0.55f * b.b, b.z), V(b.a, b.b, b.c), b.yaw, b.pitch, b.roll, id, 0.82f, 1 + id % 3, 0, b.tone, 0, 0, id % 2 ? 0.012f : 0.0f, b.split}); id++; }
	crumbs(q, 210, 13530, 0.25f, 7.75f, 1.00f, 2.0f, 0.017f, 0.070f, [](float x, float z) { const float v = (z - 0.98f) / std::fmax(out_(x), 0.10f); return v > 1.25f || out_(x) < 0.12f ? 0.0f : 0.75f + 0.45f * v; });
}
#include "verge_skin.hpp"
