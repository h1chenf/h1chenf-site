// 路沿底下水边上，伍：水里头还有一条更老的路。两排大石板，缝还对得齐齐的，整个往右前头歪下去，靠里的角露在水面上，往外一块一块没进水里；当中缺了一块，黑洞洞一方水。
// 谁做的：头一回修路的人。怎么坏的：水涨上来以后没人再走，底下的土叫水泡软了，一整片一起沉。
// 影子：水面上一大片斜的石板地，当中一条折线，越往右越低，最后只剩石板的角。
#define VERGE_TOP 0.02f
#define VERGE_LEN 5.2f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 4.45f}}
static const int VAR = 36;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
// 沉下去的那一整片：左后头高、右前头低。当中（顺着缝）折了一道，靠外那半边折得更陡
static inline float plane(float x, float z) { const float far = std::fmax(z - 2.35f, 0.0f); return -0.205f - 0.034f * (x - 0.6f) - 0.036f * (z - 1.2f) - 0.040f * far - 0.020f * sqr(std::fmax(x - 2.9f, 0.0f)); }
static float LAND(float x, float z, float y) {
	const float a = std::hypot((x + 0.14f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 3601) - 1.30f) / 1.70f, (z - 0.80f) / 0.72f);
	return std::fmax(std::fmax(y, mix(-0.225f, -0.66f, step01(0.20f, 1.10f, a))), plane(x, z) - 0.150f - 0.5f * std::fmax(std::fmax(x - 4.55f, z - 3.70f), 0.0f)) + 0.026f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 3603);
}
static const float STONE_LIT = 0.74f;
#define STONE_DIM 0.52f
#define STONE_LEAN 0.06f
static float BRIGHT(float x, float z) { return step01(0.62f, 0.26f, std::fabs((z - 2.0f) - 0.36f * (x - 1.4f))); }                    // 斜着往右前头去的一条
static float SPARED(float, float) { return 0.7f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = -0.25f; m.grit = 0.30f * step01(0.14f, 0.02f, y); m.litter = 0.12f * bell(y - 0.035f, 0.020f) - 0.12f; return m; }
static void STONES(std::vector<block>& q) {
	// 两排石板：一排靠里、一排靠外，一块九十公分上下，缝错开半块。整片斜着放（顺着老路的方向），所以石板的边在画面里是斜的
	const float YAW = -0.34f, cy = std::cos(YAW), sy = std::sin(YAW); int id = 0;
	for (int row = 0; row < 3; row++) {
		float u = -0.25f + 0.42f * (row % 2);
		for (int k = 0; k < 6; k++) {
			const int s = row * 10 + k; const float len = 0.78f + 0.30f * rnd1(s, 3611), dep = 0.66f, cu = u + len * 0.5f, cv = (row - 1) * (dep + 0.012f); u += len + 0.014f;
			const float x = 2.25f + cu * cy - 1.55f * cy + cv * (-sy), z = 2.15f + cu * (-sy) - 1.55f * (-sy) + cv * cy;
			if (x < 0.35f || x > 4.85f || z < 1.12f || z > 3.95f) continue;
			if (row == 1 && k == 2) continue;                                       // 缺的那一块
			const float sag = 0.020f * (rnd1(s, 3612) - 0.5f) - (row == 2 && k == 1 ? 0.030f : 0.0f), rx = -0.036f - (z > 2.35f ? 0.040f : 0.0f) + 0.030f * (rnd1(s, 3613) - 0.5f), rz = -0.034f + 0.034f * (rnd1(s, 3614) - 0.5f) - 0.030f * std::fmax(x - 2.9f, 0.0f);
			q.push_back({V(x, plane(x, z) - 0.062f + sag, z), V(len * 0.5f, 0.062f, dep * 0.5f), -YAW, -rx, rz, 3600 + id++, 0.34f + 0.20f * rnd1(s, 3615), k % 3 == 0 ? 3 : 2, 0, 0.90f + 0.14f * rnd1(s, 3616), 0.010f, 0, 0.007f, rnd1(s, 3617) < 0.2f ? 0.25f : 0.0f});
		}
	}
	// 缺了的那一块翻在外头，斜插着，露半截
	q.push_back({V(3.420f, -0.330f, 3.420f), V(0.420f, 0.058f, 0.300f), 0.72f, 0.30f, 0.10f, 3650, 0.50f, 2, 0, 0.94f, 0.010f, 0, 0.010f, 0.0f});
	for (int i = 0; i < 22; i++) { const float x = 0.4f + 3.2f * rnd1(i, 3621), z = 1.05f + 0.50f * rnd1(i, 3622), r = 0.018f + 0.050f * std::pow(rnd1(i, 3623), 2.0f); drop_stone(q, x, z, V(r * 1.4f, r * 0.8f, r), 6.28f * rnd1(i, 3624), 0.4f * (rnd1(i, 3625) - 0.5f), 0.4f * (rnd1(i, 3626) - 0.5f), 3660 + i, 0.30f, 0.6f + 0.35f * rnd1(i, 3627), 1.0f, 1, 0); }
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define STONE_WALK(id) ((id) < 18)
#include "verge_skin.hpp"
