// 路沿底下水边上，柒：路脚的石墙整片滑下去了。墙脚让水掏空，一片墙皮滑出去半身长，脚蹬在水里，头还靠着路根；石头一层一层还码在原来的地方，当中顺着砖缝似的石缝裂开，右边那一截沉得更深。
// 谁做的：修路的人垒的墙，外头一层大的，里头填的碎石。怎么坏的：填的碎石漏光了，墙皮后头是空的；缺了三块，掉在脚下，一块已经叫水没过去了。
// 影子：一片斜着的石头坡，一道一道横缝，右头矮下去一截；跟别的几件（散的、横的、一级一级的）都不一样。
#define VERGE_TOP 0.02f
#define VERGE_LEN 4.2f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 2.95f}}
static const int VAR = 109;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
static float LAND(float x, float z, float y) {
	const float u = x + 0.12f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 11101), v = z + 0.08f * gn(V(x * 2.0f, 4.5f, z * 2.0f), 11102), a = std::hypot((u - 1.95f) / 1.75f, (v - 0.95f) / 0.50f);
	return std::fmax(y, mix(-0.205f, -0.66f, step01(0.40f, 1.35f, a))) + 0.022f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 11103) + 0.008f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 11104);
}
static const float STONE_LIT = 0.66f;
#define STONE_DIM 0.46f
#define STONE_LEAN 0.06f
static float BRIGHT(float x, float z) { return step01(0.50f, 0.18f, std::fabs((z - 1.62f) - 0.36f * (x - 2.0f))); }
static float SPARED(float, float) { return 0.6f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = -0.1f; m.grit = 0.34f * step01(0.16f, 0.02f, y); m.litter = 0.24f * bell(y - 0.035f, 0.020f) - 0.10f; return m; }
// 一片墙：左右 u、从墙头往墙脚 v、离墙面 n。th 躺下去多少（0 = 平躺），tip 右头往下沉多少
struct pane { v3 at; float yaw, th, tip; };
static const pane LEFT = {{0.0f, 0.0f, 0.0f}, 0.05f, 0.62f, -0.045f}, RIGHT = {{0.02f, -0.105f, 0.105f}, -0.10f, 0.47f, -0.130f};
static void STONES(std::vector<block>& q) {
	static const float H[] = {0.092f, 0.078f, 0.104f, 0.086f, 0.098f}; float v = 0.0f; int id = 11110;                      // 一层一层有厚有薄
	for (int k = 0; k < 5; k++) {
		v += H[k]; float u = -1.62f + 0.24f * rnd1(k, 11111) + 0.10f * k; int i = 0;
		while (u < 1.62f - 0.13f * k) {
			const float L = 0.105f + 0.135f * std::pow(rnd1(k * 17 + i, 11112), 1.1f), mid = u + L; const bool gone = (k == 1 && i == 4) || (k == 2 && i == 7) || (k == 0 && i >= 9) || (k == 3 && i == 1);
			const float crack = 0.52f + 0.10f * (k & 1 ? 1.0f : -1.0f) + 0.05f * k; const pane& P = mid > crack ? RIGHT : LEFT; const float c = std::cos(P.th), s = std::sin(P.th), up = 0.014f * (rnd1(k * 17 + i, 11113) - 0.35f) + (k == 1 && i == 6 ? 0.030f : 0.0f);
			// 墙头在路根上，往镜头这边、往下滑
			const float lx = mid + P.at.x, ly = -0.075f - v * s + up * c + P.tip * (mid - (mid > crack ? crack : -1.6f)) + P.at.y, lz = 1.150f + v * c + up * s + P.at.z + 0.10f * std::sin(P.yaw) * mid;
			if (!gone) q.push_back({V(2.02f + lx, ly, lz), V(L - 0.0065f, 0.092f + 0.016f * rnd1(k * 17 + i, 11114), H[k] - 0.0060f), -P.yaw + 0.03f * (rnd1(k * 17 + i, 11115) - 0.5f), P.th + 0.06f * (rnd1(k * 17 + i, 11116) - 0.5f), std::atan(P.tip) + 0.03f * (rnd1(k * 17 + i, 11117) - 0.5f), id, 0.70f + 0.25f * rnd1(id, 11118), 1 + i % 3, 0, 0.78f + 0.20f * rnd1(id, 11119), 0, 0, i % 3 == 1 ? 0.012f : 0.0f, id % 6 == 2 ? 0.20f : 0.0f});
			id++; i++; u += 2.0f * L + (std::fabs(mid + L - crack) < 0.10f ? 0.045f : 0.004f + 0.008f * rnd1(i, 11120));
		}
		v += H[k];
	}
	// 掉下来的三块：一块翻着，一块竖着靠，一块只露个角
	q.push_back({V(0.480f, -0.395f, 1.980f), V(0.170f, 0.150f, 0.105f), 0.42f, 0.10f, 0.10f, 11160, 0.78f, 3, 0, 0.90f, 0, 0, 0.012f, 0.0f});
	q.push_back({V(1.420f, -0.430f, 2.320f), V(0.190f, 0.150f, 0.110f), -0.30f, 0.12f, -0.20f, 11161, 0.80f, 3, 0, 0.84f, 0, 0, 0.0f, 0.22f});
	q.push_back({V(3.660f, -0.440f, 1.900f), V(0.150f, 0.150f, 0.100f), 0.80f, 0.08f, 0.08f, 11162, 0.80f, 2, 0, 0.80f, 0, 0, 0.012f, 0.0f});
	for (int i = 0; i < 26; i++) { const float x = 0.35f + 3.5f * rnd1(i, 11130), z = 1.02f + 0.30f * rnd1(i, 11131), r = 0.016f + 0.036f * std::pow(rnd1(i, 11132), 2.0f); drop_stone(q, x, z, V(r * 1.4f, r * 0.8f, r), 6.28f * rnd1(i, 11133), 0.4f * (rnd1(i, 11134) - 0.5f), 0.4f * (rnd1(i, 11135) - 0.5f), 11170 + i, 0.30f, 0.6f + 0.35f * rnd1(i, 11136), 1.0f, 1, 0); }          // 墙后头漏出来的碎石
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"
