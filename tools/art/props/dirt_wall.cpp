// 泥路拾伍：朝镜头那一沿拿扁石头斜着插了三层，一层往左歪，一层往右歪，一层压一层，是老法子，不用灰，自己咬得住。右边底下两层散了，土从豁口淌出来，散了的石头躺了一地。
// 谁做的：开荒的人，石头是从地里翻出来的，扁的插坡，圆的扔沟里。怎么坏的：最底下一层让水掏了，上头两层跟着往下坐。
// 影子：路沿底下三层一正一反的斜道道，像鱼刺，右边断开一块黑，底下撒着几片。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.7f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.14f, 1.80f}};
static const int VAR = 81;
static inline float gone_(float x, float y) { return std::hypot((x - 2.760f - 0.25f * (y + 0.5f)) / 0.330f, (y + 0.560f) / 0.185f); }          // 散了的那块
#define MUD_BITE(p, y) (step01(0.44f, 0.72f, (p).x) * step01(3.56f, 3.28f, (p).x) * (0.055f + 0.10f * step01(-0.50f, -0.70f, y) - 0.17f * step01(1.05f, 0.60f, gone_((p).x, y))))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.30f, -0.020f, -0.02f, 0.140f}, {0.56f, 0.014f, 0.05f, 0.050f}, {1.42f, -0.012f, 0.04f, 0.060f}, {1.90f, 0.020f, 0.05f, 0.050f}, {2.60f, 0.036f, 0.05f, 0.060f}, {3.02f, -0.010f, 0.04f, 0.055f}, {3.46f, -0.026f, -0.02f, 0.150f}, {3.80f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static std::vector<block> make() {
	std::vector<block> q; int id = 8800;
	static const float Y[3] = {-0.215f, -0.395f, -0.570f}, A[3] = {0.86f, -0.80f, 0.90f}, F[3] = {1.010f, 1.065f, 1.140f};
	for (int r = 2; r >= 0; r--) {                                     // 斜着插的三层
		float x = 0.62f + 0.05f * r; const float end = 3.42f - 0.04f * r;
		for (int k = 0; k < 60 && x < end; k++) {
			const int g = r * 64 + k; const float t = 0.046f + 0.042f * std::pow(rnd1(g, 8801), 1.4f), a = A[r] + 0.16f * (rnd1(g, 8802) - 0.5f), l = 0.118f + 0.030f * rnd1(g, 8803), cx = x; x += t / std::sin(std::fabs(a)) * 0.98f;
			if (gone_(cx, Y[r]) < 1.0f + 0.12f * (rnd1(g, 8804) - 0.5f)) continue;
			const bool slack = gone_(cx, Y[r]) < 1.35f;                  // 豁口边上的松了，再歪一点
			q.push_back({V(cx, Y[r] + 0.012f * (rnd1(g, 8805) - 0.5f) - (slack ? 0.012f : 0.0f), F[r] - 0.120f + 0.050f * (rnd1(g, 8806) - 0.5f) + (rnd1(g, 8807) < 0.10f ? 0.035f : 0.0f)), V(l, 0.5f * t - 0.0015f, 0.120f), 0.14f * (rnd1(g, 8808) - 0.5f), 0.05f * rnd1(g, 8809), a + (slack ? 0.10f * (rnd1(g, 8810) - 0.2f) * (A[r] > 0 ? -1.0f : 1.0f) : 0.0f), id++, 0.58f + 0.26f * rnd1(g, 8811), 1 + int(2.4f * rnd1(g, 8812)), 0, 0.56f + 0.36f * rnd1(g, 8813), 0, 0, 0.006f, 0});
		}
	}
	float x = 0.52f;                                                   // 顶上压着一溜平的
	for (int k = 0; k < 14 && x < 3.46f; k++) { const int g = 200 + k; const float w = 0.16f + 0.26f * rnd1(g, 8814), cx = x + 0.5f * w; x += w + 0.010f; if (k == 7) continue; q.push_back({V(cx, -0.098f - 0.010f * rnd1(g, 8815), 0.965f - 0.120f + 0.035f * (rnd1(g, 8816) - 0.5f)), V(0.5f * w, 0.023f + 0.010f * rnd1(g, 8817), 0.125f), 0.12f * (rnd1(g, 8818) - 0.5f), 0.05f + 0.03f * rnd1(g, 8819), 0.05f * (rnd1(g, 8820) - 0.5f), id++, 0.60f + 0.2f * rnd1(g, 8821), 1 + int(2.4f * rnd1(g, 8822)), 0, 0.76f + 0.26f * rnd1(g, 8823), 0, 0, 0.005f, 0}); }
	static const float D[9][8] = {{2.560f, -0.655f, 1.440f, 0.130f, 0.030f, 0.100f, 0.30f, -0.20f}, {2.860f, -0.640f, 1.420f, 0.115f, 0.026f, 0.095f, -0.50f, 0.24f}, {3.100f, -0.680f, 1.520f, 0.125f, 0.028f, 0.090f, 0.90f, -0.08f}, {2.700f, -0.695f, 1.600f, 0.110f, 0.025f, 0.085f, 0.10f, 0.12f}, {2.380f, -0.690f, 1.540f, 0.080f, 0.024f, 0.065f, -0.80f, -0.10f},
		{2.960f, -0.560f, 1.300f, 0.120f, 0.027f, 0.095f, 0.20f, -0.42f}, {2.660f, -0.540f, 1.260f, 0.115f, 0.028f, 0.090f, -0.20f, 0.36f}, {3.300f, -0.705f, 1.420f, 0.070f, 0.024f, 0.055f, 0.50f, 0.06f}, {2.180f, -0.710f, 1.480f, 0.060f, 0.026f, 0.050f, -0.30f, 0.05f}};
	for (int i = 0; i < 9; i++) q.push_back({V(D[i][0], D[i][1], D[i][2]), V(D[i][3], D[i][4], D[i][5]), D[i][6], 0.14f + 0.08f * rnd1(i, 8831), D[i][7], id++, 0.62f + 0.2f * rnd1(i, 8832), 2 + i % 2, 0, 0.74f + 0.26f * rnd1(i, 8833), 0, 0, 0.006f, 0});                   // 散下来的
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "mudroad.hpp"
