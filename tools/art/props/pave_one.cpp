// 平路甲三：前沿差不多就是一整块大石板，两米半长，二十公分厚，从崖上抬下来，搁在这儿就再没动过。后来从三分之二的地方裂了一道，右边那截往下沉了一指。底下只有两头各垫着一块大石头，当中是空的。
// 谁做的：铺路的人，图省事，拿一块顶五块。怎么坏的：只垫了两头，当中空着压了多少年，自己断了；裂口底下崩掉一块，掉在正下方。
// 影子：最省事的一截：一条又长又厚的石板，右边一道歪歪的黑缝，底下全黑，两头各一块垫脚的。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.88f, -1.16f}, {4.04f, 0.15f, 1.74f}};
static const int VAR = 87;
static const slab S[] = {
	{0.02f, 0.73f, -0.11f, 0.98f, 0.150f,  0.003f, -0.006f, -0.004f,  0.00f,  0.02f},
	{3.36f, 3.99f, -0.10f, 1.00f, 0.150f,  0.001f, -0.008f, -0.005f, -0.02f,  0.00f},
	{0.36f, 1.42f, -1.01f, -0.18f, 0.140f,  0.005f,  0.002f,  0.017f,  0.00f, -0.01f},
	{1.47f, 2.29f, -0.99f, -0.19f, 0.132f, -0.003f, -0.012f,  0.002f, -0.01f, -0.00f},
	{2.34f, 3.50f, -0.99f, -0.18f, 0.141f,  0.004f,  0.007f, -0.001f, -0.00f,  0.02f},
	{3.55f, 4.32f, -1.00f, -0.18f, 0.144f, -0.001f,  0.005f,  0.009f,  0.02f,  0.00f},
};
static const int N = 6, FRONT = 2;
static const block BLOCK[] = {
	{V(1.010f, -0.385f, 0.790f), V(0.265f, 0.150f, 0.230f),  0.120f, 0.040f,  0.040f, 9411, 0.78f, 2, 0, 0.70f, 0, 0, 0.012f, 0},              // 两头垫着的大石头
	{V(3.070f, -0.400f, 0.800f), V(0.225f, 0.140f, 0.220f), -0.140f, 0.030f, -0.070f, 9412, 0.80f, 3, 0, 0.66f, 0, 0, 0.012f, 0},
	{V(3.010f, -0.244f, 0.900f), V(0.165f, 0.017f, 0.110f),  0.080f, 0.020f, -0.020f, 9413, 0.76f, 2, 0, 0.72f, 0, 0, 0.004f, 0},              // 右头不够高，又塞了一片薄的
	{V(1.080f, -0.610f, 0.980f), V(0.300f, 0.080f, 0.200f), -0.050f, 0.060f, -0.020f, 9414, 0.84f, 1, 0, 0.58f, 0, 0, 0.012f, 0},
	{V(3.150f, -0.620f, 0.990f), V(0.260f, 0.076f, 0.190f),  0.070f, 0.060f,  0.050f, 9415, 0.84f, 2, 0, 0.56f, 0, 0, 0.012f, 0},
	{V(2.300f, -0.690f, 1.360f), V(0.150f, 0.058f, 0.105f),  0.450f, 0.150f, -0.140f, 9416, 0.54f, 3, 0, 0.86f, 0, 0, 0.010f, 0},              // 裂口底下崩掉的那块
	{V(2.560f, -0.725f, 1.440f), V(0.060f, 0.036f, 0.046f), -0.600f, 0.080f,  0.100f, 9417, 0.84f, 2, 0, 0.74f, 0, 0, 0, 0},
	{V(1.560f, -0.700f, 1.080f), V(0.110f, 0.052f, 0.085f),  0.700f, 0.060f,  0.080f, 9418, 0.86f, 1, 0, 0.50f, 0, 0, 0, 0},
	{V(0.500f, -0.320f, 0.820f), V(0.130f, 0.070f, 0.150f), -0.090f, 0.040f, -0.050f, 9419, 0.86f, 2, 0, 0.54f, 0, 0, 0.012f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
// 裂缝：不直，上头窄、底下宽，快到前沿的地方拐了一下
static inline float crack_(v3 p) { return p.x - 2.440f - 0.17f * (p.z - 0.45f) + 0.20f * (p.y + 0.10f) - 0.065f * gn(V(0.5f, p.y * 4.0f, p.z * 3.1f), 9401) - 0.020f * gn(V(0.5f, p.y * 12.0f, p.z * 11.0f), 9402); }
static float whole_(v3 p) {
	const float rude = std::fmax(std::fmax(0.70f - p.x, p.x - 3.40f), std::fmax(std::fmax(-0.20f - p.z, p.z - 1.14f), std::fmax(-0.32f - p.y, p.y - 0.07f))); if (rude > 0.14f) return rude;
	const float c = crack_(p); v3 q = p; if (c > 0.0f) { q.y += 0.020f - 0.014f * (p.x - 2.44f); q.z -= 0.022f; }                               // 右边那截沉了一指，还往外错了一点
	const v3 w = q + V(gn(q * V(1.7f, 2.0f, 1.7f), 9403), 0.0f, gn(q * V(1.7f, 2.0f, 1.7f), 9404)) * 0.050f;
	const float dish = 0.012f * bell(q.z - 0.14f, 0.28f), top = q.y - 0.003f - 0.011f * gn(V(q.x * 1.5f, 0.5f, q.z * 2.0f), 9405) - 0.0035f * gn(V(q.x * 6.0f, 0.5f, q.z * 7.0f), 9406) + dish;
	const float low = -0.190f - 0.034f * gn(V(q.x * 1.1f, 0.5f, q.z * 1.4f), 9407) - 0.017f * gn(V(q.x * 3.7f, 0.5f, q.z * 3.0f), 9408) + 0.050f * std::fmax(chips(V(q.x, 0.5f, q.z), 0.170f, 9415), 0.0f) * step01(0.60f, 0.95f, q.z) - q.y;
	// 两头不是锯齐的：左头斜着断，右头缺一个角
	const float side = std::fmax(std::fmax(0.775f - w.x + 0.05f * q.z + 0.10f * std::fmax(-q.y - 0.06f, 0.0f), w.x - 3.315f + 0.07f * std::fmax(q.z - 0.5f, 0.0f) + 0.12f * std::fmax(q.y + 0.13f, 0.0f)), -0.135f - w.z);
	const float bed = q.y - 0.020f * (q.x - 2.0f) + 0.104f + 0.016f * gn(V(q.x * 1.6f, 0.5f, 0.5f), 9411);                                     // 石板自己有一道层：上半层比下半层缩进去一点，有的地方齐，有的地方崩了
	const v3 e = V(q.x, 0.8f * q.y, 0.25f * q.z);
	float front = w.z - 1.000f + 0.130f * std::fmax(chips(e, 0.340f, 9409) - 0.05f, 0.0f) + 0.055f * std::fmax(chips(e, 0.150f, 9410), 0.0f) + 0.016f * chips(e, 0.055f, 9416);
	front += 0.022f * step01(-0.003f, 0.003f, bed) * step01(-0.20f, 0.05f, gn(V(q.x * 1.1f, 1.5f, 0.5f), 9412)) + 0.10f * std::fmax(-q.y - 0.150f, 0.0f);
	front += 0.070f * std::fmax(chips(V(q.x, 0.45f * q.y, 0.6f * q.z), 0.120f, 9417) - 0.05f, 0.0f) * step01(-0.075f, -0.010f, q.y);                                                                          // 上沿一口一口磕掉的
	float d = smax(smax(std::fmax(side + 0.010f * facets(q, 0.10f, 9413), front), top, 0.007f), low, 0.011f);
	d = smax(d, 0.0050f + 0.035f * std::fmax(-q.y - 0.06f, 0.0f) - std::fabs(c + 0.004f * gn(p * 40.0f, 9418)), 0.002f);
	const v3 b = V(c + 0.10f, q.y + 0.215f, q.z - 1.010f); d = smax(d, 0.105f - len(b * V(0.62f, 1.0f, 0.75f)) + 0.022f * chips(q, 0.070f, 9414), 0.003f);          // 裂口底下崩掉的一块
	return d;
}
static float dig(v3 p) { return (0.16f + 0.30f * step01(1.22f, 1.44f, p.x + 0.06f * gn(V(p.y * 4.0f, 0.5f, 0.5f), 9421)) * step01(2.90f, 2.70f, p.x + 0.06f * gn(V(p.y * 4.0f, 3.5f, 0.5f), 9422))) * step01(0.48f, 0.74f, p.x) * step01(3.54f, 3.30f, p.x) * step01(-0.80f, -0.64f, p.y); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return whole_(p); }
#define ROCK_BED(p) ((p).y - 0.020f * (p).x)
#define ROCK_LIP(p) (0.0f - (p).y)
#define ROUGH_PITS 0.34f
#define NEW(p) (0.55f * step01(0.17f, 0.10f, len(V(crack_(p) + 0.10f, (p).y + 0.215f, (p).z - 1.010f) * V(0.62f, 1.0f, 0.75f))))
#define BOTTOM(p) ((p).x < 0.55f || (p).x > 3.55f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.62f - 0.060f * ((p).z + 1.1f))
#define PLUG 0.07f
#define GULLY 0.5f
static const inkline INK[] = {{1, 2.47f, 0.030f, -0.02f, -0.24f, 1}, {1, 1.36f, 0.024f, 0.00f, -0.20f, 2}};
#include "pave.hpp"
