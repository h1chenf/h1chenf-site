// 路沿底下水边上，贰拾柒：路上的沟水带着沙，从两块路基石当中淌出来，在水里堆成一小片浅滩。水自己在滩上冲出三四条弯沟，把滩分成一瓣一瓣；瓣头上平平的，一到边就陡下去。滩上搁着退水留下的一溜碎草棍。
// 谁做的：雨水和沙。怎么坏的：每下一场大雨改一回道，旧沟淤平了，新沟冲开。
// 影子：贴着水面几瓣矮矮的平滩，一瓣搭着一瓣，当中弯弯几道水；外头那道边忽进忽出。
#define NO_EXTRA
#define VERGE_TOP 0.05f
#define VERGE_LEN 6.0f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.85f}}
static const int VAR = 148;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
// 沟：从沙口往外散开的几条，越走越宽越浅；点是手摆的
static const float RUN[][5][2] = {          // 朝人这边散开的：横着走的沟在人眼里是一长条黑边，把滩勒成一条一条趴着的东西
	{{2.55f, 0.95f}, {2.48f, 1.50f}, {2.80f, 2.05f}, {2.66f, 2.62f}, {3.05f, 3.35f}}, {{2.50f, 1.40f}, {2.12f, 1.82f}, {1.78f, 2.10f}, {1.62f, 2.62f}, {1.12f, 3.10f}}, {{2.70f, 1.86f}, {3.22f, 2.06f}, {3.40f, 2.52f}, {3.96f, 2.78f}, {4.22f, 3.30f}},
	{{2.05f, 1.66f}, {1.62f, 1.62f}, {1.22f, 1.92f}, {0.86f, 2.02f}, {0.40f, 2.62f}}, {{2.95f, 1.18f}, {3.34f, 1.42f}, {3.46f, 1.92f}, {3.92f, 2.26f}, {4.10f, 2.95f}}, {{3.36f, 1.40f}, {3.90f, 1.46f}, {4.22f, 1.84f}, {4.36f, 2.22f}, {4.86f, 2.66f}},
};
static float gully(float x, float z, float* along) {          // 离最近那条沟的中线多远，沟有多宽在里头已经减掉了
	float d = 9.0f; *along = 0; const float u = x + 0.14f * gn(V(x * 2.3f, 0.5f, z * 2.3f), 14801) + 0.055f * gn(V(x * 6.5f, 0.5f, z * 6.5f), 14802), v = z + 0.14f * gn(V(x * 2.3f, 4.5f, z * 2.3f), 14801) + 0.050f * gn(V(x * 6.5f, 4.5f, z * 6.5f), 14802);          // 弯得厉害些，沿子才不是一刀切的
	for (int k = 0; k < 6; k++) for (int i = 0; i < 4; i++) {
		const float ax = RUN[k][i][0], az = RUN[k][i][1], bx = RUN[k][i + 1][0] - ax, bz = RUN[k][i + 1][1] - az, t = sat(((u - ax) * bx + (v - az) * bz) / (bx * bx + bz * bz)), s = (i + t) / 4.0f, w = mix(k ? k > 2 ? 0.030f : 0.050f : 0.085f, k ? k > 2 ? 0.085f : 0.120f : 0.170f, s), e = std::hypot(u - ax - bx * t, v - az - bz * t) - w; if (e < d) { d = e; *along = s; }
	}
	return d + 0.030f * gn(V(x * 3.6f, 2.5f, z * 3.6f), 14811) - 0.040f * std::fmax(chips(V(x, 0.0f, z), 0.17f, 14812), 0.0f);          // 沿子塌进沟里几块，宽一截窄一截
}
static float lobe(float x, float z) {          // 滩：几瓣拼起来的，负的在滩上
	const float big = 0.20f * gn(V(x * 1.3f, 0.5f, z * 1.5f), 14803) + 0.085f * gn(V(x * 3.4f, 0.5f, z * 4.0f), 14804) + 0.030f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 14809);
	const auto pad = [&](float cx, float cz, float a, float b) { return (std::hypot((x - cx) / a, (z - cz) / b) - 1.0f) * std::sqrt(a * b); };
	return smin(smin(smin(pad(2.50f, 1.15f, 1.35f, 0.90f), pad(1.30f, 1.95f, 0.86f, 0.66f), 0.12f), pad(3.75f, 1.98f, 1.02f, 0.66f), 0.12f), pad(2.45f, 2.60f, 0.78f, 0.62f), 0.12f) + big;
}
static float LAND(float x, float z, float y) {
	float s; const float e = lobe(x, z), g = gully(x, z, &s), crown = mix(-0.200f, -0.283f, step01(1.0f, 2.7f, z)) + 0.022f * gn(V(x * 1.1f, 0.5f, z * 1.1f), 14805) + 0.011f * gn(V(x * 3.3f, 0.5f, z * 3.3f), 14810);
	const float soft = e + 0.05f * gn(V(x * 2.1f, 1.5f, z * 2.1f), 14808), h0 = crown - 0.014f * step01(-0.20f, -0.02f, e) - 0.30f * step01(-0.02f, 0.62f, soft);
	float h = h0; if (h < -0.325f) h = -0.325f + 0.34f * (h + 0.325f) - 0.17f * std::fmax(e - 0.10f, 0.0f);          // 水线以下的坡放缓到三成：水低一拃的地方，露出来的是滩，不是一条条面包
	 h -= mix(0.085f, 0.060f, s) * step01(0.055f, -0.045f, g) - 0.012f * bell(g - 0.075f, 0.05f);
	h += 0.0045f * std::sin((x * 0.35f + z + 0.12f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 14806)) * 74.0f) * step01(-0.16f, -0.08f, e) * step01(0.01f, -0.03f, e) * step01(0.0f, 0.1f, g);          // 水边上一道一道浪花纹
	return std::fmax(std::fmax(y, h), apron(x, z, std::hypot((x - 2.6f) / 3.10f, (z - 0.92f) / 3.00f), 14850)) + 0.006f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 14807);
}
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.40f, 0.14f, std::fabs((z - 1.90f) - 0.26f * (x - 2.8f))); }
static float SPARED(float, float) { return 0.4f; }
static mixes TILT(float x, float z) { mixes q{0, 0, 0}; const float e = lobe(x, z); q.sod = -0.5f + 0.42f * step01(1.35f, 1.10f, z); q.grit = -0.20f + 0.35f * step01(1.5f, 1.1f, z); q.bar = 0.85f * step01(1.15f, 1.45f, z); q.litter = 0.34f * bell(e + 0.20f, 0.045f) - 0.05f; return q; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(1.980f, -0.215f, 1.080f), V(0.230f, 0.130f, 0.130f),  0.16f, 0.06f, -0.05f, 14820, 0.74f, 3, 0, 0.90f, 0.008f, 0, 0.012f, 0.0f});          // 沟口两边的路基石，一块让水冲歪了
	q.push_back({V(3.180f, -0.240f, 1.120f), V(0.260f, 0.115f, 0.140f), -0.30f, 0.09f,  0.10f, 14821, 0.72f, 3, 0, 0.84f, 0.008f, 0, 0.012f, 0.28f});
	q.push_back({V(3.600f, -0.300f, 1.420f), V(0.120f, 0.075f, 0.090f),  0.70f, 0.12f, -0.14f, 14822, 0.80f, 2, 0, 0.80f, 0, 0, 0.0f, 0.0f});
	q.push_back({V(2.380f, -0.330f, 1.900f), V(0.150f, 0.075f, 0.100f), -0.50f, 0.05f,  0.08f, 14823, 0.82f, 2, 0, 0.74f, 0, 0, 0.0f, 0.0f});          // 冲出来搁在沟当中的，水从两边绕
	q.push_back({V(1.420f, -0.345f, 2.240f), V(0.110f, 0.060f, 0.080f),  0.90f, 0.10f, -0.10f, 14824, 0.84f, 2, 0, 0.70f, 0, 0, 0.0f, 0.0f});
	crumbs(q, 110, 14830, 0.6f, 4.9f, 1.05f, 2.7f, 0.012f, 0.046f, [](float x, float z) { float s; const float g = gully(x, z, &s); return lobe(x, z) < 0.0f ? mix(1.0f, 0.60f, step01(1.2f, 2.2f, z)) * (g < 0.06f ? 1.0f : 0.45f) : 0.0f; });          // 沟底、沟边上石子多
}
#include "verge_skin.hpp"
