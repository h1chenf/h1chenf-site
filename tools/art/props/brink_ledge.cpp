// 路沿底下水边上，肆：天生的石层从路脚底下伸进水里。三层，一层比一层伸得远、一层比一层低，最外头那层刚让水漫着，缝里全是水。
// 谁做的：天生的，路就是照着它修的。怎么坏的：水顺着竖缝往里舔，外头那两层缺了几块，掉下去的沉在水里只露个角。
// 影子：右头高，往左一层一层斜着没进水里；跟头三件（骨牌、豁口、泥滩）都是反着来的。
#define VERGE_TOP 0.04f
#define VERGE_LEN 4.4f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.75f}}
static const int VAR = 35;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
static float LAND(float x, float z, float y) {
	const float a = std::hypot((x + 0.12f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 3501) - 3.05f) / 1.50f, (z - 0.80f) / 0.95f);
	return std::fmax(y, mix(-0.200f, -0.66f, step01(0.20f, 1.10f, a))) + 0.030f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 3503);
}
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
#define HUSH_ROCK 1
static float BRIGHT(float x, float z) { return step01(0.42f, 0.18f, std::fabs((z - 2.15f) + 0.38f * (x - 2.4f))); }          // 一条斜着的亮：从右后头的高处到左前头快没进水的那一角
static float SPARED(float, float) { return 0.7f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = -0.2f; m.grit = 0.30f * step01(0.14f, 0.02f, y); m.litter = 0.10f * bell(y - 0.035f, 0.020f) - 0.10f; return m; }
// 层面往左没下去，往里仰一点点
static inline float ply(v3 p) { return p.y - 0.052f * (p.x - 2.2f) + 0.018f * (p.z - 1.0f) + 0.013f * gn(p * V(1.1f, 1.0f, 1.3f), 3510) + 0.004f * gn(p * 5.0f, 3511); }
struct shelf { float top, thick, out, x0, x1, big; int seed; };
static const shelf SHELF[] = {{-0.118f, 0.098f, 1.62f, 1.55f, 4.02f, 0.92f, 1}, {-0.216f, 0.088f, 2.28f, 0.62f, 3.86f, 0.74f, 2}, {-0.302f, 0.120f, 3.10f, 0.12f, 3.34f, 1.10f, 3}};
// 前沿：一块一块的，块和块错开，有两块整个没了
static float face(float x, const shelf& s, int* id, float* seam) {
	const float q = (x + 0.05f * gn(V(x * 2.0f, s.seed * 1.7f, 0.5f), 3521)) / s.big + s.seed * 0.37f + 20.0f; int i = (int)std::floor(q); float g = q - i; const float shift = 0.24f * (rnd1(i + s.seed * 31, 3522) - 0.5f);
	if (g < 0.5f + shift * 0.0f) {} *id = i + s.seed * 57; *seam = std::fmin(g, 1.0f - g) * s.big;
	const float gone = rnd1(i + s.seed * 31, 3523) < (s.seed == 1 ? 0.0f : 0.24f) ? 0.42f + 0.22f * rnd1(i, 3524) : 0.0f;
	return s.out + 0.30f * (rnd1(i + s.seed * 31, 3525) - 0.5f) + 0.16f * (g - 0.5f) * (rnd1(i + s.seed * 31, 3526) - 0.5f) - gone;
}
static float rock(v3 p) {
	const float l = ply(p); if (l > 0.12f) return l - 0.06f;
	const float wx = p.x + 0.045f * gn(p * 2.3f, 3532), wz = p.z + 0.040f * gn(p * 2.1f, 3533), chip = 0.034f * facets(p * V(1.0f, 1.7f, 1.0f), 0.22f, 3535) + 0.010f * facets(p, 0.075f, 3536);
	float d = 9.0f;
	for (const shelf& s : SHELF) {
		int id; float seam; const float f = face(wx, s, &id, &seam);
		const float lift = 0.026f * (rnd1(id, 3548) - 0.55f) + 0.030f * (wz - f) * (rnd1(id, 3549) - 0.35f) + 0.030f * (rnd1(id, 3550) - 0.5f) * (wx - (std::floor(wx / s.big) + 0.5f) * s.big), slit = rnd1(id, 3551) < 0.75f ? 0.006f + 0.026f * sqr(rnd1(id, 3552)) * (1.0f + 1.4f * gn(V(p.z * 2.4f, id * 1.7f, 0.5f), 3553)) : -0.02f;
		const float fr = wz - f + chip, ends = std::fmax(s.x0 - wx + 0.22f * gn(V(p.z * 1.7f, 0.5f, s.seed * 1.1f), 3540), wx - s.x1 + 0.22f * gn(V(p.z * 1.7f, 0.5f, s.seed * 3.1f), 3541)) + chip;
		const float pit = 0.016f * step01(0.30f, 0.48f, gn(V(p.x * 2.1f, 0.5f, p.z * 2.4f), 3555)) + 0.012f * step01(0.10f, 0.02f, std::fabs(gn(V(p.x * 0.8f, 0.5f, p.z * 2.6f), 3554)));      // 让水窝出来的浅坑、淌水的浅槽
		const float y = std::fmax(l - s.top - lift + pit + 0.009f * gn(p * V(4.0f, 0, 4.0f), 3542), s.top - s.thick - l + 0.012f * gn(p * V(5.0f, 0, 5.0f), 3543));
		d = std::fmin(d, smax(smax(smax(fr * 0.9f, ends, 0.035f), y, 0.016f + 0.020f * sat(gn(p * 3.0f, 3544))), (slit - seam) * 0.9f, 0.018f));
	}
	d = std::fmin(d, smax(std::fmax((wz - 1.28f + 0.16f * gn(V(p.x * 1.6f, 0.5f, 0.5f), 3545) + chip) * 0.9f, std::fmax(1.30f - wx, wx - 3.75f)), l + 0.175f, 0.03f));                         // 层当中的软石头，凹在里头
	return smax(d, 0.86f - p.z, 0.01f);
}
static void STONES(std::vector<block>& q) {
	// 掉下去的两块：斜着沉在水里，只露一个角
	q.push_back({V(1.330f, -0.372f, 2.780f), V(0.330f, 0.055f, 0.220f), 0.50f, 0.18f, 0.20f, 3501, 0.55f, 2, 0, 0.92f, 0, 0, 0.014f, 0.0f});
	q.push_back({V(3.880f, -0.340f, 2.330f), V(0.260f, 0.060f, 0.200f), -0.62f, 0.10f, -0.24f, 3502, 0.60f, 2, 0, 0.88f, 0, 0, 0.014f, 0.0f});
	for (int i = 0; i < 16; i++) { const float x = 0.5f + 3.5f * rnd1(i, 3515), z = 1.05f + 0.75f * rnd1(i, 3516), r = 0.020f + 0.045f * std::pow(rnd1(i, 3517), 2.0f); drop_stone(q, x, z, V(r * 1.4f, r * 0.8f, r), 6.28f * rnd1(i, 3518), 0.4f * (rnd1(i, 3519) - 0.5f), 0.4f * (rnd1(i, 3520) - 0.5f), 3540 + i, 0.30f, 0.6f + 0.35f * rnd1(i, 3527), 1.0f, 1, 0); }
}
static float extra(v3 p, int* k) { *k = 4; return rock(p); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define ROCK_BED(p) ply(p)
#define ROCK_LIP(p) (-0.10f - ply(p))
#define ROUGH_PITS 0.30f
#include "verge_skin.hpp"
