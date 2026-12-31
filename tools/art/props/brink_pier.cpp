// 路沿底下水边上，贰拾捌：从前这儿有一座桥，往路外头去的。桥没了，剩两头的脚：贴着路根三块方正的桥台石，当中那块还留着搁梁的两道浅槽；隔着一米多水，立着一个桥墩的底脚，朝上水的那头削成个尖，好把水劈开。
// 谁做的：石匠，活很细，石头跟石头中间不用灰。怎么坏的：墩子的上半截让人搬去砌了别的，只搬到水面为止；底脚往右前头沉了。上水的尖上挂着几根冲下来的枯枝。
// 影子：路根上一块平台，水里一条矮矮的船；中间一道亮水。船头朝左，船头上横着两三根细枝。
#define VERGE_TOP 0.05f
#define VERGE_LEN 5.6f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 4.15f}}
static const int VAR = 149;
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
static float LAND(float x, float z, float y) { return std::fmax(y, mix(-0.420f, -0.64f, step01(0.30f, 1.15f, std::hypot((x - 2.45f) / 1.70f, (z - 0.92f) / 0.85f) + 0.16f * gn(V(x * 1.9f, 0.5f, z * 1.9f), 14901)))) + 0.022f * gn(V(x * 2.7f, 0.5f, z * 2.7f), 14902) + 0.008f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 14903); }
// 上水冲下来的枝子横在船头上，两头让水往后带，贴着墩子的脸往右拖。别从船头往左岔出去：一根一根支棱着像虾须、像腿
static const v3 B1[] = {V(1.440f, -0.150f, 2.860f), V(1.325f, -0.215f, 3.100f), V(1.360f, -0.255f, 3.420f), V(1.700f, -0.285f, 3.700f), V(2.180f, -0.318f, 3.800f)}, B2[] = {V(1.180f, -0.330f, 3.100f), V(1.320f, -0.262f, 3.310f), V(1.560f, -0.198f, 3.570f), V(1.960f, -0.215f, 3.750f)};
static const v3 B3[] = {V(1.360f, -0.255f, 3.420f), V(1.460f, -0.190f, 3.500f), V(1.620f, -0.120f, 3.520f), V(1.740f, -0.105f, 3.470f)}, B4[] = {V(1.060f, -0.345f, 3.360f), V(1.300f, -0.305f, 3.450f), V(1.620f, -0.312f, 3.740f), V(1.900f, -0.345f, 3.920f)};
static const strand TWIG[] = {{B1, 5, 0.0230f, 0.0110f, 11, 1}, {B2, 4, 0.0170f, 0.0080f, 11, 2}, {B3, 4, 0.0120f, 0.0070f, 11, 3}, {B4, 4, 0.0150f, 0.0080f, 11, 4}};
static const bool STRUNG = (string_up(TWIG, 4, 0.5f), true);
static const float STONE_LIT = 0.60f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.46f, 0.16f, std::fabs((z - 2.25f) - 0.85f * (x - 2.5f))); }
static float SPARED(float, float) { return 0.5f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = 0.10f * step01(0.05f, 0.09f, y) - 0.15f; m.grit = 0.25f; m.litter = 0.05f; return m; }
static void STONES(std::vector<block>& q) {
	// 桥台：三块，右边那块往下错了一截
	q.push_back({V(1.640f, -0.232f, 1.200f), V(0.300f, 0.112f, 0.235f),  0.020f, 0.012f,  0.010f, 14910, 0.44f, 3, 0, 1.00f, 0.006f, 0, 0.012f, 0.0f});
	q.push_back({V(2.290f, -0.220f, 1.215f), V(0.335f, 0.112f, 0.250f), -0.015f, 0.016f, -0.012f, 14911, 0.42f, 2, 0, 1.04f, 0.006f, 0, 0.012f, 0.0f});
	q.push_back({V(2.955f, -0.262f, 1.235f), V(0.310f, 0.112f, 0.245f),  0.060f, 0.055f, -0.050f, 14912, 0.48f, 4, 0, 0.92f, 0.006f, 0, 0.012f, 0.32f});
	q.push_back({V(2.080f, -0.455f, 1.280f), V(0.620f, 0.112f, 0.280f),  0.030f, 0.0f,    0.010f, 14913, 0.50f, 3, 0, 0.86f, 0.004f, 0, 0.012f, 0.0f}); q.push_back({V(3.020f, -0.480f, 1.300f), V(0.300f, 0.112f, 0.270f), -0.050f, 0.03f, -0.030f, 14914, 0.50f, 3, 0, 0.84f, 0.004f, 0, 0.012f, 0.0f});
	// 桥墩的底脚：船头一块（转四十五度，一半压在后头那块底下），身子两块，尾巴一块；整个往右前头沉
	q.push_back({V(1.720f, -0.324f, 3.290f), V(0.262f, 0.110f, 0.262f),  0.800f, 0.020f, -0.030f, 14920, 0.46f, 3, 0, 1.00f, 0.006f, 0, 0.012f, 0.0f});
	q.push_back({V(2.260f, -0.314f, 3.300f), V(0.330f, 0.114f, 0.345f),  0.035f, 0.030f, -0.030f, 14921, 0.42f, 2, 0, 1.04f, 0.006f, 0, 0.012f, 0.0f});
	q.push_back({V(2.940f, -0.344f, 3.330f), V(0.330f, 0.112f, 0.335f),  0.020f, 0.040f, -0.045f, 14922, 0.46f, 4, 0, 0.94f, 0.006f, 0, 0.012f, 0.26f});
	q.push_back({V(3.560f, -0.388f, 3.365f), V(0.270f, 0.108f, 0.300f), -0.060f, 0.070f, -0.080f, 14923, 0.52f, 4, 0, 0.88f, 0.006f, 0, 0.012f, 0.0f});
	q.push_back({V(2.600f, -0.548f, 3.340f), V(1.050f, 0.110f, 0.420f),  0.020f, 0.030f, -0.040f, 14924, 0.50f, 3, 0, 0.80f, 0.004f, 0, 0.012f, 0.30f});
	q.push_back({V(4.280f, -0.440f, 2.560f), V(0.190f, 0.110f, 0.140f),  0.600f, 0.140f,  0.160f, 14925, 0.60f, 3, 0, 0.84f, 0, 0, 0.012f, 0.0f});          // 没搬走的一块
	crumbs(q, 30, 14930, 0.8f, 4.0f, 1.05f, 2.1f, 0.014f, 0.036f, [](float x, float z) { return set_on(x, z) > -0.52f ? 1.0f : 0.0f; });
}
#define STONE_WALK(id) ((id) < 3)
static float extra(v3 p, int* k) { *k = 11; return cords(p).d; }
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.06f, 0.055f, 0.05f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "verge_skin.hpp"
