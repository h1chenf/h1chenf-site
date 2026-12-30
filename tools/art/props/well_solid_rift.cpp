// 井壁两边没凿过的山，第二块：跟 well_solid 不是一个样，井的左边、右边各放一块，一屏里就不会像照镜子。
// 这块当中斜着裂开一道大缝，从里头上角一路斜到外头下角，缝上头那片往外错了一点，底下掉了一块，留着一个歪的黑窝。
#include "core.hpp"
static const box BOX = {{-3.25f, -0.16f, -0.90f}, {2.20f, 5.80f, 2.00f}};
#define OFF 7.0f
#define SOLID_X 6.06f
#define LIFTS 0.0f, 2.0f
#define BEDS {0.94f, false, 0.0f, 0.0f, 0.0f, 0.30f, 0.0f, 0.0f}, {2.30f, false, 0.0f, 0.0f, 0.0f, 0.08f, 0.0f, 0.0f}, {2.41f, true, 0.0f, 0.0f, 0.0f, -0.12f, 0.0f, 0.0f}, {4.28f, false, 0.0f, 0.0f, 0.0f, 0.26f, 0.0f, 0.0f}, \
	{4.37f, true, 0.0f, 0.0f, 0.0f, -0.06f, 0.0f, 0.0f}, {9.0f, false, 0.0f, 0.0f, 0.0f, 0.16f, 0.0f, 0.0f}
#define BARE(s, y) 1.0f
#define CRACKS {norm(V(0.62f, 0.78f, 0.1f)), 1.62f, 0.05f, 0.8f, 171}, {norm(V(0.40f, -0.90f, 0.1f)), -2.35f, 0.04f, 0.5f, 172}
#define MOUNTAIN_SEED 60
#define MOUNTAIN_MORE(p, d) rift(p, d)
static float rift(v3 p, float d);
#include "well_mountain.hpp"
// 斜着那道大缝：量的是从井正中起的 x。缝上头那片往外错出来，缝里头是黑的
static float rift(v3 p, float d) {
	d += 0.95f * sqr(sat((3.72f - p.x) / 0.62f));                                     // 最里头那三十公分再往后让，别从井壁前头冒出来：那儿没给细贴图
	const float line = p.y - 4.55f + 0.98f * (p.x - 3.9f) + 0.16f * gn(V(p.x * 0.9f, p.y * 0.9f, 0.4f), 421) + 0.07f * facets(p, 0.42f, 422);          // 正的在缝上头
	d -= 0.13f * step01(-0.05f, 0.05f, line) * step01(0.5f, 1.0f, p.y) * step01(5.1f, 4.6f, p.y);
	const float slot = std::fabs(line) * 0.71f - 0.035f - 0.045f * step01(-0.1f, 0.5f, gn(V(p.x * 0.7f, 0.2f, 0.9f), 423)), deep = FACE - 0.42f - p.z;
	d = smax(d, -std::fmax(slot, deep), 0.02f);
	// 缝底下掉了一块：一个歪的窝，左边深、右边浅
	const v3 q = into(p - V(4.72f, 2.92f, FACE + 0.20f), 0.12f, 0.0f, -0.66f);
	const float hole = std::fmax(std::fmax(std::fabs(q.x) - 0.52f, std::fabs(q.y) - 0.24f), std::fabs(q.z) - 0.46f) + 0.06f * facets(p, 0.30f, 424);
	return smax(d, -hole, 0.03f);
}
