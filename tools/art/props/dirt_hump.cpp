// 泥路拾捌：路翻过一道低低的坎。左边陡，两三步就上去了，右边长长地缓着下。坎里头是一块搬不走的大石头，朝镜头这面整个露出来了，一道斜缝裂到底。
// 车辙走到坎跟前就没了：坎顶上的泥早让车轮和脚蹭光，石头自己露出来，一层一层的石棱磨得圆圆的。
// 谁做的：没人挖得动它，路就从上头过去了，走的人多，顶上踩低了一尺。怎么坏的：雨顺着左边那个陡坡往下冲，冲出两道沟；大石头裂成两半，右边那半往外滑了一掌，底下空了。
// 影子：平平的路沿像浪头一样拱起来，左陡右缓，浪头顶上不是泥，是几道高矮不一的石棱；浪肚子里一大块有棱有角的黑石头，一道斜缝。
#define TAME
#define HUMP(x) (0.372f * smooth_(sat(((x) - 0.34f) / 0.98f)) * smooth_(sat((3.90f - (x)) / 2.90f)))
static inline float smooth_(float t) { return t * t * (3.0f - 2.0f * t); }
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 1.2f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.76f, -1.16f}, {4.04f, 0.50f, 1.76f}};
static const int VAR = 85;
#define MUD_LOW(x) (0.010f * bell((x) - 1.90f, 0.50f))
static float bald(float x, float z);
#define MUD_RUT(x) (1.0f - step01(0.28f, 0.82f, x) * step01(3.62f, 2.80f, x))          // 走到坎跟前慢慢浅下去，没了
#define MUD_MORE(x, z, y) ((y) - 0.085f * bald(x, z))
#define MUD_DEEP(x, k) ((k) ? 0.030f * bell((x) - 0.86f, 0.24f) : 0.018f * bell((x) - 0.92f, 0.22f))
#define MUD_BITE(p, y) (0.46f * step01(1.02f, 1.20f, (p).x + 0.05f * gn(V((p).y * 7.0f, 0.5f, 0.5f), 9243)) * step01(2.62f, 2.40f, (p).x + 0.05f * gn(V((p).y * 7.0f, 3.5f, 0.5f), 9244)) * step01(-0.42f, -0.16f, y) + 0.120f * bell((p).x - 1.75f, 0.62f) * bell((p).y + 0.10f, 0.26f) + 0.150f * bell((p).x - 2.16f, 0.42f) * bell((p).y + 0.58f, 0.12f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.24f, -0.020f, -0.02f, 0.150f}, {0.56f, 0.070f, 0.03f, 0.060f}, {0.84f, 0.020f, 0.01f, 0.090f}, {1.16f, -0.022f, -0.03f, 0.160f}, {1.74f, 0.026f, 0.02f, 0.080f}, {2.10f, -0.018f, -0.02f, 0.150f}, {2.66f, 0.034f, 0.03f, 0.070f}, {2.98f, -0.024f, -0.02f, 0.150f}, {3.44f, 0.022f, 0.02f, 0.085f}, {3.78f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(2.860f, -0.420f, 1.050f), V(0.180f, 0.120f, 0.150f), -0.300f, 0.120f,  0.180f, 9212, 0.70f, 2, 0, 0.66f, 0, 0, 0.018f, 0},              // 挨着大石头的
	{V(0.900f, -0.480f, 1.100f), V(0.150f, 0.100f, 0.130f),  0.500f, 0.080f,  0.120f, 9213, 0.74f, 3, 0, 0.62f, 0, 0, 0.018f, 0},
	{V(3.180f, -0.210f, 0.930f), V(0.080f, 0.054f, 0.068f), -0.600f, 0.060f, -0.150f, 9215, 0.84f, 2, 0, 0.64f, 0, 0, 0.010f, 0},
	{V(2.400f, -0.670f, 1.480f), V(0.160f, 0.080f, 0.110f),  0.300f, 0.160f, -0.160f, 9217, 0.72f, 3, 0, 0.74f, 0, 0, 0.012f, 0},              // 从大石头上崩下来的
	{V(1.340f, -0.690f, 1.480f), V(0.080f, 0.044f, 0.060f), -0.400f, 0.100f,  0.080f, 9218, 0.86f, 2, 0, 0.64f, 0, 0, 0, 0},
	{V(1.090f,  0.238f, 0.300f), V(0.100f, 0.050f, 0.080f),  0.620f, 0.060f,  0.340f, 9219, 0.92f, 3, 0, 0.66f, 0, 0, 0.012f, 0},                   // 陡坡上露头的，踩着它上去
	{V(0.800f,  0.115f, -0.120f), V(0.090f, 0.046f, 0.080f), -0.500f, 0.000f, 0.260f, 9220, 0.80f, 1, 0, 0.80f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static float dig(v3) { return 0.0f; }
// 坎顶上蹭光了泥的那一片：1 = 石头露着。泥往四边慢慢厚起来，边子是碎的
static float bald(float x, float z) {
	const float w = 0.20f * gn(V(x * 1.6f, 0.5f, z * 2.1f), 9241) + 0.11f * gn(V(x * 4.7f, 0.5f, z * 5.3f), 9242) + 0.05f * gn(V(x * 13.0f, 0.5f, z * 15.0f), 9245);
	return step01(1.04f, 0.84f, std::hypot((x - 1.80f) / 0.92f, (z - 0.24f) / 0.96f) + w);
}
// 露出来的石头顶面：照着坎走，石层斜着露头，五道矮坎子，高的四厘米、矮的不到两厘米，隔多远都不一样，每道都断断续续；当中人走的那条磨平了
static float crown_(v3 p) {
	if (p.x < 0.45f || p.x > 3.25f || p.z < -1.05f) return 0.3f;
	static const float E[][2] = {{0.66f, 0.030f}, {0.98f, 0.018f}, {1.47f, 0.042f}, {1.69f, 0.016f}, {2.26f, 0.034f}, {9.0f, 0.0f}};          // 横着数到哪儿一道坎、多高
	const float worn = bell(p.z - 0.06f, 0.30f), t = 0.36f * p.x + 0.93f * p.z, u = 0.93f * p.x - 0.36f * p.z + 0.085f * gn(V(t * 1.5f, 0.5f, 0.5f), 9246) + 0.030f * gn(V(t * 5.2f, 0.5f, p.x), 9247) + 0.010f * gn(V(t * 17.0f, 0.5f, p.x * 3.0f), 9254);
	float ledge = 0.0f;
	for (int i = 0; i < 5; i++) {
		const float h = E[i][1] * (0.20f + 0.80f * step01(-0.18f, 0.22f, gn(V(t * 1.25f, 2.3f * i, 0.5f), 9248))) * (1.0f - 0.55f * worn), past = u - E[i][0], room = E[i + 1][0] > 8.0f ? 0.55f : E[i + 1][0] - E[i][0];
		ledge -= h * step01(-0.020f, 0.020f + 0.020f * worn, past) * (1.0f - step01(0.10f * room, room, past));          // 坎子左边高，跌下去，再慢慢抬回来
	}
	const float top = HUMP(p.x) - 0.040f - 0.034f * p.z + ledge - 0.012f * worn + 0.016f * gn(V(p.x * 2.4f, 0.5f, p.z * 2.4f), 9249) + 0.005f * gn(p * 9.0f, 9255) - 0.026f * std::fmax(chips(p, 0.260f, 9256) - 0.10f, 0.0f) - 0.10f * sqr(sat((p.z - 0.84f) / 0.26f));
	const float front = 1.050f + 0.060f * gn(V(p.x * 1.7f, p.y * 1.4f, 0.5f), 9250) - 0.055f * std::fmax(chips(V(p.x, p.y, 0.4f * p.z), 0.24f, 9251), 0.0f);
	const float wob = 0.09f * gn(V(p.z * 2.0f, p.y * 3.0f, 0.5f), 9252) + 0.030f * gn(V(p.z * 7.0f, p.y * 8.0f, 0.5f), 9257), y = p.y - 0.10f;          // 两头是斜着劈开的，不是直上直下的一刀
	const float left = 0.86f * (0.96f - p.x) + 0.40f * y + 0.30f * (p.z - 0.60f) + wob, right = 0.80f * (p.x - 2.62f) + 0.46f * y + 0.34f * (p.z - 0.60f) - wob;
	return smax(smax(p.y - top, p.z - front, 0.026f), smax(HUMP(p.x) - 0.46f - p.y, smax(left, right, 0.02f), 0.02f), 0.024f) + 0.004f * gn(p * 21.0f, 9253);
}
// 搬不走的那块：几个大面切出来的，石层往左下斜；一道斜缝把它分成两半，右边那半往外滑了、低了一掌
static inline float bed_(v3 p) { return p.y - 0.26f * (p.x - 1.7f) + 0.10f * (p.z - 1.0f) + 0.016f * gn(p * V(2.0f, 1.0f, 2.0f), 9231); }
static float half_rock(v3 p, int s) {
	static const float F[2][7][4] = {
		{{0.05f, 1.0f, 0.12f, 0.330f}, {-0.16f, -0.10f, 1.0f, 0.455f}, {-1.0f, 0.42f, 0.10f, 0.520f}, {-0.72f, 0.10f, 0.68f, 0.560f}, {-0.30f, 0.62f, 0.72f, 0.480f}, {-0.20f, -0.80f, 0.55f, 0.520f}, {0.30f, 0.50f, 0.80f, 0.540f}},
		{{0.24f, 1.0f, 0.10f, 0.290f}, {0.20f, -0.06f, 1.0f, 0.560f}, {1.0f, 0.30f, 0.12f, 0.800f}, {0.80f, 0.30f, 0.52f, 0.800f}, {0.10f, 0.70f, 0.70f, 0.560f}, {0.25f, -0.70f, 0.66f, 0.560f}, {0.62f, -0.10f, 0.78f, 0.760f}}};
	const v3 q = p - V(1.700f, -0.100f, 0.640f); float d = -9.0f;
	for (int i = 0; i < 7; i++) { const v3 n = norm(V(F[s][i][0], F[s][i][1], F[s][i][2])); d = smax(d, dot(q, n) - F[s][i][3], 0.018f); }
	return d;
}
static float boulder_(v3 p) {
	if (p.x < 0.7f || p.x > 3.1f || p.z < 0.1f) return 0.3f;
	const v3 w = p + V(gn(p * 2.1f, 9232), gn(p * 2.1f, 9233), gn(p * 2.1f, 9234)) * 0.045f;
	const float c = w.x - 1.700f - 0.62f * (w.y + 0.10f) - 0.05f * (p.z - 1.0f) + 0.030f * gn(V(p.y * 5.0f, p.z * 3.0f, 0.5f), 9235), gap = 0.013f + 0.030f * step01(-0.50f, 0.20f, p.y);          // 斜缝
	float a = std::fmax(half_rock(w, 0), c + gap), b = std::fmax(half_rock(w + V(0.0f, 0.045f, -0.050f), 1), -c), d = std::fmin(a, b);
	if (d > 0.12f) return d - 0.03f;
	const float l = bed_(p) * 9.0f, f = l - std::floor(l);                                                                         // 石层：硬的探着，软的缩进去
	d += 0.020f * step01(0.30f, 0.0f, std::fmin(f, 1.0f - f)) * (0.4f + rnd1((int)std::floor(l + 0.5f), 9236)) + 0.034f * std::fmax(chips(p, 0.21f, 9237), 0.0f) + 0.012f * chips(p, 0.065f, 9238) + 0.012f * gn(p * 8.0f, 9239);
	return d;
}
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) { *k = 4; float d = smin(boulder_(p), crown_(p), 0.012f); if (p.y < -0.32f && p.z > 0.8f && (p.x < 0.9f || p.x > 3.2f)) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } } return d; }
#define ROCK_BED(p) bed_(p)
#define ROCK_LIP(p) (0.22f - (p).y)
#define STREAK_BEND(p) (0.060f * gn(V((p).x * 2.2f, (p).y * 4.0f, 0.7f), 9258) + 0.022f * gn(V((p).x * 7.0f, (p).y * 12.0f, 0.7f), 9259))
#define ROUGH_PITS 0.35f
#define BOTTOM(p) (-0.27f - 0.154f * ((p).z + 1.1f) - HUMP((p).x))
#include "mudroad.hpp"
