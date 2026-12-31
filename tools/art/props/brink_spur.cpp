// 路沿底下水边上，拾肆：一道挑水的石垛子，从路根斜着往左前头伸出去，尖头冲着上水，把冲路脚的水挑开。一层一层码上来，每往上一层缩一脚；尖头让水啃掉了，上头两层没了，石头散在外头。
// 谁做的：修路的人，后来年年补。怎么坏的：水专啃尖头；芯子里填的碎石露出来，长了草。
// 影子：一个往左前头收成尖的台子，三道斜着的亮棱从右后头一齐奔到尖上，一道比一道矮；尖外头水里还有三四块。
#define NO_EXTRA
#define VERGE_TOP 0.03f
#define VERGE_LEN 4.8f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.85f}}
static const int VAR = 138;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
// 台子：路根上从 A 到 B，尖头在 C
static const float AX = 2.35f, BX = 4.45f, RZ = 1.00f, CX = 0.78f, CZ = 3.02f;
static inline float half_(float a, float b, float c, float d, float x, float z) { const float dx = c - a, dz = d - b, l = std::hypot(dx, dz); return ((x - a) * dz - (z - b) * dx) / l; }      // 顺着线走，右手边是正的
static inline float inside_(float x, float z) { return std::fmin(half_(CX, CZ, BX, RZ, x, z), half_(AX, RZ, CX, CZ, x, z)); }          // 离边多远，里头是正的
static inline float far_(float x, float z) { return sat((z - RZ) / (CZ - RZ)) ; }
static float LAND(float x, float z, float y) {
	const float w = inside_(x, z) + 0.05f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 13801), f = far_(x, z), top = mix(-0.090f, -0.300f, step01(0.12f, 0.58f, f)) - 0.16f * step01(0.66f, 0.92f, f);
	const float core_ = mix(-0.62f, top, step01(-0.06f, 0.26f, w)), skirt = -0.44f - 0.22f * step01(-0.05f, -0.75f, w);
	return std::fmax(y, std::fmax(core_, skirt)) + 0.026f * gn(V(x * 3.2f, 0.5f, z * 3.2f), 13802) + 0.010f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 13803);
}
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.08f
static float BRIGHT(float x, float z) { return step01(0.42f, 0.12f, std::fabs(half_(CX, CZ, BX, RZ, x, z) - 0.16f)); }          // 亮的是右边那道斜棱
static float SPARED(float, float) { return 0.35f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float w = inside_(x, z), f = far_(x, z); m.sod = (0.34f * step01(0.55f, 0.30f, f) - 0.10f) * step01(0.10f, 0.28f, w); m.grit = 0.34f * step01(0.35f, 0.70f, f); m.litter = 0.06f; return m; }
// 顺着一条边码一层：从 a 到 b 走到 upto 为止，往里缩 in，顶多高
static void lay_course(std::vector<block>& q, float ax, float az, float bx, float bz, float upto, float in, float top, float h, int s, float gone) {
	const float dx = bx - ax, dz = bz - az, l = std::hypot(dx, dz), ux = dx / l, uz = dz / l, yaw = std::atan2(uz, ux); const float side = (ux * (1.6f - az) - uz * (2.5f - ax)) < 0 ? 1.0f : -1.0f; float t = 0.02f + 0.10f * rnd1(s, 13811); int i = 0;
	while (t < l * upto) {
		const float L = 0.125f + 0.115f * std::pow(rnd1(s * 23 + i, 13812), 1.2f), m = t + L; const bool off = rnd1(s * 23 + i, 13813) < gone * sat((m / l - 0.35f) * 2.0f); const float d = in + 0.135f + 0.024f * (rnd1(s * 23 + i, 13814) - 0.5f), x = ax + ux * m - side * uz * d * -1.0f, z = az + uz * m + side * ux * d * -1.0f;
		if (!off) q.push_back({V(x, top - h + 0.012f * (rnd1(s * 23 + i, 13815) - 0.5f) - 0.030f * sat(m / l - 0.55f), z), V(L - 0.007f, h - 0.004f, 0.145f + 0.030f * rnd1(s * 23 + i, 13816)), yaw + 0.05f * (rnd1(s * 23 + i, 13817) - 0.5f), 0.05f * (rnd1(s * 23 + i, 13818) - 0.5f), 0.04f * (rnd1(s * 23 + i, 13819) - 0.5f), s * 100 + i, 0.66f, i % 4 == 1 ? 3 : 1 + i % 2, 0, 0.78f + 0.20f * rnd1(s * 23 + i, 13820), 0, 0, i % 3 == 1 ? 0.012f : 0.0f, i % 7 == 3 ? 0.20f : 0.0f});
		t += 2.0f * L + 0.003f + 0.008f * rnd1(s * 23 + i, 13821); i++;
	}
}
static void STONES(std::vector<block>& q) {
	static const float TOP[] = {-0.062f, -0.176f, -0.292f, -0.410f}, UP[] = {0.30f, 0.55f, 0.80f, 1.00f}, UL[] = {0.08f, 0.32f, 0.64f, 0.97f};
	for (int k = 0; k < 4; k++) {
		lay_course(q, BX, RZ, CX, CZ, UP[k], 0.066f * (3 - k), TOP[k], 0.056f, 1390 + k, k < 3 ? 0.35f : 0.10f);          // 右边那条斜边
		lay_course(q, AX, RZ, CX, CZ, UL[k], 0.066f * (3 - k), TOP[k], 0.056f, 1395 + k, k < 3 ? 0.35f : 0.10f);          // 左边那条
	}
	// 尖头上散下来的
	q.push_back({V(0.560f, -0.350f, 3.200f), V(0.190f, 0.090f, 0.130f), -0.55f, 0.14f, -0.18f, 13850, 0.72f, 3, 0, 0.90f, 0, 0, 0.012f, 0.0f});
	q.push_back({V(0.300f, -0.385f, 2.720f), V(0.150f, 0.100f, 0.120f), 0.42f, 0.10f, 0.22f, 13851, 0.76f, 2, 0, 0.82f, 0, 0, 0.0f, 0.0f});
	q.push_back({V(1.320f, -0.400f, 3.320f), V(0.140f, 0.095f, 0.110f), 0.88f, 0.08f, -0.14f, 13852, 0.80f, 3, 0, 0.78f, 0, 0, 0.012f, 0.0f});
	q.push_back({V(2.420f, -0.392f, 2.760f), V(0.175f, 0.095f, 0.120f), -0.30f, 0.16f, 0.16f, 13853, 0.76f, 2, 0, 0.84f, 0, 0, 0.0f, 0.22f});
	crumbs(q, 60, 13860, 0.9f, 4.0f, 1.02f, 3.1f, 0.018f, 0.050f, [](float x, float z) { const float w = inside_(x, z); return w > 0.20f ? 1.0f : w < -0.45f || w > -0.02f ? 0.0f : 0.8f; });
}
#include "verge_skin.hpp"
