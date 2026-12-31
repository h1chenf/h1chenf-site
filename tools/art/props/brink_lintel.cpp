// 路沿底下水边上，拾柒：旧桥上拆下来的两条长石板，扔在路脚。长的一条一头搭在路根上，斜着伸进水里，三分之二的地方断了，前半截自己又翘起来，断口朝天；短的一条横在它底下，只露一个角。
// 谁做的：从前这儿过水的桥。怎么坏的：断了，换了新的，旧的顺手往路边一掀。板面正中让鞋底磨出一道浅槽，还看得见。
// 影子：一条长斜线从左后头扎进右前头的水里，水里又冒出来短短一截，朝另一边斜着；连倒影合起来是一个折断的叉。
#define NO_EXTRA
#define VERGE_TOP 0.05f
#define VERGE_LEN 5.2f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.95f}}
static const int VAR = 141;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
static float LAND(float x, float z, float y) {
	const float a = std::hypot((x - 1.35f) / 1.25f, (z - 0.92f) / 0.62f) + 0.16f * gn(V(x * 1.9f, 0.5f, z * 1.9f), 14101);
	return std::fmax(y, mix(-0.262f, -0.62f, step01(0.30f, 1.25f, a))) + 0.022f * gn(V(x * 2.7f, 0.5f, z * 2.7f), 14102) + 0.008f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 14103);
}
static const float STONE_LIT = 0.64f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.06f
static float BRIGHT(float x, float z) { return step01(0.40f, 0.14f, std::fabs((z - 1.86f) - 0.45f * (x - 2.05f))); }
static float SPARED(float, float) { return 0.6f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = 0.12f * step01(0.05f, 0.09f, y) - 0.10f; m.grit = 0.28f * step01(0.12f, 0.02f, y); m.litter = 0.10f; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(1.930f, -0.208f, 1.800f), V(1.300f, 0.112f, 0.245f), 0.420f, 0.050f, -0.112f, 14110, 0.42f, 3, 0, 1.00f, 0.022f, 0.030f, 0.010f, 0.0f});          // 长的后半截
	q.push_back({V(3.900f, -0.338f, 2.880f), V(0.560f, 0.112f, 0.240f), 0.760f, 0.080f, 0.205f, 14111, 0.46f, 4, 0, 0.92f, 0.020f, 0.030f, 0.010f, 0.0f});          // 断下来的前半截，远的那头翘着
	q.push_back({V(2.150f, -0.420f, 1.560f), V(0.900f, 0.098f, 0.220f), -0.330f, 0.060f, 0.075f, 14112, 0.50f, 3, 0, 0.84f, 0.014f, 0, 0.010f, 0.30f});          // 横在底下的那条
	q.push_back({V(3.180f, -0.430f, 2.560f), V(0.150f, 0.080f, 0.110f), -0.40f, 0.12f, 0.12f, 14113, 0.70f, 3, 0, 0.86f, 0, 0, 0.0f, 0.0f});          // 断口上崩下来的
	q.push_back({V(3.420f, -0.402f, 2.240f), V(0.110f, 0.075f, 0.090f), 0.80f, 0.16f, -0.18f, 14114, 0.74f, 2, 0, 0.80f, 0, 0, 0.0f, 0.0f});
	q.push_back({V(0.500f, -0.365f, 1.420f), V(0.160f, 0.110f, 0.115f), 0.35f, 0.08f, -0.10f, 14115, 0.82f, 3, 0, 0.78f, 0, 0, 0.012f, 0.0f});
	crumbs(q, 34, 14120, 0.3f, 4.2f, 1.02f, 2.6f, 0.016f, 0.050f, [](float x, float z) { return set_on(x, z) > -0.50f ? 1.0f : 0.0f; });
}
#define STONE_WALK(id) ((id) < 3)
#include "verge_skin.hpp"
