// 石笋·断过又长的：老的一根有腰那么粗，早先斜着断了，断口朝右上，一圈一圈的纹露在外头；断口靠左的高处又滴水长出一根细的，
// 一节一节往右错，错开的左边露着半圈台面。比人高一头。脚下摊着一层薄薄的结壳，边上断了，压着断下来的几块。原点在脚底正中。
#include "core.hpp"
static const box BOX = {{-0.84f, -0.22f, -0.70f}, {0.84f, 2.50f, 0.74f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_mite.hpp"
#include "cave_scan.hpp"

static const node K[] = {                                                          // 老的，粗的
	{0.30f, 0.415f, -0.03f,  0.00f, 0.98f, 0.10f},
	{0.45f, 0.375f, -0.05f,  0.02f, 0.98f, 0.16f},
	{1.50f, 0.300f, -0.01f,  0.00f, 1.12f, 0.00f},
};
static const node C[] = {                                                          // 断口上新长的
	{1.27f, 0.170f, -0.135f, 0.00f, 1.06f, 0.12f},
	{1.36f, 0.155f, -0.105f, 0.02f, 0.98f, 0.30f},
	{1.70f, 0.128f, -0.050f, 0.00f, 1.06f, 0.18f},
	{1.79f, 0.122f,  0.005f, 0.01f, 0.96f, 0.34f},
	{2.12f, 0.090f,  0.055f, 0.00f, 1.12f, 0.26f},
	{2.38f, 0.034f,  0.090f, 0.01f, 1.75f, 0.00f},
};
static const mite M[] = {{K, 3, -0.05f, 0.42f, -0.03f, 0.0f, 0.12f, 11, 5, 0.0f}, {C, 6, 0.92f, 0.19f, -0.135f, 0.0f, 0.05f, 8, 9, 0.008f}};
static const v3 CUT_N = norm(V(0.66f, 0.74f, 0.14f)), CUT_AT = V(0.03f, 1.00f, 0.0f);
static float cut(v3 p) { return dot(p - CUT_AT, CUT_N) + 0.030f * facets(p, 0.20f, 51) + 0.012f * facets(p, 0.075f, 52) + 0.05f * gn(p * 2.6f, 53); }      // 断口：大体一个斜面，当中几道坎
static float grown(v3 p, on_mite* at = nullptr) {
	on_mite o{0, 0, 9, 1, 0, 0, 0}, q = o;
	float a = smax(mite_d(p, M[0], at ? &o : nullptr), cut(p), 0.006f), b = mite_d(p, M[1], at ? &q : nullptr);
	if (at) { *at = a < b ? o : q; at->i += a < b ? 0 : 20; }
	return smin(a, b, 0.016f);
}
static float bed(v3 p) { return p.y + 0.05f * gn(p * 0.8f, 71); }
static const fallen F[] = {{{0.50f, 0.075f, 0.20f}, {0.17f, 0.105f, 0.12f}, 0.6f, 0.20f, 0.30f, 4, 0.012f}, {{-0.50f, 0.03f, 0.20f}, {0.065f, 0.045f, 0.055f}, -0.4f, 0.10f, -0.20f, 7, 0.008f}, {{0.57f, 0.02f, 0.12f}, {0.050f, 0.035f, 0.045f}, 1.4f, 0.0f, 0.3f, 9, 0.008f}};
// 脚下的结壳：两层，边上断得不齐
static float crust_y(float x, float z) {
	const float a = std::atan2(z, x), r = std::sqrt(x * x + z * z * 1.25f), w = 0.12f * gn(V(std::cos(a) * 1.4f, 0.3f, std::sin(a) * 1.4f), 31) + 0.05f * gn(V(std::cos(a) * 4.0f, 0.3f, std::sin(a) * 4.0f), 32) + 0.03f * facets(V(x, 0, z), 0.16f, 33);
	return -0.030f + 0.030f * step01(0.60f + w, 0.575f + w, r) + 0.024f * step01(0.47f - w, 0.45f - w, r) + 0.010f * gn(V(x * 3.0f, 0.2f, z * 3.0f), 34) - 0.20f * step01(0.60f, 0.75f, r);
}
static float shape(v3 p) {
	float d = smin(grown(p), (p.y - crust_y(p.x + 0.02f, p.z)) * 0.8f, 0.030f);
	if (p.y < 0.2f) {
		for (const fallen& k : F) d = smin(d, fallen_d(p, k), 0.008f);
		d = std::fmin(d, scree(p, 0.030f, 41, [](float x, float z) { float r = std::sqrt(x * x + z * z); return 0.45f * step01(0.40f, 0.48f, r) * step01(0.68f, 0.60f, r); }, [](float x, float z) { return crust_y(x + 0.02f, z); }));
	}
	return d;
}
static const coat& MAIN() { static const coat c("rock_2", 0.40f, 1.05f, 0.0f, 0.7f, 0.2f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_08", 0.12f, 0.60f, 0.0f, 0.3f, 0.4f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return 0.40f; }
extern "C" void prepare() {
	const float c = QUICK ? 0.008f : 0.0052f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.4f);
	redistance(G, 4);
	keep_big(G);
	redistance(G, 3);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float snapped(v3 p) { return step01(0.016f, 0.004f, std::fabs(cut(p))) * step01(0.004f, 0.018f, mite_d(p, M[1])); }
#define SNAPPED
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), 9.90f, 0.05f, 0.8f, 141}};
static const seam SEAM[] = {{9.30f, 0.024f, 0.022f, 171}};
static const float LOW = 0.05f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.35f + 0.5f * sat(flow) + 0.5f * gn(p * V(4.0f, 0.9f, 4.0f), 222)); }
static float polish(v3 p) { return 0.45f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 0.6f;
static const float PITS = 0.1f;
#define FOOT(p) (p.y - crust_y(p.x, p.z))
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
#include "cave_grown.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
