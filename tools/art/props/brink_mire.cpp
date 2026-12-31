// 路沿底下水边上，贰拾陆：牛下水的地方。从路沿往水里斜斜踩出来一片烂泥，两边的土没人踩，还高着；当中全是蹄子坑，一个摞一个，坑里灌着水；泥踩软了，摊开来往水里淌出去一大片。
// 谁做的：牛，早晚两趟，踩了几代。怎么坏的：现在没有牛了，泥自己往水里走，坑边慢慢塌圆。
// 影子：两头各一个矮土坎，当中往下豁一口，豁口里高高低低，从路沿一直低到水里；水面上一小块一小块亮。
#define NO_EXTRA
#define VERGE_TOP 0.05f
#define VERGE_LEN 5.4f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.65f}}
static const int VAR = 146;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
static float mid_(float z) { return 2.70f + 0.20f * (z - 1.0f) + 0.16f * gn(V(0.5f, 0.5f, z * 0.9f), 14601); }
static float wide_(float z) { return mix(0.62f, 1.62f, step01(1.0f, 2.9f, z)); }
static float trod(float x, float z) { return step01(1.08f, 0.72f, std::fabs(x - mid_(z)) / wide_(z) + 0.10f * gn(V(x * 2.0f, 0.5f, z * 2.0f), 14602)); }
static float hoof(float x, float z, float* rim) {          // 蹄子坑：前头两瓣，后头圆；朝着水或者朝着路，歪个十来度
	float d = 0; *rim = 0;
	for (int k = 0; k < 2; k++) {
		const float c = k ? 0.270f : 0.350f, gx = x / c + 13.7f * k, gz = z / c + 5.3f * k; const int i0 = (int)std::floor(gx), j0 = (int)std::floor(gz);
		for (int i = i0 - 1; i <= i0 + 1; i++) for (int j = j0 - 1; j <= j0 + 1; j++) {
			const int h = (i + 512) * 1031 + (j + 512) * 57 + k * 7919; if (rnd1(h, 14610) < 0.50f) continue; const float px = (i + 0.12f + 0.76f * rnd1(h, 14611)) * c - 13.7f * k * c, pz = (j + 0.12f + 0.76f * rnd1(h, 14612)) * c - 5.3f * k * c;
			const float t = 1.5708f + 0.9f * (rnd1(h, 14613) - 0.5f) + (rnd1(h, 14614) < 0.4f ? 3.1416f : 0.0f), ex = x - px, ez = z - pz, u = ex * std::cos(t) + ez * std::sin(t), v = -ex * std::sin(t) + ez * std::cos(t), r = 0.074f + 0.040f * rnd1(h, 14615);
			const float split = 0.30f * step01(0.0f, 0.8f, u / r) * step01(0.24f, 0.04f, std::fabs(v / r)), e = std::hypot(u / (1.22f * r), v / (0.86f * r)) + split + 0.20f * gn(V(x * 10.0f, 0.5f, z * 10.0f), 14616);
			d = std::fmax(d, step01(1.06f, 0.60f, e) * (0.50f + 0.50f * rnd1(h, 14617))); *rim = std::fmax(*rim, bell(e - 1.26f, 0.20f) * (0.4f + 0.6f * step01(-0.2f, 0.9f, u / r)));
		}
	}
	return d;
}
static float LAND(float x, float z, float y) {
	const float m = trod(x, z), out = std::fabs(x - mid_(z)) - wide_(z), n = 0.10f * gn(V(x * 1.5f, 0.5f, z * 1.5f), 14603), left = x < mid_(z) ? 1.0f : 0.0f;
	const float ramp = mix(-0.075f, -0.288f, step01(1.02f, 2.50f, z + n)) - 0.20f * step01(2.55f, 3.55f, z + 2.2f * n);          // 踩出来的坡：先陡，到水边差不多平了，淌出去一片
	// 两边没人踩的：面上平平一层草，到边上一道断坎，坎脚下一溜掉下来的土疙瘩，斜着进水
	const float e = mix(0.62f, 1.12f, left) - (z - 0.95f) - 0.60f * sqr(std::fmax(out - mix(0.20f, 0.45f, left), 0.0f)) + 0.17f * gn(V(x * 1.2f, 4.5f, z * 1.2f), 14604) + 0.110f * chips(V(x, 0.3f, z), 0.26f, 14608) + 0.022f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 14609);
	const float bank = -0.058f - 0.030f * step01(0.32f, 0.0f, e) + 0.024f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 14618) - 0.118f * step01(0.014f, -0.034f, e) - 0.40f * std::fmax(-e - 0.03f, 0.0f) + step01(0.0f, -0.08f, e) * (0.050f * std::fmax(gn(V(x * 6.5f, 0.5f, z * 6.5f), 14619), -0.15f) + 0.030f * chips(V(x, 0.7f, z), 0.10f, 14621));
	float r; const float h = hoof(x, z, &r); float l = mix(std::fmax(bank, -0.62f), ramp, m); l += m * step01(1.0f, 1.25f, z) * (0.030f * r - 0.060f * h + 0.040f * gn(V(x * 2.6f, 0.5f, z * 1.7f), 14605)) * step01(-0.52f, -0.34f, ramp);
	return std::fmax(y, l) + 0.012f * gn(V(x * 2.7f, 0.5f, z * 2.7f), 14606) + 0.006f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 14607);
}
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.44f, 0.14f, std::fabs((z - 1.75f) - 0.28f * (x - 2.6f))); }
static float SPARED(float, float) { return 0.4f; }
static mixes TILT(float x, float z) { mixes q{0, 0, 0}; const float m = trod(x, z); q.sod = mix(0.42f, -0.9f, m); q.grit = -0.15f; q.litter = 0.08f; q.bar = 0.60f * m; return q; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(1.900f, -0.140f, 1.240f), V(0.170f, 0.105f, 0.120f), 0.40f, 0.10f, -0.08f, 14620, 0.76f, 3, 0, 0.84f, 0, 0, 0.012f, 0.0f});          // 牛踩翻的一块路基石，陷在泥里
	crumbs(q, 24, 14630, 0.4f, 5.0f, 1.05f, 2.6f, 0.014f, 0.034f, [](float x, float z) { return 1.0f - 0.7f * trod(x, z); });
}
#include "verge_skin.hpp"
