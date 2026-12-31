// 路沿底下水边上，拾伍：拦鱼的一溜石头，从路根斜着往右前头伸出去，一块挨一块，刚露出水面；三分之二的地方留了一个口子，从前下篓子的，如今口子边上两块让水推倒了，滚在外头。
// 谁做的：在这儿捞鱼的人。怎么坏的：没人管了，水一年推走一块。
// 影子：水面上一串黑点子，斜着往外走，断一截，又接两块；它底下倒映着同样一串，路沿那条横线到这儿给斜着划开了。
#define NO_EXTRA
#define VERGE_TOP 0.00f
#define VERGE_LEN 5.6f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 4.05f}}
static const int VAR = 139;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
static const trail LINE({V(0.52f, 0, 1.12f), V(1.30f, 0, 1.62f), V(2.20f, 0, 1.98f), V(3.10f, 0, 2.44f), V(4.10f, 0, 3.08f), V(5.00f, 0, 3.42f)});
static float LAND(float x, float z, float y) {
	float s; const float a = std::fabs(LINE.at(x, z, &s)) + 0.07f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 13901), h = mix(-0.392f, -0.64f, step01(0.10f, 0.62f, a)) - 0.12f * bell(s - 3.62f, 0.34f);
	return std::fmax(y, h) + 0.020f * gn(V(x * 2.8f, 0.5f, z * 2.8f), 13902) + 0.008f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 13903);
}
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.42f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.45f, 0.20f, std::fabs(LINE.at(x, z))); }
static float SPARED(float, float) { return 0.4f; }
static mixes TILT(float, float) { mixes m{0, 0, 0}; m.sod = -0.6f; m.grit = 0.46f; m.litter = -0.10f; return m; }
static void STONES(std::vector<block>& q) {
	// 顺着线：走到几米、横着偏多少、半长半高半厚、比水面高多少、转多少
	struct one { float s, o, a, b, c, up, yaw, pitch, roll, tone; int broken; }; static const one S[] = {
		{0.10f,  0.02f, 0.200f, 0.135f, 0.150f, 0.110f,  0.10f,  0.10f, -0.10f, 0.90f, 2}, {0.47f, -0.05f, 0.150f, 0.120f, 0.125f, 0.070f, -0.35f,  0.06f,  0.12f, 0.80f, 3}, {0.76f,  0.05f, 0.125f, 0.125f, 0.115f, 0.090f,  0.50f,  0.12f, -0.14f, 0.86f, 2},
		{1.06f, -0.02f, 0.175f, 0.130f, 0.130f, 0.062f,  0.08f,  0.08f,  0.08f, 0.94f, 3}, {1.40f,  0.07f, 0.135f, 0.115f, 0.110f, 0.050f, -0.60f,  0.10f, -0.08f, 0.78f, 1}, {1.68f, -0.03f, 0.150f, 0.140f, 0.135f, 0.098f,  0.30f,  0.14f,  0.16f, 0.88f, 3},
		{2.02f,  0.03f, 0.185f, 0.120f, 0.125f, 0.045f, -0.12f,  0.06f, -0.12f, 0.82f, 2}, {2.38f, -0.06f, 0.140f, 0.125f, 0.120f, 0.074f,  0.70f,  0.10f,  0.06f, 0.92f, 2}, {2.67f,  0.02f, 0.120f, 0.115f, 0.100f, 0.036f, -0.40f,  0.08f, -0.16f, 0.76f, 3}, {2.97f, -0.01f, 0.170f, 0.140f, 0.140f, 0.084f,  0.16f,  0.12f, -0.06f, 0.90f, 2},
		{4.08f,  0.03f, 0.165f, 0.135f, 0.135f, 0.076f, -0.20f,  0.10f,  0.12f, 0.86f, 3}, {4.44f, -0.04f, 0.130f, 0.120f, 0.110f, 0.040f,  0.55f,  0.08f, -0.10f, 0.78f, 2}, {4.90f,  0.05f, 0.110f, 0.105f, 0.095f, 0.016f,  0.10f,  0.06f,  0.10f, 0.74f, 1},
	};
	int id = 13910; for (const one& s : S) { const v3 c = LINE.pos(s.s); const float w = LINE.yaw(s.s); q.push_back({V(c.x + s.o * std::sin(w), SEA + s.up - s.b, c.z - s.o * std::cos(w)), V(s.a, s.b, s.c), w + s.yaw, s.pitch, s.roll, id, 0.86f, s.broken, 0, s.tone, 0, 0, id % 3 == 0 ? 0.012f : 0.0f, id % 6 == 4 ? 0.20f : 0.0f}); id++; }
	// 口子边上让水推倒的两块，滚在外头（往镜头这边）
	q.push_back({V(3.420f, -0.402f, 3.220f), V(0.180f, 0.125f, 0.130f), -0.50f, 0.20f, -0.22f, 13930, 0.86f, 3, 0, 0.84f, 0, 0, 0.012f, 0.0f});
	q.push_back({V(3.900f, -0.420f, 3.660f), V(0.120f, 0.115f, 0.105f), 0.62f, 0.10f, 0.14f, 13931, 0.88f, 2, 0, 0.76f, 0, 0, 0.0f, 0.0f});
	crumbs(q, 44, 13980, 0.4f, 5.3f, 1.05f, 3.9f, 0.046f, 0.052f, [](float x, float z) { const float a = std::fabs(LINE.at(x, z)); return a > 0.40f ? 0.0f : mix(1.0f, 0.7f, step01(0.18f, 0.40f, a)); });          // 大石头底下垫的乱石：平时在水底下，水低一拃的地方露出来，不然石头一块一块像摆在桌上
	crumbs(q, 46, 13940, 0.4f, 5.2f, 1.05f, 3.7f, 0.024f, 0.060f, [](float x, float z) { const float a = std::fabs(LINE.at(x, z)); return a > 0.42f ? 0.0f : 1.1f; });
}
#include "verge_skin.hpp"
