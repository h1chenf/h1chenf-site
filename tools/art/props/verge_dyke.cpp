// 路前头的地，第二十九件：一道老土埂。从右后头斜着压到左前头，黑黑的一长条，上头长着草；当中叫牲口天天翻，踩豁了一个口子，口子里汪着水。埂后头那一溜是低田，水平平的，只从左边露出来。
// 谁做的：早年挡水的人家，一锹一锹堆的。怎么坏的：牲口踩的，豁口底下掏出一窝一窝的泥。
// 影子：一道粗黑线斜着切过去，左后头一片平平的亮；黑线当中断了一口，亮从那儿漏出来一小块。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 132;
#define VERGE_TOP -0.24f
#define NO_EXTRA
#include "verge.hpp"
#include "verge_bits.hpp"
static const trail R = {{7.10f, 0, 2.75f}, {5.95f, 0, 3.30f}, {4.70f, 0, 4.25f}, {3.70f, 0, 5.40f}, {2.85f, 0, 6.90f}, {1.95f, 0, 8.30f}, {1.55f, 0, 9.70f}, {1.45f, 0, 10.80f}};
static const float LEVEL = -0.800f;                                                         // 低田里的水
struct dyke { float a, s, top, gap; };                                                      // a 离埂当中多远（正的 = 靠人这边），s 顺着走多远，top 这儿剩几成高，gap 豁口有几成
static dyke at_dyke(float x, float z) {
	float s; const float a = R.at(x, z, &s) + 0.12f * gn(V(x * 1.0f, 0.5f, z * 1.0f), 13701); const float g = step01(2.55f, 3.05f, s + 0.10f * gn(V(a * 3.0f, 0.5f, 0.5f), 13703)) * step01(4.20f, 3.70f, s + 0.10f * gn(V(a * 3.0f, 4.5f, 0.5f), 13703));
	return {a, s, (0.86f + 0.24f * gn(V(s * 0.75f, 0.5f, 0.5f), 13704) + 0.10f * gn(V(s * 2.3f, 0.5f, 0.5f), 13705)) * step01(0.0f, 1.0f, s), g};
}
// 低田左边、前头再拦一道矮矮的旧埂，弯过来搭在土埂上：水不能铺到这件的左头，一铺到就让接缝一刀切断
static const trail E = {{0.22f, 0, 2.40f}, {0.34f, 0, 4.00f}, {0.55f, 0, 5.40f}, {0.80f, 0, 6.50f}, {1.18f, 0, 7.45f}, {1.80f, 0, 8.45f}, {2.60f, 0, 9.40f}};
static float edge_(float x, float z) { return E.at(x, z) + 0.13f * gn(V(x * 0.7f, 0.5f, z * 0.9f), 13721) + 0.045f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 13722); }          // 大于 0 是有水那边
static float field_(float x, float z, const dyke& q) { return step01(-0.36f, -0.62f, q.a) * step01(6.9f, 6.0f, x) * step01(1.75f, 2.45f, z - 0.25f * gn(V(x * 1.1f, 0.5f, 0.5f), 13706)) * step01(0.04f, 0.30f, edge_(x, z)); }          // 埂后头的低田
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z); const dyke q = at_dyke(x, z); const float f = field_(x, z, q);
	y += far * (swell(x, z, 13707) + 0.090f * tuft(x, z, 13710) * step01(0.40f, 0.80f, std::fabs(q.a))) * (1.0f - f);
	y = mix(y, LEVEL - 0.030f + 0.050f * step01(0.10f, 0.42f, gn(V(x * 0.9f, 0.5f, z * 0.8f), 13708) + 0.25f * gn(V(x * 3.0f, 0.5f, z * 2.6f), 13709)) + 0.010f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 13711), far * f);
	{ const float e = edge_(x, z); y = std::fmax(y, mix(y, LEVEL + 0.050f + 0.038f * gn(V(x * 1.3f, 0.5f, z * 1.3f), 13723) + 0.030f * facets(V(x, 0.5f, z), 0.17f, 13724), far * step01(0.36f, 0.07f, std::fabs(e + 0.03f)) * step01(5.2f, 6.6f, z))); }          // 那道矮埂：高出水面一指到一拃
	// 埂：靠人这边陡一点，草一丛一丛；踩豁的地方塌成两个斜坡
	const float side = q.a > 0 ? 0.50f : 0.62f, body = step01(side, 0.10f, std::fabs(q.a) + 0.075f * chips(V(x, 0.5f, z), 0.62f, 13712) + 0.05f * gn(V(x * 2.1f, 0.5f, z * 2.1f), 13719)), h = 0.265f * q.top * (1.0f - 0.94f * q.gap) + (0.042f * facets(V(x, 0.5f, z), 0.24f, 13717) + 0.022f * chips(V(x, 0.5f, z), 0.12f, 13718)) * (1.0f - q.gap) + 0.050f * tuft(x * 1.6f, z * 1.6f, 13713) * (1.0f - q.gap);
	y = std::fmax(y, mix(y, lie(z) + h, far * body));
	// 豁口：踩出来的泥窝
	const float in = q.gap * step01(1.05f, 0.55f, std::fabs(q.a)); cell c = worley(V(x * 3.1f + 0.6f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 13714), 0.5f, z * 2.8f), 13715);
	y = mix(y, std::fmin(y, LEVEL - 0.010f - 0.060f * step01(0.44f, 0.16f, c.f1) + 0.022f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 13716)), far * in);
	y += far * 0.075f * mound(x, z, 6.35f, 7.70f, 1.05f, 1.4f, 13720);
	return y;
}
static float WATER(float x, float z) { const dyke q = at_dyke(x, z); return z > 1.8f && (field_(x, z, q) > 0.2f || (q.gap > 0.3f && std::fabs(q.a) < 1.1f)) ? LEVEL : -9.0f; }
static const float STONE_LIT = 0.70f;
static float BRIGHT(float x, float z) { const dyke q = at_dyke(x, z); return std::fmax(field_(x, z, q), q.gap * step01(1.05f, 0.7f, std::fabs(q.a))); }
static float SPARED(float x, float z) { const dyke q = at_dyke(x, z); return mix(0.5f, 0.15f, tuft(x, z, 13710)) * step01(1.1f, 2.0f, q.a); }          // 埂的两边雨不冲：冲了就是一排竖褶子
static mixes TILT(float x, float z) {
	const dyke q = at_dyke(x, z); const float f = std::fmax(field_(x, z, q), q.gap * step01(1.05f, 0.7f, std::fabs(q.a))); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.40f * (1.0f - f) - 0.9f * f - 0.25f * step01(2.0f, 1.5f, z); m.grit = -0.16f; m.litter = 0.10f * f - 0.03f; m.bar = 0.5f * f;
	return m;
}
static void STONES(std::vector<block>& q) {
	auto by = [&](float s, float a, v3 half, float yaw, float roll, int seed, float deep) { const v3 c = R.pos(s); const float w = R.yaw(s); drop_stone(q, c.x + a * std::sin(w), c.z - a * std::cos(w), half, yaw, 0.08f, roll, seed, deep, 0.78f, 0.86f, 3, 0.014f); };
	by(2.72f, 0.36f, V(0.200f, 0.110f, 0.140f), 0.4f, 0.12f, 13730, 0.34f); by(4.08f, 0.16f, V(0.170f, 0.095f, 0.130f), 1.1f, -0.16f, 13731, 0.36f); by(3.40f, 0.62f, V(0.150f, 0.070f, 0.110f), 2.0f, 0.10f, 13732, 0.40f); by(3.72f, 0.95f, V(0.090f, 0.050f, 0.070f), 0.2f, 0.14f, 13733, 0.36f);          // 豁口里垫过的石头
	scatter(q, 30, 13740, [](float x, float z) { const dyke d = at_dyke(x, z); return field_(x, z, d) > 0.2f ? 0.0f : std::fabs(d.a) < 0.45f ? 0.0f : 1.0f; });
}
#include "verge_skin.hpp"
