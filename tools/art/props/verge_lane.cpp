// 路前头的地，第三十件：两道矮墙夹着的牛道。从路边一个豁口出来，越往人这边越宽；墙是捡来的石头干垒的，塌得高高低低，左边那道倒了一大截；当中的泥让牛踩得稀烂，汪着几片水。
// 谁做的：种地的人，怕牛出去踩田，两边拦着。怎么坏的：牛蹭的，树根拱的，一块一块往道里滚。
// 影子：两道断断续续的黑石头，从右后头一点岔开，像张开的口子朝着人；当中一溜碎碎的亮，把眼睛往路上引。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 133;
#define VERGE_TOP -0.24f
#define NO_EXTRA
#include "verge.hpp"
#include "verge_bits.hpp"
static const trail A = {{4.75f, 0, 1.95f}, {4.40f, 0, 2.90f}, {3.75f, 0, 4.10f}, {3.10f, 0, 5.40f}, {2.25f, 0, 6.80f}, {1.65f, 0, 8.40f}, {0.85f, 0, 10.20f}};          // 左边那道
static const trail B = {{6.15f, 0, 1.95f}, {6.10f, 0, 3.05f}, {5.85f, 0, 4.30f}, {5.90f, 0, 5.70f}, {5.60f, 0, 7.10f}, {5.75f, 0, 8.60f}, {5.60f, 0, 10.20f}};          // 右边那道
static inline float gone_(float s) { return step01(3.35f, 3.75f, s) * step01(5.55f, 5.10f, s); }          // 左边倒了的那一截
struct lane { float a, b, sa, sb, in; };
static lane at_lane(float x, float z) {
	lane q; const float wx = x + 0.07f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 13801); q.a = A.at(wx, z, &q.sa); q.b = B.at(wx, z, &q.sb); q.b = -q.b;          // a：正的 = 往道里走；b：正的 = 往道里走
	q.in = step01(-0.05f, 0.25f, q.a) * step01(-0.05f, 0.25f, q.b); return q;
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z); const lane q = at_lane(x, z);
	y += far * (swell(x, z, 13802) + 0.095f * tuft(x, z, 13810)) * (1.0f - q.in) + far * 0.055f * (bell(q.a + 0.22f, 0.26f) + bell(q.b + 0.22f, 0.26f)) * step01(0.0f, 0.6f, q.sa);
	cell c = worley(V(x * 3.0f + 0.7f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 13803), 0.5f, z * 2.7f + 0.5f * gn(V(x * 1.6f, 4.5f, z * 1.6f), 13803)), 13804); const float hoof = step01(0.42f, 0.16f, c.f1) * (rnd(c.id) < 0.45f ? 1.0f : 0.0f), pool = step01(0.0f, 0.34f, gn(V(x * 0.95f, 0.5f, z * 0.62f), 13805) + 0.3f * gn(V(x * 2.4f, 0.5f, z * 2.0f), 13806));
	y = mix(y, lie(z) - 0.050f - 0.055f * pool - 0.034f * hoof + 0.020f * gn(V(x * 3.4f, 0.5f, z * 3.0f), 13807) + 0.040f * step01(0.55f, 0.15f, std::fmin(q.a, q.b)), far * q.in);
	return y;
}
static float WATER(float x, float z) { const lane q = at_lane(x, z); return q.in > 0.6f && z > 2.0f ? lie(z) - 0.082f : -9.0f; }
static const float STONE_LIT = 0.74f;
#define STONE_DIM 0.56f
#define STONE_LEAN 0.12f
static float BRIGHT(float x, float z) { const lane q = at_lane(x, z); return std::fmax(q.in * step01(1.7f, 2.5f, z) * step01(9.6f, 8.0f, z), 0.7f * std::fmax(bell(q.a, 0.22f) * (1.0f - gone_(q.sa)), bell(q.b, 0.22f))); }
static float SPARED(float x, float z) { const lane q = at_lane(x, z); return mix(0.6f, 0.2f, tuft(x, z, 13810)) * (1.0f - q.in); }
static mixes TILT(float x, float z) {
	const lane q = at_lane(x, z); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.34f * (1.0f - q.in) - 0.85f * q.in - 0.25f * step01(2.0f, 1.5f, z); m.grit = 0.06f * q.in - 0.12f; m.litter = 0.10f * q.in - 0.03f; m.bar = 0.2f * q.in;
	return m;
}
static void STONES(std::vector<block>& q) {
	int id = 13830;
	// 干垒的墙：底下一层长的横着放，上头一层有一块没一块；d = 道里在线的哪一边
	auto wall = [&](const trail& T, float d, int s0, float keep, bool left) {
		float s = 0.12f;
		for (int i = 0; i < 44 && s < T.end() - 0.35f; i++) {
			const float L = 0.12f + 0.15f * std::pow(rnd1(i, s0), 1.2f); s += L; if (left && gone_(s) > 0.4f) { s += L; continue; }
			const v3 c = T.pos(s); const float w = T.yaw(s), o = 0.07f * (rnd1(i, s0 + 1) - 0.5f), x = c.x + o * std::sin(w), z = c.z - o * std::cos(w), h = 0.075f + 0.040f * rnd1(i, s0 + 2), g = lie(z) - 0.015f; if (z < 1.75f || x < 0.4f || x > 7.6f) { s += L; continue; }
			q.push_back({V(x, g + h * 0.45f, z), V(L * 0.97f, h, 0.130f + 0.05f * rnd1(i, s0 + 3)), w + 0.16f * (rnd1(i, s0 + 4) - 0.5f), 0.12f * (rnd1(i, s0 + 5) - 0.5f), 0.12f * (rnd1(i, s0 + 6) - 0.5f), id++, 0.78f + 0.2f * rnd1(i, s0 + 7), 1 + i % 3, 0, 0.72f + 0.22f * rnd1(i, s0 + 8), 0, 0, i % 3 ? 0.014f : 0.0f, i % 7 == 3 ? 0.30f : 0.0f});
			if (rnd1(i, s0 + 9) < keep) { const float L2 = L * (0.66f + 0.5f * rnd1(i, s0 + 10)), h2 = 0.050f + 0.036f * rnd1(i, s0 + 11), o2 = o + 0.05f * (rnd1(i, s0 + 12) - 0.5f); q.push_back({V(c.x + o2 * std::sin(w), g + h * 1.42f + h2 * 0.84f, c.z - o2 * std::cos(w)), V(L2, h2, 0.112f), w + 0.30f * (rnd1(i, s0 + 13) - 0.5f), 0.14f * (rnd1(i, s0 + 14) - 0.5f), 0.18f * (rnd1(i, s0 + 15) - 0.5f), id++, 0.80f, 1 + (i + 1) % 3, 0, 0.78f + 0.2f * rnd1(i, s0 + 16), 0, 0, i % 2 ? 0.012f : 0.0f, 0}); }
			s += L;
		}
		(void)d;
	};
	wall(A, -1, 13840, 0.46f, true); wall(B, 1, 13870, 0.56f, false);
	// 滚到道里的
	for (int i = 0; i < 24; i++) { const bool k = i < 15; const trail& T = k ? A : B; const float a = k && i < 11 ? 3.5f + 1.8f * rnd1(i, 13900) : 0.5f + 7.2f * rnd1(i, 13900), w = T.yaw(a), o = (k ? 1.0f : -1.0f) * (0.22f + 0.85f * std::pow(rnd1(i, 13901), 1.5f)), r = 0.050f + 0.080f * std::pow(rnd1(i, 13902), 1.3f); const v3 c = T.pos(a); const float x = c.x + o * std::sin(w), z = c.z - o * std::cos(w); if (x < 0.45f || x > 7.5f || z < 1.8f || z > 10.0f) continue; drop_stone(q, x, z, V(r * (1.15f + 0.6f * rnd1(i, 13903)), r * (0.55f + 0.3f * rnd1(i, 13904)), r), 6.28f * rnd1(i, 13905), 0.4f * (rnd1(i, 13906) - 0.5f), 0.5f * (rnd1(i, 13907) - 0.5f), id++, 0.32f, 0.70f + 0.25f * rnd1(i, 13908), 0.95f, 1 + i % 3, i % 2 ? 0.012f : 0.0f); }
	scatter(q, 28, 13920, [](float x, float z) { const lane d = at_lane(x, z); return d.in > 0.5f ? 0.55f : 1.0f; });
}
#include "verge_skin.hpp"
