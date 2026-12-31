// 采石场留下的大台阶：路从一个老采石口上去。八米长、三米高。早年在这儿起石头，一层一层往里揭，揭出三级大台子，一级有一人来高的一半多；
// 后来人要从这儿走，才在每级大台子的脸上再凿出五六级小的。所以上去是一段平、一段陡，一段平、一段陡，跟别的石阶都不一样。
// 谁做的：给塔底下供石头的石匠。怎么停的：塔不要石头了，活儿撂在半道上：当中一块四面的槽都开好了，楔眼也打了一排，没起出来，还坐在原地；
// 上头那面脸上，下一块的槽才开了一道。以后的几十年只有雨。
// 影子：三级又宽又平的大台子，底下一整面直上直下的黑，两道槽是更黑的缝。
#define HUSH
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
static const float LEN = 8.0f, RISE = 3.0f, R0 = 0.35f, R1 = 7.65f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {8.04f, 3.36f, 1.86f}};
static const int VAR = 41;
static const float CELL = 0.0092f;
static const slab S[] = {
	{0.02f, 0.46f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{7.56f, 7.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.03f, 0.00f},
	{0.36f, 0.60f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{7.54f, 8.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 十七级小的，分三段：立面在哪儿、踏面多高。第六、第十一、第十七级上头是大台子的平面
static const int NS = 17;
static const float SX[NS] = {0.420f, 0.678f, 0.922f, 1.186f, 1.430f, 1.690f,   2.950f, 3.204f, 3.452f, 3.716f, 3.962f,   5.070f, 5.330f, 5.572f, 5.836f, 6.080f, 6.338f};
static const float SY[NS] = {0.176f, 0.362f, 0.536f, 0.724f, 0.900f, 1.080f,   1.256f, 1.424f, 1.602f, 1.766f, 1.940f,   2.120f, 2.292f, 2.474f, 2.644f, 2.826f, 3.000f};
static const block BLOCK[] = {
	// 起石头剩下的边角料，散在低的那两道台子上
	{V(2.560f, 0.690f, 1.250f), V(0.170f, 0.085f, 0.120f), 0.300f, 0.080f, 0.060f, 4101, 0.60f, 2, 0, 0.72f, 0, 0, 0, 0},
	{V(4.905f, 0.700f, 1.180f), V(0.120f, 0.090f, 0.110f), -0.500f, 0.050f, 0.260f, 4102, 0.62f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(2.840f, 0.655f, 1.360f), V(0.060f, 0.040f, 0.050f), 0.900f, 0.100f, 0.100f, 4103, 0.80f, 1, 0, 0.74f, 0, 0, 0, 0},
	{V(5.950f, 1.300f, 1.330f), V(0.200f, 0.110f, 0.105f), 0.140f, 0.060f, -0.050f, 4104, 0.50f, 2, 0, 0.70f, 0, 0, 0, 0},
	{V(6.240f, 1.232f, 1.400f), V(0.070f, 0.045f, 0.060f), -0.700f, 0.120f, 0.200f, 4105, 0.80f, 1, 0, 0.64f, 0, 0, 0, 0},
	// 脚底下滚着的
	{V(1.500f, -0.500f, 1.300f), V(0.210f, 0.120f, 0.150f), 0.420f, 0.140f, 0.180f, 4106, 0.60f, 3, 0, 0.60f, 0, 0, 0, 0},
	{V(1.120f, -0.580f, 1.420f), V(0.100f, 0.065f, 0.080f), -0.600f, 0.060f, 0.120f, 4107, 0.80f, 2, 0, 0.62f, 0, 0, 0, 0},
	// 上头大台子靠里的边上搁着的一条，长短切好了没运走
	{V(2.320f, 1.175f, -0.900f), V(0.360f, 0.100f, 0.130f), 0.060f, 0.010f, 0.015f, 4108, 0.32f, 1, 0, 0.92f, 0, 0, 0, 0.35f},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static inline float tread_wear(float z) { return bell(z - 0.02f, 0.46f); }
static inline float line(float x) { float y = 0.0f; for (int i = 0; i < NS; i++) if (x > SX[i]) y = SY[i]; return y; }          // 走的面多高，一级一级的
static float stairs(v3 p, int* on, float* over) {
	float d = 9.0f; const float wear = tread_wear(p.z);
	for (int i = 0; i < NS; i++) {
		const float rude = std::fmax(SX[i] - p.x, p.y - SY[i]);
		if (rude - 0.07f > d || rude > 0.30f) { if (rude - 0.05f < d) { d = rude - 0.05f; if (on) *on = i; if (over) *over = p.y - SY[i]; } continue; }
		const bool wide = i == 5 || i == 10 || i == 16;
		const float X = SX[i] + 0.022f * gn(V(p.z * 1.3f, i * 3.1f, 0.5f), 4111) + 0.008f * gn(V(p.z * 6.0f, i * 3.1f, p.y * 6.0f), 4112) - (SY[i] - p.y) * 0.07f;
		float Y = SY[i] + 0.007f * gn(V(p.x * 1.6f, i * 1.7f, p.z * 2.0f), 4113) + 0.004f * gn(V(p.x * 7.0f, i * 1.7f, p.z * 7.0f), 4114) - 0.020f * wear * bell(p.x - SX[i] - 0.10f, 0.15f) - 0.024f * p.z;
		if (wide) Y -= 0.014f * wear;
		const float v = smax(X - p.x, p.y - Y, 0.008f + 0.026f * wear);
		if (v < d) { d = v; if (on) *on = i; if (over) *over = p.y - Y; }
	}
	return d;
}
static inline float slant(v3 p) { return p.y + 0.055f * p.x - 0.05f * p.z + 0.010f * gn(p * 1.3f, 4121); }                     // 岩层差不多是平的，稍稍往右下沉：石匠就是看中这个
static inline float boxy(v3 p, v3 lo, v3 hi) { return std::fmax(std::fmax(std::fmax(lo.x - p.x, p.x - hi.x), std::fmax(lo.y - p.y, p.y - hi.y)), std::fmax(lo.z - p.z, p.z - hi.z)); }
// 朝镜头的那面脸在哪儿：一块一块揭出来的，平的，每一面稍稍各朝一边
static inline float face_z(float x, float y) {
	if (x < 2.93f) return 1.000f + 0.018f * (x - 1.8f) - 0.030f * (y - 0.5f);
	if (x < 5.06f) return 0.560f - 0.014f * (x - 4.0f) - 0.020f * (y - 1.4f);
	return 1.045f + 0.022f * (x - 6.3f) - 0.034f * (y - 2.0f);
}
static inline float zig(float t, int s) { const int k = int(std::floor(t)); const float f = t - k, a = rnd1(k, s), b = rnd1(k + 1, s); return a + (b - a) * f - 0.5f; }          // 一折一折的直线段：石头裂开是顺着节理一段一段走的，不是一条弧
// 两道裂缝：离缝多远。张着嘴的几段真挖开，合着的几段只在细处画一道
static inline float crack1(v3 p) { return dot(p - V(5.30f, 1.10f, 1.2f), V(0.90f, 0.42f, 0.12f)) + 0.030f * gn(p * 2.2f, 4157) + 0.105f * zig(p.y * 4.3f, 4158) + 0.030f * zig(p.y * 15.0f + 2.0f * p.z, 4160); }
static inline float crack2(v3 p) { return dot(p - V(3.960f, 0.90f, 1.2f), V(0.86f, -0.48f, 0.16f)) + 0.020f * gn(p * 2.6f, 4164) + 0.110f * zig(p.y * 6.1f, 4165) + 0.030f * zig(p.y * 19.0f + 2.0f * p.z, 4167); }
static inline float gape(v3 q, int s, float most) { return mix(-0.02f, most, step01(-0.02f, 0.24f, gn(q, s))); }
static float quarry(v3 p) {
	const v3 w = p + V(gn(p * 1.7f, 4131), gn(p * 1.7f, 4132), gn(p * 1.7f, 4133)) * 0.016f + V(gn(p * 6.0f, 4134), gn(p * 6.0f, 4135), gn(p * 6.0f, 4136)) * 0.005f;
	const float y = slant(p);
	// 三面脸：左、当中（往里揭掉了一块）、右。都在走的面底下
	const float grain = 0.010f * strata(y, p, 0.150f, 4137, 0.9f, 0.12f) + 0.022f * step01(0.10f, 0.45f, gn(V(p.x * 1.1f, y * 2.6f, 0.4f), 4138)) * std::fmax(facets(p, 0.20f, 4139), 0.0f);
	float a = std::fmax(w.z - 1.000f - 0.018f * (w.x - 1.8f) + 0.030f * (w.y - 0.5f), w.x - 2.930f), b = std::fmax(w.z - 0.560f + 0.014f * (w.x - 4.0f) + 0.020f * (w.y - 1.4f), std::fmax(2.60f - w.x, w.x - 5.30f)), c = std::fmax(w.z - 1.045f - 0.022f * (w.x - 6.3f) + 0.034f * (w.y - 2.0f), 5.060f - w.x);
	float d = std::fmin(std::fmin(a, b), c) + grain;
	// 低处两道台子：揭到这一层停的
	const float s1 = smax(boxy(w, V(2.26f, -2.0f, -0.5f), V(5.40f, 0.605f - 0.010f * (w.x - 3.8f), 1.440f + 0.05f * gn(V(p.x * 0.9f, 0, 0), 4141))), 0.45f * (w.z - 1.30f) + 0.62f * (2.40f - w.x), 0.02f) + 0.8f * grain;
	const float s2 = boxy(w, V(4.980f, -2.0f, -0.5f), V(7.05f - 0.10f * (1.2f - w.y), 1.185f + 0.012f * (w.x - 6.0f), 1.500f + 0.04f * gn(V(p.x * 0.9f, 3.0f, 0), 4142))) + 0.8f * grain;
	d = std::fmin(d, std::fmin(s1, s2));
	// 没起出来的那块：后头、左边、右边的槽都开好了，一拃来宽，底下还连着
	float half = boxy(w, V(3.060f + 0.05f * (w.y - 0.9f), 0.40f, 0.690f), V(4.945f - 0.07f * (w.y - 0.9f), 1.225f + 0.022f * (w.x - 3.9f), 1.290f + 0.02f * (w.x - 4.0f))) + 0.7f * grain;
	half = smax(half, dot(w - V(4.760f, 1.10f, 1.18f), V(0.62f, 0.60f, 0.50f)) + 0.030f * facets(p, 0.16f, 4163), 0.01f);                    // 右上角崩了一块
	d = std::fmin(d, half);
	// 踏面和靠里那边没动过的山石
	float top = stairs(p, nullptr, nullptr);
	const float run = clampf((p.x - R0) / (R1 - R0) * RISE, 0.0f, RISE);
	const float hb = -0.03f + 0.20f * step01(-0.15f, 0.45f, gn(V(p.x * 0.85f, 0, 3.0f), 4143)) + 0.05f * gn(V(p.x * 3.1f, 0, p.z * 3.1f), 4144);
	float back = smax(p.z + 0.90f + 0.06f * gn(V(p.x * 1.6f, p.y, 0), 4145), (p.y - run - hb) * 0.80f, 0.05f);
	if (back < 0.10f) back += 0.030f * facets(p, 0.19f, 4146) - 0.026f * strata(y, p, 0.15f, 4147, 0.6f, 0.12f);
	top = std::fmin(top, back);
	const float low = std::fmin(std::fmin(s1, s2), half);
	float e = smax(std::fmin(std::fmin(a, b), c) + grain, top, 0.007f + 0.010f * step01(-0.1f, 0.3f, gn(p * 3.0f, 4148)));
	d = std::fmin(e, low);
	// 棱上磕掉的
	if (d > -0.06f && d < 0.05f) d += 0.022f * std::fmax(chips(p, 0.10f, 4149), 0.0f) * step01(-0.12f, -0.02f, std::fmin(std::fmin(std::fmax(a, top), std::fmax(b, top)), std::fmax(c, top)));
	// 右面脸上才开了一道的槽，和左面脸上旧的一道
	const float g1 = std::fmax(std::fabs(w.x - 6.420f - 0.02f * (w.y - 2.0f)) - 0.042f, std::fmax(0.830f - w.z, std::fmax(1.62f - w.y + 0.05f * gn(V(p.z * 5.0f, 1, 0), 4151), w.y - 9.0f)));
	const float g2 = std::fmax(std::fabs(w.y - 1.905f - 0.012f * (w.x - 5.7f)) - 0.020f, std::fmax(0.985f - w.z, std::fmax(5.0f - w.x, w.x - 6.46f)));              // 齐着下一层弹的线，凿了浅浅一道
	if (g1 < 0.05f) d = smax(d, -g1, 0.006f);
	if (g2 < 0.05f) d = smax(d, -g2, 0.004f);
	// 楔眼：没起出来的那块脚下左边三个、右边两个，当中没打；右面脸上那道线上四个，深浅不一样
	static const float WX[5] = {3.290f, 3.462f, 3.668f, 4.232f, 4.418f}, WW[5] = {0.038f, 0.030f, 0.036f, 0.034f, 0.041f}, WD[5] = {1.180f, 1.236f, 1.150f, 1.255f, 1.200f};        // 打了一半，当中没打
	for (int i = 0; i < 5; i++) { const float h = std::fmax(std::fmax(std::fabs(w.x - WX[i]) - WW[i], std::fabs(w.y - 0.664f - 0.016f * (rnd1(i, 4153) - 0.5f)) - 0.018f - 0.010f * rnd1(i, 4152)), WD[i] - w.z); if (h < 0.04f) d = smax(d, -h, 0.004f); }
	for (int i = 0; i < 4; i++) { const float x = 5.330f + 0.190f * i + (i > 1 ? 0.16f : 0.0f) + 0.040f * (rnd1(i, 4155) - 0.5f), h = std::fmax(std::fmax(std::fabs(w.x - x) - 0.040f, std::fabs(w.y - 1.900f) - 0.028f), 0.930f - w.z + 0.05f * rnd1(i, 4156)); if (h < 0.04f) d = smax(d, -h, 0.004f); }
	// 一道老裂缝，从右边台子斜着劈到底：石匠碰见它就换地方了
	{ const float g = std::fmin(gape(p * V(0.6f, 1.9f, 0.6f), 4159, 0.017f) * step01(1.62f, 1.45f, p.y) - std::fabs(crack1(p)), p.z - (p.y < 1.19f ? 1.36f : 0.92f)); if (g > -0.04f) d = smax(d, g, 0.003f); }
	// 那块为什么不要了：起到一半，石头自己从当中斜着裂了
	{ const float g = std::fmin(std::fmin(gape(p * V(0.7f, 2.6f, 0.7f), 4166, 0.013f) - std::fabs(crack2(p)), p.z - 1.15f), std::fmin(p.y - 0.64f, 1.30f - p.y)); if (g > -0.04f) d = smax(d, g, 0.003f); }
	// 左右两头斜着收进土里
	d = smax(d, dot(w - V(0.24f, -0.28f, 1.0f), V(-0.936f, 0.330f, 0.120f)), 0.05f);
	return smax(d, dot(w - V(7.62f, 2.90f, 0.96f), V(0.930f, -0.160f, 0.330f)) + 0.070f * facets(p, 0.34f, 4161) + 0.02f * strata(y, p, 0.15f, 4162, 0.8f, 0.12f), 0.02f);
}
static inline float deep(float x) { return 1.45f * step01(1.2f, 3.4f, x) * step01(7.85f, 6.9f, x); }                    // 当中这一段石壁往下多露一人高
static float dig(v3) { return 0.62f; }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return quarry(p); }
#define OWN_PREPARE
#include "way.hpp"
// 凿出来的面：去薄刺、磨钝、敲掉些棱，再让几十年的雨顺着上沿冲几遍，冲得不深
extern "C" void prepare() {
	if (form_only(base)) return;
	auto mid = [](v3 p) { return step01(0.46f, 0.70f, p.x) * step01(7.60f, 7.40f, p.x) * (p.y > 1.50f && std::fabs(p.x - 6.42f) < 0.17f ? 0.0f : 1.0f); };          // 那道槽边上别敲：槽上碰巧崩一口，远看像一把钥匙
	auto below = [](v3 p) { return step01(-0.02f, 0.05f, line(p.x) - p.y); };
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 3.0f);
	std::vector<float> was = G.a;
	no_fins(G, 0.010f);
	knock(G, 900, 0.018f, 0.085f, 41, [&](v3 p, v3 n) { return mid(p) * (n.y > -0.5f ? 1.0f : 0.3f); });
	soften(G, 2, 0.40f, [&](v3) { return 1.0f; });
	erode(G, 200000, 240, 0.00010f, 0.0150f, 0.26f, 0.45f, 42, [&](v3 p, v3 n) { return mid(p) * step01(0.40f, 0.60f, p.z) * below(p) * step01(-0.4f, 0.0f, n.y); });
	redistance(G, 5);
	knock(G, 620, 0.010f, 0.050f, 43, [&](v3 p, v3) { return mid(p) * 0.6f; }, true);
	#pragma omp parallel for schedule(static)
	for (int k = 0; k < G.nz; k++) for (int j = 0; j < G.ny; j++) for (int i = 0; i < G.nx; i++) {                   // 两头挨着石板路的地方原样放回去
		const float x = G.o.x + i * G.h, w = step01(0.10f, 0.46f, x) * step01(7.92f, 7.60f, x);
		float& a = G.a[((size_t)k * G.ny + j) * G.nx + i];
		if (w < 1.0f) a = mix(was[((size_t)k * G.ny + j) * G.nx + i], a, w);
	}
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return tread_wear(p.z); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f + deep((p).x))
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.58f, 0.060f, 0.96f, -0.20f, 1}, {1, 5.92f, 0.075f, 2.72f, 1.60f, 2}, {1, 2.70f, 0.040f, 1.04f, 0.66f, 3}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define ROCK_BED(p) slant(p)
#define ROCK_LIP(p) (-walk(p))
// 开槽、修面留下的錾道：一片一片，一片里头都朝一个方向斜，两公分半一道；没修过的地方没有
static inline float adze(v3 p, v3 n) {
	if (n.z < 0.55f || p.z < 0.40f || p.x < 0.8f || p.x > 7.4f) return 0.0f;
	const float X = p.x, Y = p.y, pan = p.x < 2.93f ? 0.0f : p.x < 5.06f ? (p.z > 0.65f ? 1.0f : 2.0f) : 3.0f, dir = pan == 1.0f ? -0.80f : pan == 2.0f ? 0.95f : pan == 3.0f ? -1.02f : 0.86f;
	const float band = std::floor((Y + 0.03f * gn(V(X * 1.2f, pan, 0), 4171)) / 0.36f), lean = dir + 0.16f * (rnd1((int)(band * 7 + pan * 31), 4172) - 0.5f), c = std::cos(lean), s = std::sin(lean);
	const float across = -X * s + Y * c + 0.010f * gn(V(X * 2.2f, Y * 2.2f, pan), 4173) + 0.004f * gn(V(X * 9.0f, Y * 9.0f, pan), 4174), q = across / 0.026f; const int i = (int)std::floor(q);
	const float along = X * c + Y * s, on = step01(-0.30f, 0.15f, gn(V(along * 5.0f + rnd1(i, 4175) * 30.0f, i * 0.7f, pan), 4176)), some = step01(-0.12f, 0.22f, gn(V(X * 1.3f, Y * 1.6f, pan * 3.0f), 4177));
	return 0.0040f * std::pow(std::fmax(std::sin(3.14159265f * (q - i)), 0.0f), 1.4f) * on * some * (0.6f + 0.7f * rnd1(i, 4178));
}
static inline float hairline(v3 p) {                                      // 裂缝合着的那几段：一道三四毫米宽的黑缝，深深浅浅
	const float a = p.x > 4.9f && p.y < 1.66f && p.z > 0.80f ? std::fabs(crack1(p)) / step01(1.72f, 1.40f, p.y) : 9.0f, b = p.x > 3.10f && p.x < 4.92f && p.z > 1.14f && p.y > 0.60f ? std::fabs(crack2(p)) : 9.0f, wide = 0.0030f + 0.0022f * gn(p * 9.0f, 4181);
	return step01(wide + 0.0022f, wide * 0.5f, std::fmin(a, b));
}
#define ROCK_MARK(p, n) (adze(p, n) + 0.0085f * hairline(p))
#define LAST_COAT(p, n, c) if (AT.kind == 4) c.alb = c.alb * mix(1.0f, 0.22f, hairline(p))
#define TAME
#define RAGGED
#include "stonework.hpp"
static float walk(v3 p) {
	if (AT.kind == 3) return -0.5f;
	if (AT.kind != 4) return p.y - ramp(p.x);
	float o = 0; int i = 0; stairs(p, &i, &o);
	return p.z < -0.84f || p.z > 1.12f ? std::fmin(o, -0.08f) : o;
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		const v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.30f - 0.170f * (p.z + 1.1f) - deep(p.x) - p.y);          // 看不见的底斜着切掉
	}
}
