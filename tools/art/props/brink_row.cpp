// 路沿底下水边上，拾叁：一排竖着码在路根上的石板，全往左倒了。是备着修路用的，一块挨一块立着；头一块脚底下的泥一软，后头的跟着压过来，压到最左边那块已经平躺在水里。
// 谁做的：修路的人码的，码完没人再来。怎么坏的：右头两块还立得住，当中断了一块，断下来的那角滑在前头。
// 影子：从右往左一道一道斜着躺下去，越躺越平，像一把慢慢合上的扇子；亮的是朝右翻上来的面。
#define NO_EXTRA
#define VERGE_TOP 0.03f
#define VERGE_LEN 4.2f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 2.75f}}
static const int VAR = 137;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
static float LAND(float x, float z, float y) {
	const float a = std::hypot((x - 2.60f) / 1.50f, (z - 0.92f) / 0.78f) + 0.16f * gn(V(x * 1.9f, 0.5f, z * 1.9f), 13701), h = mix(-0.330f, -0.62f, step01(0.35f, 1.20f, a));
	return std::fmax(y, h) + 0.022f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 13702) + 0.008f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 13703);
}
static const float STONE_LIT = 0.66f;
#define STONE_DIM 0.42f
#define STONE_LEAN 0.06f
static float BRIGHT(float x, float z) { return step01(0.56f, 0.20f, std::fabs((z - 1.52f) + 0.10f * (x - 2.2f))); }
static float SPARED(float, float) { return 0.6f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = -0.15f; m.grit = 0.24f * step01(0.12f, 0.02f, y); m.litter = 0.16f * bell(y - 0.030f, 0.018f) - 0.08f; return m; }
static void STONES(std::vector<block>& q) {
	// 从右往左一块压一块：斜多少（从平躺算起）、多长、多厚、多深、往里往外错多少、左右转一点。脚与脚隔多远照厚薄算出来，块块挨着，没有悬空的
	struct leaf { float lean, L, t, w, z, yaw, tone, split; int broken; }; static const leaf S[] = {
		{1.24f, 0.480f, 0.066f, 0.225f, 1.440f,  0.10f, 0.82f, 0.0f, 2}, {1.17f, 0.520f, 0.056f, 0.250f, 1.500f,  0.05f, 0.92f, 0.0f, 1}, {1.06f, 0.470f, 0.078f, 0.215f, 1.420f,  0.13f, 0.80f, 0.0f, 3}, {0.94f, 0.560f, 0.060f, 0.255f, 1.530f,  0.06f, 0.96f, 0.0f, 2},
		{0.86f, 0.500f, 0.070f, 0.235f, 1.460f,  0.00f, 0.86f, 0.0f, 1}, {0.74f, 0.580f, 0.058f, 0.260f, 1.560f,  0.08f, 0.94f, 0.0f, 2}, {0.62f, 0.520f, 0.082f, 0.230f, 1.480f, -0.03f, 0.84f, 0.0f, 3}, {0.50f, 0.570f, 0.062f, 0.250f, 1.580f,  0.05f, 0.98f, 0.0f, 1},
		{0.39f, 0.540f, 0.072f, 0.240f, 1.500f, -0.06f, 0.88f, 0.0f, 2}, {0.29f, 0.600f, 0.060f, 0.262f, 1.600f,  0.04f, 1.00f, 0.0f, 2}, {0.20f, 0.560f, 0.074f, 0.240f, 1.560f, -0.10f, 0.90f, 0.26f, 1}, {0.10f, 0.520f, 0.064f, 0.225f, 1.680f,  0.14f, 0.84f, 0.0f, 3},
	};
	int id = 13710; float foot = 3.640f, base_ = -0.505f; for (const leaf& s : S) {
		const float c = std::cos(s.lean), k = std::sin(s.lean); q.push_back({V(foot - 0.5f * s.L * c + 0.5f * s.t * k, base_ + 0.5f * s.L * k + 0.5f * s.t * c, s.z), V(0.5f * s.L, 0.5f * s.t, s.w), s.yaw, 0.04f * (rnd1(id, 13711) - 0.5f), -s.lean, id, 0.50f, s.broken, 0, s.tone, 0, 0, id % 3 == 1 ? 0.008f : 0.0f, s.split});
		foot -= std::fmin(s.t / std::fmax(k, 0.16f), 0.36f) + 0.010f + 0.014f * rnd1(id, 13712); base_ += 0.0060f + (k < 0.4f ? 0.022f : 0.0f); id++;
	}
	q.push_back({V(1.980f, -0.345f, 2.120f), V(0.150f, 0.036f, 0.120f), 0.50f, 0.16f, -0.20f, 13730, 0.66f, 3, 0, 0.92f, 0, 0, 0.0f, 0.0f});          // 断下来的那角
	q.push_back({V(3.740f, -0.420f, 1.360f), V(0.120f, 0.130f, 0.110f), 0.20f, 0.06f, 0.10f, 13731, 0.82f, 2, 0, 0.78f, 0, 0, 0.012f, 0.0f});          // 右头挡着的毛石
	q.push_back({V(3.860f, -0.430f, 1.660f), V(0.100f, 0.110f, 0.085f), -0.50f, 0.12f, -0.12f, 13732, 0.84f, 3, 0, 0.72f, 0, 0, 0.0f, 0.0f});
	crumbs(q, 34, 13740, 0.5f, 3.9f, 1.02f, 2.2f, 0.015f, 0.050f, [](float x, float z) { return set_on(x, z) > -0.50f ? 1.0f : 0.0f; });
}
#define STONE_WALK(id) ((id) < 12)
#include "verge_skin.hpp"
