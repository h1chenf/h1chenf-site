// 路沿底下水边上，伍：水里头还有一条更老的路。两排大石板，缝还对得齐，从左后头斜着往右前头去，越走越低，一块一块没进水里；当中缺了一块，黑洞洞一方水。
// 谁做的：头一回修路的人。怎么坏的：水涨上来以后没人再走，底下的土叫水泡软了，一整片一起沉。
// 影子：水面上一大片斜的石板地，当中一条折线，越往右越低，最后只剩石板的角。
#define VERGE_TOP 0.02f
#define VERGE_LEN 5.2f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 4.45f}}
static const int VAR = 36;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
// 老路斜着从左后头往右前头去，越走越低：u 顺着路，v 横着（往镜头是正的）
static const float YA = 0.46f, CA = std::cos(YA), SA = std::sin(YA);
static inline float along(float x, float z) { return (x - 0.55f) * CA + (z - 1.60f) * SA; }
static inline float across(float x, float z) { return -(x - 0.55f) * SA + (z - 1.60f) * CA; }
static inline float plane(float x, float z) { return -0.182f - 0.048f * along(x, z) - 0.050f * across(x, z); }
static float LAND(float x, float z, float y) {
	const float a = std::hypot((x + 0.14f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 3601) - 0.95f) / 1.25f, (z - 0.80f) / 0.62f), u = along(x, z), v = std::fabs(across(x, z));
	return std::fmax(std::fmax(y, mix(-0.240f, -0.66f, step01(0.20f, 1.10f, a))), plane(x, z) - 0.165f - 0.6f * std::fmax(std::fmax(u - 4.05f, v - 0.62f), std::fmax(-0.10f - u, 0.0f))) + 0.022f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 3603);
}
static const float STONE_LIT = 0.74f;
#define STONE_DIM 0.52f
#define STONE_LEAN 0.06f
static float BRIGHT(float x, float z) { return step01(0.72f, 0.36f, std::fabs(across(x, z))); }                    // 斜着往右前头去的一条
static float SPARED(float, float) { return 0.7f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = -0.25f; m.grit = 0.30f * step01(0.14f, 0.02f, y); m.litter = 0.12f * bell(y - 0.035f, 0.020f) - 0.12f; return m; }
static void STONES(std::vector<block>& q) {
	// 两排石板，缝错开半块，一块挨一块；每块自己又歪一点，边沿高高低低地露出来，才看得出是铺的路，不是一块礁石
	int id = 0;
	for (int row = 0; row < 2; row++) {
		float u = row ? -0.30f : 0.0f;
		for (int k = 0; k < 7; k++) {
			const int s = row * 10 + k; const float len = 0.60f + 0.34f * rnd1(s, 3611), dep = 0.60f, cu = u + len * 0.5f, cv = (row - 0.5f) * (dep + 0.022f); u += len + 0.022f;
			const float x = 0.55f + cu * CA - cv * SA, z = 1.60f + cu * SA + cv * CA;
			if (x > 4.75f || z > 3.95f) continue;
			if (row == 1 && k == 2) continue;                                       // 缺的那一块
			const float up = (k == 1 && row == 0 ? 0.026f : k == 3 && row == 1 ? -0.030f : 0.0f) + 0.020f * (rnd1(s, 3612) - 0.5f);
			q.push_back({V(x, plane(x, z) - 0.070f + up, z), V(len * 0.5f, 0.070f, dep * 0.5f), YA + 0.030f * (rnd1(s, 3616) - 0.5f), 0.048f + 0.075f * (rnd1(s, 3613) - 0.5f), -0.048f + 0.080f * (rnd1(s, 3614) - 0.5f), 3600 + id++, 0.32f + 0.18f * rnd1(s, 3615), k % 3 == 0 ? 3 : 2, 0, 0.92f + 0.14f * rnd1(s, 3618), 0.010f, 0, 0.007f, s == 3 ? 0.20f : 0.0f});
		}
	}
	// 缺了的那一块翻在外头，斜插着，露半截
	q.push_back({V(2.980f, -0.345f, 3.560f), V(0.400f, 0.062f, 0.290f), 0.90f, 0.28f, 0.12f, 3650, 0.50f, 2, 0, 0.94f, 0.010f, 0, 0.010f, 0.0f});
	for (int i = 0; i < 22; i++) { const float x = 0.2f + 2.4f * rnd1(i, 3621), z = 1.02f + 0.42f * rnd1(i, 3622), r = 0.018f + 0.050f * std::pow(rnd1(i, 3623), 2.0f); drop_stone(q, x, z, V(r * 1.4f, r * 0.8f, r), 6.28f * rnd1(i, 3624), 0.4f * (rnd1(i, 3625) - 0.5f), 0.4f * (rnd1(i, 3626) - 0.5f), 3660 + i, 0.30f, 0.6f + 0.35f * rnd1(i, 3627), 1.0f, 1, 0); }
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define STONE_WALK(id) ((id) < 16)
#include "verge_skin.hpp"
