// 路沿底下水边上，贰拾伍：石头缝里渗出来的硬水，流到哪儿就在哪儿长石头，一年一张纸厚。长成七八个浅池子，一个比一个低，边沿都平平的跟水面一样高，水从这个的边上漫进那个，最后漫进大水里。
// 谁做的：水自己。怎么坏的：右边头一个大的边沿让人踩塌了一口，水全从那儿走，底下那两个干了一半，池底裂开、长了毛。
// 影子：贴着水面几道细细的弯边，大大小小不成排；一汪一汪水比外头的水高出一点，亮得早。
#define NO_EXTRA
#define VERGE_TOP 0.05f
#define VERGE_LEN 5.0f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.45f}}
#define OWN_WATER
static const int VAR = 145;
#include "core.hpp"
#include "block.hpp"
static float WATER(float x, float z);
#include "brink.hpp"
#include "brink_bits.hpp"
// 池子：正中、长短半径、斜多少、水面多高、边沿比水高多少、水有几成满（1 满，0 干了）
struct basin { float x, z, a, b, turn, top, dry; };
static const basin PAN[] = {
	{1.480f, 1.340f, 0.860f, 0.420f,  0.06f, -0.088f, 0.0f}, {2.620f, 1.220f, 0.330f, 0.200f, -0.22f, -0.128f, 0.0f}, {3.120f, 1.320f, 0.250f, 0.190f,  0.30f, -0.158f, 1.0f}, {2.560f, 1.820f, 0.740f, 0.330f,  0.12f, -0.168f, 0.0f}, {0.560f, 1.840f, 0.300f, 0.220f,  0.30f, -0.196f, 0.0f},
	{1.360f, 2.060f, 0.400f, 0.190f, -0.10f, -0.206f, 0.0f}, {3.560f, 1.780f, 0.280f, 0.190f,  0.24f, -0.222f, 1.0f}, {2.020f, 2.460f, 0.260f, 0.170f,  0.20f, -0.244f, 0.0f}, {3.020f, 2.420f, 0.620f, 0.250f, -0.08f, -0.250f, 0.0f}, {4.060f, 2.120f, 0.230f, 0.150f,  0.10f, -0.268f, 1.0f},
};
static const int NPAN = sizeof(PAN) / sizeof(PAN[0]);
// 离边沿多远（米，里头是负的）：边是一瓣一瓣鼓出去的，不是圆的
static float edge_(int i, float x, float z) {
	const basin& c = PAN[i]; const float dx = x - c.x + 0.120f * gn(V(x * 1.5f, 0.5f, z * 1.5f), 14512) + 0.050f * gn(V(x * 4.4f, 0.5f, z * 4.4f), 14513), dz = z - c.z + 0.105f * gn(V(x * 1.5f, 4.5f, z * 1.5f), 14512) + 0.040f * gn(V(x * 4.4f, 4.5f, z * 4.4f), 14513), u = dx * std::cos(c.turn) + dz * std::sin(c.turn), v = -dx * std::sin(c.turn) + dz * std::cos(c.turn), r = std::hypot(u / c.a, v / c.b), th = std::atan2(v / c.b, u / c.a);
	const float wob = 0.20f * gn(V(std::cos(th) * 1.5f + i * 3.7f, std::sin(th) * 1.5f, 0.5f), 14501) + 0.085f * std::fabs(gn(V(std::cos(th) * 4.2f + i * 5.1f, std::sin(th) * 4.2f, 0.5f), 14502)) + 0.020f * gn(V(x * 14.0f, 0.5f, z * 14.0f), 14503);
	return (r - 1.0f - wob) * std::sqrt(c.a * c.b) * 0.95f;
}
static float bitten(float x, float z) { return step01(0.24f, 0.08f, std::hypot((x - 3.340f) / 1.0f, (z - 1.500f) / 0.8f)); }          // 踩塌的那一口
static float LAND(float x, float z, float y) {
	float h = -9.0f;
	for (int i = 0; i < NPAN; i++) {
		const float e = edge_(i, x, z), rim = PAN[i].top + 0.010f - 0.020f * sqr(std::fmin(e / 0.040f, 0.0f)) * step01(-0.12f, 0.0f, e) + 0.004f * gn(V(x * 21.0f, i * 1.7f, z * 21.0f), 14505);
		const float in = PAN[i].top - 0.014f - 0.075f * step01(-0.030f, -0.200f, e) + 0.012f * gn(V(x * 5.0f, i * 2.3f, z * 5.0f), 14506), out = PAN[i].top + 0.008f - 0.35f * std::fmax(e, 0.0f) - 0.75f * std::fmax(e - 0.035f, 0.0f) - 0.05f * step01(0.02f, 0.07f, e + 0.03f * gn(V(x * 5.0f, i * 2.9f, z * 5.0f), 14514)) + 0.016f * gn(V(x * 9.0f, i * 1.3f, z * 9.0f), 14507) * step01(0.0f, 0.06f, e);
		const float one = e < -0.055f ? in : e < 0.0f ? std::fmax(rim, in) : out; h = smax(h, one, 0.008f);
	}
	h -= 0.045f * bitten(x, z) * step01(-0.20f, -0.12f, h);
	const float bed = mix(-0.330f, -0.64f, step01(0.30f, 1.10f, std::hypot((x - 2.30f) / 2.50f, (z - 0.92f) / 2.05f) + 0.10f * gn(V(x * 1.4f, 0.5f, z * 1.4f), 14508)));
	return std::fmax(std::fmax(y, bed + 0.020f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 14509)), h) + 0.0035f * gn(V(x * 30.0f, 0.5f, z * 30.0f), 14510);
}
static float WATER(float x, float z) {          // 站在哪个池子里，水就到哪个的边；踩塌的那边往下漏，水浅一指
	float top = -9.0f; for (int i = 0; i < NPAN; i++) if (edge_(i, x, z) < 0.010f && PAN[i].top > top) top = PAN[i].dry > 0.5f ? PAN[i].top - 0.046f : i == 1 ? PAN[i].top - 0.030f : PAN[i].top + 0.002f; return top;
}
static const float STONE_LIT = 0.60f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.50f, 0.18f, std::fabs((z - 1.80f) - 0.30f * (x - 2.2f))); }
static float SPARED(float, float) { return 0.4f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; float e = 9; for (int i = 0; i < NPAN; i++) e = std::fmin(e, std::fabs(edge_(i, x, z))); m.sod = -0.5f + 0.35f * step01(0.35f, 0.65f, gn(V(x * 1.7f, 0.5f, z * 1.7f), 14511)); m.grit = -0.3f; m.bar = 0.75f * step01(0.10f, 0.03f, e); m.litter = 0.05f; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(3.420f, -0.262f, 1.560f), V(0.110f, 0.050f, 0.070f), 0.40f, 0.12f, 0.20f, 14520, 0.84f, 2, 0, 0.92f, 0, 0, 0.0f, 0.0f});          // 踩塌下来的两块边
	q.push_back({V(3.600f, -0.262f, 1.700f), V(0.080f, 0.040f, 0.060f), -0.70f, 0.10f, -0.14f, 14521, 0.84f, 2, 0, 0.90f, 0, 0, 0.0f, 0.0f});
	crumbs(q, 26, 14530, 0.3f, 4.6f, 1.02f, 3.0f, 0.010f, 0.026f, [](float x, float z) { return set_on(x, z) > -0.36f ? 1.0f : 0.0f; });
}
#include "verge_skin.hpp"
