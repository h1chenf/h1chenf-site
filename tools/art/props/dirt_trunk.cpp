// 泥路拾柒：一整根倒木歪着埋在路沿里，路就从它背上压过去。左头比人腰还粗，露着；往右越走越细，斜着扎进土里不见了。皮掉了大半，剩下的一片一片翘着。
// 谁做的：树自己倒的，修路的人锯不动，拿它当了路沿。怎么坏的：它底下的土叫雨掏空了，木头是靠自己两根断了的大枝撑着的，枝也快撑不住了。
// 影子：路沿底下斜着一条又粗又黑的长东西，左粗右细，底下空着一条黑缝，两根短枝一前一后斜撑在地上。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.8f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.14f, 1.80f}};
static const int VAR = 83;
static inline float lies(float x) { return step01(0.50f, 0.86f, x) * step01(3.40f, 2.90f, x); }
#define MUD_BITE(p, y) (lies((p).x) * (0.20f * bell((y) + 0.62f - 0.060f * ((p).x - 1.6f), 0.11f) + 0.09f * bell((y) + 0.36f, 0.16f)))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.26f, -0.024f, -0.02f, 0.150f}, {0.58f, 0.022f, 0.02f, 0.085f}, {0.92f, -0.016f, 0.03f, 0.060f}, {1.52f, 0.034f, 0.05f, 0.045f}, {2.06f, -0.012f, 0.04f, 0.060f}, {2.58f, 0.052f, 0.05f, 0.050f}, {3.10f, 0.006f, 0.03f, 0.080f}, {3.42f, -0.028f, -0.03f, 0.160f}, {3.70f, 0.016f, 0.01f, 0.100f}, {3.84f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.560f, -0.690f, 1.400f), V(0.190f, 0.075f, 0.130f),  0.200f, 0.080f,  0.060f, 9011, 0.78f, 3, 0, 0.68f, 0, 0, 0.014f, 0},              // 枝撑着的那块
	{V(2.980f, -0.660f, 1.260f), V(0.130f, 0.070f, 0.100f), -0.350f, 0.100f, -0.080f, 9012, 0.84f, 2, 0, 0.60f, 0, 0, 0.012f, 0},
	{V(2.060f, -0.700f, 1.480f), V(0.060f, 0.036f, 0.048f),  0.500f, 0.120f,  0.120f, 9013, 0.88f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(3.560f, -0.320f, 0.920f), V(0.070f, 0.044f, 0.056f), -0.600f, 0.080f, -0.060f, 9014, 0.88f, 1, 0, 0.60f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
#include "roots.hpp"
static const v3 T1[] = {V(0.180f, -0.560f, 0.720f), V(0.620f, -0.490f, 0.900f), V(1.100f, -0.410f, 1.010f), V(1.640f, -0.350f, 1.050f), V(2.180f, -0.300f, 1.030f), V(2.700f, -0.230f, 0.960f), V(3.200f, -0.190f, 0.800f), V(3.700f, -0.180f, 0.520f)};
static const v3 L1[] = {V(1.500f, -0.400f, 1.080f), V(1.580f, -0.490f, 1.230f), V(1.600f, -0.590f, 1.350f), V(1.640f, -0.660f, 1.440f)};                      // 撑着的枝
static const v3 L2[] = {V(2.420f, -0.290f, 1.010f), V(2.540f, -0.400f, 1.110f), V(2.720f, -0.500f, 1.160f), V(2.840f, -0.640f, 1.270f), V(2.900f, -0.800f, 1.380f)};
static const v3 L3[] = {V(1.020f, -0.340f, 1.120f), V(0.960f, -0.270f, 1.260f), V(0.900f, -0.240f, 1.360f)};                                                    // 朝镜头这边断了的短桩
static const v3 L4[] = {V(1.900f, -0.260f, 1.130f), V(1.930f, -0.215f, 1.230f), V(1.945f, -0.205f, 1.300f)};
static const v3 L5[] = {V(2.690f, -0.480f, 1.150f), V(2.620f, -0.590f, 1.220f), V(2.640f, -0.700f, 1.330f), V(2.600f, -0.820f, 1.440f)};
static const root ROOT[] = {
	{T1, 8, 0.255f, 0.105f, 1, 91}, {L1, 4, 0.082f, 0.052f, 2, 92}, {L2, 5, 0.062f, 0.026f, 1, 93}, {L3, 3, 0.066f, 0.048f, 2, 94}, {L4, 3, 0.044f, 0.034f, 2, 95}, {L5, 4, 0.028f, 0.012f, 1, 96},
};
static const int NRT = sizeof(ROOT) / sizeof(ROOT[0]);
static const bool GROWN = grow(ROOT, NRT);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	on_root o; float d = roots(p, &o); *k = 20;
	if (p.y < -0.32f && p.z > 0.8f && (p.x < 0.5f || p.x > 3.2f)) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
static float soil_near(v3 p);
static float trodden(v3) { return 0.0f; }
// 皮：背上朝天的掉光了，肚子底下还包着，边上一大片一大片地翘
static float peeled(v3 p, const on_root& o) {
	const float v = 0.60f * gn(V(o.along * 1.5f, o.which * 2.3f, o.ca * 1.0f), 9041) + 0.28f * gn(V(o.along * 5.0f, o.which * 2.3f, o.ca * 2.6f), 9042) + 0.08f * gn(p * 22.0f, 9043);
	return step01(-0.03f, 0.03f, v + 0.52f * o.sa + 0.04f - 0.30f * step01(0.08f, 0.0f, soil_near(p)));
}
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int) {
	on_root o; roots(p, &o); if (o.which < 0) return d; RT = o; const float big = step01(0.05f, 0.14f, o.r), f = furrow(o);
	return root_skin(p, d) + big * (0.011f * (1.0f - f) * (1.0f - peeled(p, o)) - 0.012f * (1.0f - peeled(p, o)));                           // 老树皮：沟更深，整片比木头高一指
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { on_root o; roots(p, &o); if (o.which < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; RT = o; LEANING = 0.35f * step01(0.60f, 0.95f, n.y); return root_paint(p, n, flow, cave, edge); }
#include "mudroad.hpp"
static float soil_near(v3 p) { return earth(p); }
