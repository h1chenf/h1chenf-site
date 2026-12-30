// 独木桥：山上倒下来的一棵老树拖到这儿，枝子砍了，朝天那一面用锛子一下一下劈平，两头削薄了搭在石板上，拿石头卡着不让它滚。
// 谁做的：住在两边的人。怎么坏的：年头久了往下坠，树肚子里早就空了一块；后来找了一根带丫杈的歪树干从水里斜着顶上去，麻绳捆了几道。
// 影子：左头是一团抓着土和石头的老根，粗；往右忽粗忽细地收下去，当中往下坠；肚子前头鼓着树瘤；偏右一根斜着的丫杈。
// 两根柱子顶一根横梁的样子不能有，所以只撑一根，还是斜的。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#ifndef CROP
#define CROP {{-4.72f, -3.20f, -0.92f}, {4.62f, 0.34f, 1.02f}}                          // 只想细看一小块（绳头）的时候，另写一个 .cpp 先定好这个再把本文件整个包进去
#endif
static const box BOX = CROP;
#define FLOOR_Y -3.2f
#include "erode.hpp"

// ---------------- 树干 ----------------
// 几个数顺着树走，中间接顺
static const int KN = 10;
static const float KT[KN] = {-4.60f, -3.60f, -3.00f, -1.90f, -0.60f, 0.60f, 1.80f, 2.90f, 3.80f, 4.60f};
static const float KR[KN] = {0.440f, 0.445f, 0.375f, 0.325f, 0.310f, 0.262f, 0.282f, 0.220f, 0.200f, 0.175f};              // 多粗
static const float KC[KN] = {0.45f, 0.45f, 0.55f, 0.38f, 0.60f, 0.78f, 0.40f, 0.66f, 0.55f, 0.50f};                      // 劈平的那一刀离芯子多高（几成半径）：高的地方只擦掉一层皮，低的地方劈进去小半棵
static inline float track(const float* Y, float t) {
	int i = 0; while (i < KN - 2 && t > KT[i + 1]) i++;
	float h = KT[i + 1] - KT[i], u = clampf((t - KT[i]) / h, 0.0f, 1.0f), u2 = u * u, u3 = u2 * u;
	auto m = [&](int k) { int a = std::max(k - 1, 0), b = std::min(k + 1, KN - 1); return (Y[b] - Y[a]) / (KT[b] - KT[a]); };
	return (2 * u3 - 3 * u2 + 1) * Y[i] + (u3 - 2 * u2 + u) * h * m(i) + (-2 * u3 + 3 * u2) * Y[i + 1] + (u3 - u2) * h * m(i + 1);
}
static inline float deck(float t) { return 0.120f - 0.155f * std::cos(1.5708f * clampf((t - 0.35f) / 4.9f, -1.0f, 1.0f)) + 0.012f * gn(V(t * 0.7f, 0.5f, 0), 601); }       // 劈平的那一面多高：两头高，当中坠
static const float TIP = 0.125f;                                                      // 劈的时候往镜头这边歪了七度：脚印和锛子印看得见
static inline float face_y(v3 p) { return deck(p.x) - TIP * p.z; }
static inline float stout(float t) { return track(KR, t) + 0.014f * gn(V(t * 0.8f, 1.5f, 0), 602); }
static inline float mid_y(float t) { return deck(t) - track(KC, t) * stout(t); }
static inline float mid_z(float t) { return 0.075f * std::sin(t * 0.62f + 0.8f) + 0.055f * std::tanh((t - 1.9f) * 2.2f) + 0.02f * gn(V(t * 1.1f, 2.5f, 0), 603); }

static const float PITH[2] = {0.020f, -0.030f};
static const float RINGW = 0.024f, RELIEF = 0.0070f;
static tim frame(v3 p);
static tim grain(v3 p);
static float damp_at(v3 p, const tim& q);
// t 是左右在哪儿；朝哪边：0 朝镜头，90 朝天，-90 朝下
static const knot KNOT[] = {{-1.05f, 14.0f, 0.046f}, {0.34f, -14.0f, 0.052f}, {3.05f, 6.0f, 0.034f}, {-2.92f, 26.0f, 0.044f}, {2.52f, -26.0f, 0.032f}};
static const split SPLIT[] = {
	{  16.0f, -1.62f, 2.95f, 0.0145f, 0.130f, 1},                // 朝镜头一道长的，从树洞一直裂到右头
	{ -14.0f, -3.50f, -2.05f, 0.0110f, 0.090f, 2},
	{  88.0f, -0.40f, 3.30f, 0.0110f, 0.070f, 3},                // 面上一道
	{  36.0f, 1.90f, 4.30f, 0.0080f, 0.060f, 4},
	{ 190.0f, -3.00f, 1.80f, 0.0120f, 0.090f, 5},
	{ -48.0f, 0.10f, 2.10f, 0.0090f, 0.060f, 6},
};
#include "timber.hpp"

// 左头那一团根：粗的几条砍断了、扯断了，细的缠在一起，往堤上爬的那条还抓着石头缝
static const v3 R1[] = {V(-3.38f, -0.24f, 0.22f), V(-3.60f, -0.36f, 0.44f), V(-3.88f, -0.44f, 0.64f), V(-4.18f, -0.58f, 0.78f), V(-4.40f, -0.72f, 0.86f), V(-4.62f, -0.76f, 0.92f)};
static const v3 R2[] = {V(-3.46f, -0.28f, 0.08f), V(-3.66f, -0.52f, 0.22f), V(-3.72f, -0.78f, 0.18f), V(-3.60f, -1.04f, 0.26f), V(-3.66f, -1.40f, 0.20f), V(-3.60f, -1.90f, 0.24f)};
static const v3 R3[] = {V(-3.22f, -0.30f, 0.20f), V(-3.10f, -0.52f, 0.40f), V(-3.18f, -0.72f, 0.52f), V(-2.98f, -0.86f, 0.62f), V(-2.66f, -0.90f, 0.66f), V(-2.40f, -0.99f, 0.62f)};
static const v3 R4[] = {V(-3.42f, -0.22f, -0.12f), V(-3.26f, -0.50f, -0.28f), V(-3.02f, -0.70f, -0.30f), V(-2.86f, -1.00f, -0.36f)};
static const v3 R5[] = {V(-3.18f, -0.40f, 0.30f), V(-2.92f, -0.46f, 0.42f), V(-2.74f, -0.60f, 0.44f), V(-2.72f, -0.80f, 0.48f), V(-2.60f, -0.92f, 0.50f)};
static const v3 R6[] = {V(-3.50f, -0.36f, 0.32f), V(-3.72f, -0.58f, 0.52f), V(-3.64f, -0.76f, 0.62f), V(-3.76f, -0.96f, 0.66f), V(-3.70f, -1.10f, 0.70f)};
static const v3 R7[] = {V(-3.60f, -0.36f, 0.44f), V(-3.66f, -0.50f, 0.60f), V(-3.92f, -0.62f, 0.70f), V(-4.02f, -0.80f, 0.76f)};
static const v3 R8[] = {V(-3.12f, -0.56f, 0.42f), V(-3.32f, -0.66f, 0.46f), V(-3.48f, -0.82f, 0.44f), V(-3.42f, -0.98f, 0.46f)};
static const v3 R9[] = {V(-2.98f, -0.86f, 0.62f), V(-3.06f, -0.94f, 0.72f), V(-3.00f, -1.02f, 0.78f)};
// 砍剩的枝桩
static const v3 B1[] = {V(-1.74f, -0.26f, 0.14f), V(-1.60f, -0.41f, 0.31f), V(-1.45f, -0.55f, 0.47f)};
static const v3 B2[] = {V(2.94f, -0.12f, 0.04f), V(3.18f, -0.30f, 0.16f), V(3.40f, -0.44f, 0.24f), V(3.62f, -0.62f, 0.27f)};
static const v3 B3[] = {V(-0.02f, -0.12f, -0.10f), V(0.06f, 0.06f, -0.27f), V(0.17f, 0.22f, -0.33f)};
static const v3 B4[] = {V(3.36f, -0.42f, 0.22f), V(3.52f, -0.46f, 0.34f), V(3.70f, -0.58f, 0.40f), V(3.74f, -0.74f, 0.42f)};
// 斜着顶上来的丫杈
static const v3 F0[] = {V(2.12f, -3.30f, 0.06f), V(1.94f, -2.45f, 0.14f), V(1.62f, -1.66f, 0.13f), V(1.45f, -1.12f, 0.20f), V(1.20f, -0.78f, 0.16f), V(1.10f, -0.565f, 0.12f)};
static const v3 F1[] = {V(1.13f, -0.64f, 0.13f), V(1.00f, -0.48f, 0.29f), V(0.915f, -0.30f, 0.352f), V(0.900f, -0.15f, 0.350f), V(0.860f, -0.045f, 0.345f)};
static const v3 F2[] = {V(1.12f, -0.64f, 0.10f), V(1.22f, -0.50f, -0.12f), V(1.33f, -0.28f, -0.265f), V(1.36f, -0.05f, -0.290f), V(1.42f, 0.11f, -0.300f)};
// 绳：斜着勒住前头那条枝的几股、枝子根上横着缠的几圈（wound 算出来的）、绳头
static const v3 L1[] = {V(1.13f, -0.415f, 0.215f), V(1.04f, -0.345f, 0.345f), V(0.935f, -0.265f, 0.412f), V(0.845f, -0.175f, 0.340f), V(0.790f, -0.080f, 0.300f), V(0.770f, -0.005f, 0.200f)};
static const v3 L2[] = {V(1.12f, -0.370f, 0.260f), V(1.03f, -0.295f, 0.350f), V(0.930f, -0.215f, 0.412f), V(0.840f, -0.125f, 0.330f), V(0.800f, -0.030f, 0.270f), V(0.790f, 0.010f, 0.190f)};
static const v3 L3[] = {V(0.800f, -0.350f, 0.250f), V(0.860f, -0.290f, 0.335f), V(0.930f, -0.235f, 0.440f), V(1.030f, -0.170f, 0.365f), V(1.110f, -0.100f, 0.330f)};
static const v3 T1[] = {V(1.070f, -0.560f, 0.235f), V(1.090f, -0.640f, 0.285f), V(1.050f, -0.760f, 0.292f), V(1.085f, -0.860f, 0.280f), V(1.075f, -0.930f, 0.285f)};
static const v3 T1a[] = {V(1.078f, -0.910f, 0.283f), V(1.060f, -0.990f, 0.292f), V(1.035f, -1.060f, 0.300f)};
static const v3 T1b[] = {V(1.078f, -0.910f, 0.283f), V(1.092f, -0.980f, 0.280f), V(1.082f, -1.080f, 0.288f)};
static const v3 T2[] = {V(1.045f, -0.560f, 0.240f), V(1.010f, -0.620f, 0.300f), V(0.996f, -0.680f, 0.306f)};
static const v3 T2b[] = {V(0.994f, -0.690f, 0.308f), V(0.982f, -0.742f, 0.312f)};
static const v3 T3[] = {V(1.352f, -0.020f, 0.292f), V(1.372f, -0.115f, 0.356f), V(1.402f, -0.250f, 0.376f), V(1.452f, -0.370f, 0.356f), V(1.446f, -0.480f, 0.338f), V(1.470f, -0.560f, 0.340f)};
static std::vector<v3> wound(v3 a, v3 b, float ra, float rb, int turns, float start) {     // 从 a 到 b 绕着缠几圈
	std::vector<v3> out; v3 k = norm(b - a), x = norm(cross(k, V(0.3f, 0.1f, 1.0f))), y = cross(k, x);
	const int M = 7;
	for (int i = 0; i <= turns * M; i++) { float u = i / (float)(turns * M), w = start + 6.2831853f * i / M, r = mix(ra, rb, u); out.push_back(a + (b - a) * u + (x * std::cos(w) + y * std::sin(w)) * r); }
	return out;
}
static const std::vector<v3> W2 = wound(V(1.010f, -0.652f, 0.294f), V(0.994f, -0.694f, 0.314f), 0.0165f, 0.0150f, 2, 0.4f);          // 收尾打的疙瘩：自己绕自己两圈
static const std::vector<v3> W1 = wound(V(1.200f, -0.760f, 0.160f), V(1.115f, -0.615f, 0.130f), 0.100f, 0.108f, 4, 0.6f);
// 大水冲来的枯枝，挂在丫杈上没下来
static const v3 D1[] = {V(0.62f, -0.96f, 0.40f), V(1.04f, -0.88f, 0.34f), V(1.52f, -0.98f, 0.36f), V(2.02f, -1.02f, 0.46f), V(2.30f, -0.98f, 0.58f)};
static const v3 D2[] = {V(1.16f, -1.10f, 0.32f), V(1.38f, -0.92f, 0.36f), V(1.62f, -0.80f, 0.48f), V(1.72f, -0.70f, 0.60f)};
// 垂着的绳头、收尾的疙瘩细，跟大树一起切网格会糊成一团，另出一块（log_rope.cpp 定好 ONLY_ROPE 再把本文件包进去），原点一样，两块一起放
static const strand STRAND[] = {
#ifdef ONLY_ROPE
	{T1, 5, 0.018f, 0.0145f, 12, 44}, {T1a, 3, 0.0095f, 0.0070f, 12, 47}, {T1b, 3, 0.0095f, 0.0070f, 12, 48}, {T2, 3, 0.018f, 0.017f, 12, 45}, {W2.data(), (int)W2.size(), 0.0150f, 0.0140f, 12, 49}, {T2b, 2, 0.0125f, 0.0085f, 12, 50}, {T3, 6, 0.0190f, 0.0185f, 12, 53},
#else
	{R1, 6, 0.120f, 0.030f, 10, 1}, {R2, 6, 0.125f, 0.045f, 10, 2}, {R3, 6, 0.100f, 0.022f, 10, 3}, {R4, 4, 0.115f, 0.045f, 10, 4}, {R5, 5, 0.040f, 0.013f, 10, 5}, {R6, 5, 0.046f, 0.014f, 10, 6}, {R7, 4, 0.030f, 0.011f, 10, 7}, {R8, 4, 0.026f, 0.011f, 10, 8}, {R9, 3, 0.022f, 0.010f, 10, 9},
	{B1, 3, 0.086f, 0.058f, 15, 21}, {B2, 4, 0.120f, 0.084f, 14, 22}, {B3, 3, 0.070f, 0.046f, 15, 23}, {B4, 4, 0.034f, 0.014f, 15, 24},
	{F0, 6, 0.098f, 0.084f, 13, 31}, {F1, 5, 0.066f, 0.046f, 15, 32}, {F2, 5, 0.064f, 0.042f, 15, 33},
	{L1, 6, 0.0185f, 0.0185f, 12, 41}, {L2, 6, 0.0185f, 0.0185f, 12, 42}, {L3, 5, 0.0185f, 0.0185f, 12, 43}, {W1.data(), (int)W1.size(), 0.0185f, 0.0185f, 12, 46},
	{D1, 5, 0.022f, 0.011f, 11, 51}, {D2, 4, 0.016f, 0.008f, 11, 52},
#endif
};
static const int CN = sizeof(STRAND) / sizeof(STRAND[0]);
static const bool STRUNG = (string_up(STRAND, CN, 0.30f), true);
// 两头卡着的石头，根里抱着的石头
static const block BLOCK[] = {
	{V(-4.190f, 0.074f, 0.515f), V(0.125f, 0.078f, 0.095f),  0.300f, 0.0f, 0.060f,  101, 0.80f, 2, 0, 0.80f, 0, 0, 0, 0},
	{V(-3.990f, 0.066f, -0.560f), V(0.140f, 0.066f, 0.090f), -0.200f, 0.0f, -0.050f, 102, 0.85f, 1, 0, 0.70f, 0, 0, 0, 0},
	{V(4.080f, 0.060f, 0.385f), V(0.110f, 0.062f, 0.085f),  -0.400f, 0.0f, 0.040f,  103, 0.85f, 2, 0, 0.75f, 0, 0, 0, 0},
	{V(4.250f, 0.070f, -0.230f), V(0.120f, 0.070f, 0.080f),  0.150f, 0.0f, -0.080f, 104, 0.80f, 1, 0, 0.70f, 0, 0, 0, 0},
	{V(-3.290f, -0.640f, 0.330f), V(0.125f, 0.085f, 0.095f), 0.500f, 0.300f, 0.350f, 105, 0.80f, 2, 0, 0.62f, 0, 0, 0, 0},
	{V(-3.560f, -0.500f, 0.370f), V(0.080f, 0.060f, 0.070f), -0.300f, 0.200f, -0.400f, 106, 0.85f, 1, 0, 0.58f, 0, 0, 0, 0},
	{V(-3.430f, -0.752f, 0.235f), V(0.098f, 0.046f, 0.070f), 0.500f, 0.300f, -0.520f, 108, 0.95f, 3, 0, 0.55f, 0, 0, 0, 0},
};
static const int NB = 7;
static const bool AWAKE = (lay(BLOCK, NB, BOX), true);

static tim frame(v3 p) { return {p.x, p.z - mid_z(p.x), p.y - mid_y(p.x)}; }
static tim grain(v3 p) {
	on_cord o = cords(p, 0.05f);
	if (o.which < 0) return frame(p);
	float r = o.r + o.d; return {o.along + 7.0f * o.which, r * std::cos(o.around) + 0.4f * o.which, r * std::sin(o.around)};
}
static float hollow(v3 p) { v3 e = p - V(-2.34f, mid_y(-2.34f) + 0.02f, mid_z(-2.34f) + 0.31f); e.y -= 0.14f * e.x; return (len(V(e.x / 0.29f, e.y / 0.095f, e.z / 0.20f)) - 1.0f) * 0.085f + 0.014f * gn(p * 7.0f, 611); }
// 树皮还剩在哪儿：肚子底下和右头多，朝镜头的大面多半掉光了
static float barked(const tim& q) {
	float up = q.b / (std::sqrt(q.a * q.a + q.b * q.b) + 0.001f);
	return step01(-0.06f, 0.06f, 0.55f * gn(V(q.t * 0.75f, up * 1.3f, q.a > 0 ? 0.0f : 9.0f), 621) + 0.25f * gn(V(q.t * 3.1f, up * 3.0f, 3.0f), 622) - 0.40f * up - 0.16f + 0.16f * step01(1.0f, 3.6f, q.t));
}
static inline float walked(const tim& q) { return bell(q.a - 0.03f - 0.05f * gn(V(q.t * 0.6f, 4.5f, 0.5f), 636), 0.115f); }      // 人走的那一溜，磨平了
static inline float adze(const tim& q) {                                              // 锛子一下一下，从左往右退着劈：一绺一绺长短不齐的浅窝，起手轻，收手重，窝底一个小坎
	float w = q.a / 0.100f + 0.45f * gn(V(q.t * 0.9f, q.a * 2.0f, 0.5f), 631) + 40.5f; int c = (int)std::floor(w); float u = w - c - 0.5f;
	float s = q.t / 0.235f + 40.0f + 7.3f * rnd1(c, 632) + 0.95f * gn(V(q.t * 1.10f, c * 3.7f, 0.5f), 635); int i = (int)std::floor(s); float f = s - i, k = rnd1(i * 31 + c, 633);
	float bite = k < 0.30f ? 0.0f : 0.0018f + 0.0105f * sqr((k - 0.30f) / 0.70f);
	return bite * 6.75f * f * f * (1.0f - f) * std::sqrt(std::fmax(0.0f, 1.0f - sqr(1.8f * u))) * (1.0f - 0.85f * walked(q));
}
static float trunk(v3 p) {
	const float t = p.x, at = std::fabs(t);
	tim q = frame(p);
	float r = std::sqrt(q.a * q.a + q.b * q.b), R = stout(t);
	float rude = std::fmax(r - R - 0.24f, at - 4.60f);
	if (rude > 0.10f) return rude;
	float c = q.a / (r + 1e-4f), s = q.b / (r + 1e-4f);
	float lobes = 1.0f + 0.080f * gn(V(c * 1.3f, t * 0.55f, s * 1.3f), 604) + 0.030f * gn(V(c * 3.4f, t * 1.3f, s * 3.4f), 605);
	float butt = step01(-2.75f, -3.70f, t);
	lobes += butt * 0.20f * std::fmax(0.0f, std::cos(5.0f * std::atan2(q.b, q.a) + 0.4f)) * step01(0.5f, -0.2f, s);
	float d = (r - R * lobes) * 0.86f;
	// 树瘤：挨着的两团，一大一小，长在朝镜头这边，皮皱着
	{ v3 e = p - V(-0.70f, mid_y(-0.70f) - 0.52f * R, mid_z(-0.70f) + 0.66f * R); float l = len(e * V(0.72f, 1.0f, 1.0f)); if (l < 0.42f) d = smin(d, l - 0.150f - 0.022f * gn(p * 6.0f, 613) - 0.012f * std::fabs(gn(p * 21.0f, 614)), 0.060f); }
	{ v3 e = p - V(-0.40f, mid_y(-0.40f) - 0.74f * R, mid_z(-0.40f) + 0.46f * R); float l = len(e * V(0.80f, 1.0f, 1.0f)); if (l < 0.34f) d = smin(d, l - 0.098f - 0.018f * gn(p * 7.0f, 616) - 0.010f * std::fabs(gn(p * 24.0f, 617)), 0.040f); }
	{ v3 e = p - V(1.98f, mid_y(1.98f) - 0.55f * R, mid_z(1.98f) + 0.62f * R); float l = len(e * V(0.70f, 1.0f, 1.0f)); if (l < 0.30f) d = smin(d, l - 0.085f - 0.018f * gn(p * 13.0f, 615), 0.060f); }
	if (d > 0.09f) return d;
	d += 0.0100f * gullies(q);
	d = cracks(d, q);
	float bk = barked(q);
	if (bk > 0.0f) {
		float g = std::fabs(gn(V(q.a * 15.0f, t * 1.9f, q.b * 15.0f), 623) + 0.35f * gn(V(q.a * 34.0f, t * 6.0f, q.b * 34.0f), 624)), across = std::fabs(gn(V(q.a * 9.0f, t * 9.0f, q.b * 9.0f), 625));
		d -= bk * (0.010f + 0.018f * step01(0.0f, 0.16f, g) * mix(0.55f, 1.0f, step01(0.0f, 0.10f, across)));
	}
	// 树洞：口上一圈长出来的厚唇
	if (at < 2.9f && t < -1.7f) { float h = hollow(p); d = smax(d - 0.024f * bell(h - 0.020f, 0.030f), -h, 0.014f); }
	// 劈平的面
	float w = face_y(p) - adze(q) + 0.0040f * gn(V(t * 3.0f, q.a * 6.0f, 0), 606) + 0.0075f * gn(V(t * 1.25f, q.a * 2.2f, 0), 637) - 0.010f * walked(q) * step01(4.2f, 3.4f, at);
	float lip = at > 4.22f ? 0.30f * (at - 4.22f) : 0.0f;                              // 两头削下去，好踩上来
	d = smax(d, p.y - w + lip, 0.007f);
	d += 0.014f * std::fmax(chips(V(t * 0.6f, p.y, p.z), 0.080f, 607), 0.0f) * step01(-0.045f, -0.004f, p.y - w) * step01(-0.03f, 0.0f, d);
	// 两头：底下削平，搁在石板上
	float sh = 3.70f + 0.05f * gn(V(t > 0 ? 3.0f : 0.0f, p.y * 5.0f, p.z * 4.0f), 608) - 0.35f * std::fmin(p.y + 0.05f, 0.0f), under = std::fmax(sh - at, p.y - 0.010f - 0.006f * gn(V(t * 5.0f, 0, p.z * 5.0f), 609));
	d = smax(d, -under, 0.010f);
	return smax(d, at - 4.50f + 0.05f * gn(V(p.z * 6.0f, t, 0.5f), 610) + spikes(q.a, q.b, 0.030f, 0.030f, 612), 0.008f);
}
// 根里抱着的一团土
static float clod(v3 p) {
	v3 e = p - V(-3.44f, -0.52f, 0.08f);
	float l = (len(e * V(1.0f / 0.31f, 1.0f / 0.27f, 1.0f / 0.30f)) - 1.0f) * 0.27f;
	if (l > 0.14f) return l - 0.05f;
	return l + 0.050f * gn(p * 4.5f, 691) + 0.026f * facets(p, 0.09f, 692) + 0.010f * gn(p * 21.0f, 693);
}
// 松下来的那个绳头：散成一把，十来绺长短不齐，往下越来越蓬，像秃了的扫帚。fib 顺着麻丝的坐标，刻一根一根的丝用
struct lock { float a, b, len, curl; };                                               // 绺子的梢往哪儿去（对着镜头看左右、前后，米）、多长、打几个弯
static const lock LOCK[] = {                                                        // 淋透了往一处贴，像一绺湿头发；别岔得太开，黑影子里会认成一只手
	{-0.019f, 0.004f, 0.128f, 0.7f}, {-0.012f, 0.012f, 0.182f, 1.6f}, {-0.010f, -0.010f, 0.150f, 2.9f}, {-0.003f, 0.015f, 0.168f, 0.2f}, {0.002f, 0.004f, 0.205f, 2.2f}, {0.006f, -0.012f, 0.138f, 3.7f},
	{0.010f, 0.011f, 0.190f, 5.1f}, {0.017f, -0.002f, 0.158f, 4.4f}, {0.022f, 0.008f, 0.112f, 5.8f}, {0.034f, -0.002f, 0.072f, 3.1f}, {-0.030f, -0.004f, 0.058f, 4.9f}};
static float tuft(v3 p, v3* fib = nullptr) {
	const v3 k = norm(V(0.14f, -1.0f, 0.03f)), x = norm(cross(k, V(0, 0, -1))), y = cross(k, x), e = p - (T3[5] - k * 0.012f);
	const float t = dot(e, k), a = dot(e, x), b = dot(e, y);
	const float out = std::fmax(std::sqrt(a * a + b * b) - 0.046f, std::fmax(t - 0.215f, -t - 0.012f)); if (out > 0.012f) return out;                 // 远处答的数只许小不许大，不然建格子的时候会跳过去
	float d = 0.2f; int j = 0;
	for (const lock& l : LOCK) {
		const float u = clampf(t, 0.0f, l.len), f = u / l.len, g = f * (0.30f + 0.70f * f);      // 先贴着，后头才岔开
		const float r0 = 0.0076f / std::sqrt(l.a * l.a + l.b * l.b + 1e-6f), ca = mix(l.a * r0, l.a, g) + 0.0065f * f * std::sin(l.curl + 30.0f * u), cb = mix(l.b * r0, l.b, g) + 0.0050f * f * std::cos(l.curl * 1.7f + 26.0f * u);
		const float da = a - ca, db = b - cb, r = std::sqrt(da * da + db * db + sqr(std::fmax(t - l.len, 0.0f)) + sqr(std::fmin(t, 0.0f))), R = mix(0.0076f, 0.0062f, f) * (1.0f - 0.60f * step01(0.72f, 1.0f, f)), h = (r - R) * 0.80f;
		if (h < d && fib) *fib = V(da * 420.0f + 9.0f * j, t * 9.0f, db * 420.0f);
		d = smin(d, h, 0.0016f); j++;
	}
	return d;
}
static float limbs(v3 p, on_cord* on) {                                               // 根、枝桩、丫杈、绳、枯枝
	on_cord o = cords(p, 0.26f); *on = o;
	if (o.which < 0) return o.d;
	const cord& k = CORDS[o.which];
	float e = o.d; const int n = (int)k.p.size();
	if (k.kind == 12) return k.seed == 53 ? smin(e, tuft(p), 0.005f) : e;
	if (o.r > 0.03f) e -= 0.30f * o.r * gn(V(std::cos(o.around) * 1.8f + o.which, o.along * 3.4f, std::sin(o.around) * 1.8f), 641);
	v3 dir = norm(k.p[n - 1] - k.p[n - 2]); float past = dot(p - k.p[n - 1], dir);
	if (past > -0.16f && len(p - k.p[n - 1]) < k.r[n - 1] * 2.5f + 0.05f) {
		if (k.kind == 14) e = smax(e, past + 0.30f * dot(p - k.p[n - 1], norm(V(0.2f, 1.0f, 0.4f))) + 0.010f * facets(p, 0.05f, 643), 0.006f);          // 斧子砍的
		else if (k.kind == 15) {                                                      // 扯断的：先弯，一边的木丝撕起来老长，另一边齐着断
			v3 g = p - k.p[n - 1], side = norm(cross(dir, V(0.3f * (k.seed % 5) - 0.6f, 0.2f, 1.0f))), other = cross(dir, side); const float R = k.r[n - 1];
			float a = dot(g, side) / R, b = dot(g, other) / R;
			float sliver = std::fabs(gn(V(a * 2.1f + k.seed, 0.5f, b * 2.1f), 642)) * 1.6f, tall = R * (0.45f * a + 1.25f * step01(0.05f, 0.75f, a + 0.35f * gn(V(a * 1.5f, 3.5f, b * 1.5f + k.seed), 645)) * (0.35f + sliver) + 0.14f * gn(V(a * 5.0f, 1.5f, b * 5.0f), 646));
			e = smax(e, (past + 0.8f * R - tall) * 0.50f, 0.003f);
		}
	}
	return e;
}
static float wood(v3 p, int* kind, on_cord* on, float* bare, float* limb = nullptr) {
	float d = trunk(p); *bare = d;
	*kind = 0;
	float e = limbs(p, on);
	if (limb) *limb = e;
	if (on->which >= 0) {
		int k = CORDS[on->which].kind;
		if (e < d) *kind = 1 + on->which;
		d = smin(d, e, k == 10 || k == 14 ? 0.060f : (k == 15 && CORDS[on->which].seed < 30 ? 0.030f : (k == 13 || k == 15 ? 0.005f : 0.0015f)));
	}
	return d;
}
// 捆在树干上的麻绳：绕了五圈，疏密不匀。当中一圈、末了一圈松了，在树肚子底下耷拉着，跟木头隔开一指宽
static const float WRAP0 = 1.100f; static const int TURNS = 5;
static const float WX[TURNS + 1] = {0.000f, 0.038f, 0.106f, 0.143f, 0.181f, 0.256f};          // 每绕一圈往右挪到哪儿
// 绳绷着，不往木头的缝里陷：照磨圆了的树干绕，离多远都是顺的
static float hull(v3 p) {
	const tim q = frame(p); const float r = std::sqrt(q.a * q.a + q.b * q.b), c = q.a / (r + 1e-4f), s = q.b / (r + 1e-4f);
	const float d = r - stout(p.x) * (1.0f + 0.080f * gn(V(c * 1.3f, p.x * 0.55f, s * 1.3f), 604)) - 0.018f * barked(q);
	return smax(d, p.y - face_y(p) + 0.006f, 0.050f);
}
static float rope(v3 p, float* along, float* phi) {
	*along = 0; *phi = 0;
	if (p.x < WRAP0 - 0.07f || p.x > WRAP0 + WX[TURNS] + 0.09f || std::hypot(p.y - mid_y(p.x), p.z - mid_z(p.x)) > stout(p.x) + 0.26f) return 0.2f;
	const float dw = hull(p); if (dw < -0.06f) return 0.2f;
	const float a = std::atan2(p.y - mid_y(p.x), p.z - mid_z(p.x)); float best = 0.2f;
	for (int n = 0; n <= TURNS; n++) {
		float s = n + a * 0.15915494f; if (s < -0.02f || s > TURNS + 0.02f) continue;                      // s：绕到第几圈了
		s = clampf(s, 0.0f, TURNS); const int i = std::min((int)s, TURNS - 1); const float u = s - i;
		const float slack = bell(s - 1.74f, 0.17f), loose_ = bell(s - 4.76f, 0.19f);
		const float x = WRAP0 + mix(WX[i], WX[i + 1], u * u * (3.0f - 2.0f * u)) + 0.007f * gn(V(s * 2.3f, 0.5f, 0.5f), 651) + 0.030f * slack + 0.030f * loose_;
		const float up = dw - 0.0145f - 0.070f * slack - 0.092f * loose_ - 0.004f * std::fmax(gn(V(s * 3.1f, 4.5f, 0.5f), 652), 0.0f), dx = (p.x - x) * 0.97f, d = std::sqrt(up * up + dx * dx) - 0.0185f;
		if (d < best) { best = d; *along = s * 2.1f; *phi = std::atan2(up, dx); }
	}
	return best;
}
static float base(v3 p) {
#ifdef ONLY_ROPE
	on_cord r; return limbs(p, &r);
#endif
	int k; on_cord o; float bare, d = wood(p, &k, &o, &bare), a, f;
	d = std::fmin(d, rope(p, &a, &f));
	if (p.x < -2.9f) d = smin(d, clod(p), 0.012f);
	return std::fmin(d, blocks(BLOCK, p, nullptr, nullptr));
}
extern "C" void prepare() {
	if (form_only(base)) return;
#ifdef ONLY_ROPE
	fill(G, BOX.lo, BOX.hi, 0.0024f, [](v3 p) { return base(p); }, 2.4f);
	redistance(G, 5);
	return;
#endif
	fill(G, BOX.lo, BOX.hi, 0.0062f, [](v3 p) { return base(p); }, 2.4f);
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
struct hit { float d; int kind, id; v3 e; float over, knit = 0.0f; };
static thread_local hit AT;
static thread_local on_cord ON;
static thread_local float RA, RF;
// 0 树干，1 根枝丫杈，2 麻绳，3 石头，4 土
static hit nearest(v3 p) {
#ifdef ONLY_ROPE
	const float only = limbs(p, &ON); RA = ON.along; RF = ON.around; return {only, 2, std::max(ON.which, 0), p, 0.0f};
#endif
	int k; float bare, limb, d = wood(p, &k, &ON, &bare, &limb), r = rope(p, &RA, &RF);
	hit h = {d, k ? 1 : 0, k - 1, p, k ? 1.0f : 0.0f};
	if (k && CORDS[k - 1].kind == 12) { h.kind = 2; if (d <= r) { RA = ON.along; RF = ON.around; } }
	else if (ON.which >= 0 && CORDS[ON.which].kind != 12) {                              // 枝子从树干里长出来的地方：两种皮慢慢换过去，over = 几成是枝子
		h.over = step01(-0.022f, 0.022f, bare - limb + 0.012f * gn(p * 24.0f, 681)) * (bare < 0.03f ? step01(0.10f, 1.3f * ON.r, ON.along) : 1.0f);          // 枝子埋在树干里的那一头不算
		h.kind = h.over > 0.0f ? 1 : 0;
		h.knit = bell(bare - limb, 0.045f) * step01(0.015f, 0.030f, ON.r) * step01(0.07f, 0.03f, bare);
	}
	if (r < h.d) h = {r, 2, -1, p, 9};
	if (p.x < -2.9f) { float c = clod(p); if (c < h.d - 0.003f) h = {c, 4, -1, p, 9}; }
	int w; v3 e; float b = blocks(BLOCK, p, &w, &e); if (w >= 0 && b < h.d) h = {b, 3, w, e, 9};
	return h;
}
static float bed(v3 p) { return p.y; }
static float fresh(v3) { return 0.0f; }
static const crack CRACK[] = {{V(1, 0, 0), 99.0f, 0.0f, 0.0f, 1}};
static const seam SEAM[] = {{9.0f, 0.014f, 0.015f, 171}};
static float crown(v3) { return 0.0f; }
static float sore(v3) { return 0.4f; }
static const float LOW = 0.03f, FILM = 0.5f, PITS = 0.5f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define FOOT(p) 0.2f
#define OWN_SKIN
#include "limestone.hpp"
static float damp_at(v3 p, const tim& q) {
	float water = step01(-0.50f, -0.92f, p.y), under = 0.62f * step01(-0.10f, -0.85f, q.b / (std::sqrt(q.a * q.a + q.b * q.b) + 0.001f));
	float hole = 0.9f * step01(0.10f, 0.0f, hollow(p)), drip = 0.85f * bell(p.x + 2.26f + 0.03f * gn(V(p.y * 5.0f, 0, 0), 661), 0.10f) * step01(-0.05f, -0.16f, p.y);
	float tie = 0.8f * bell(p.x - 1.22f, 0.20f) * step01(-0.10f, -0.30f, p.y);
	return std::fmax(std::fmax(water, under), std::fmax(std::fmax(hole, drip), tie));
}
static inline float on_top(v3 p) { return step01(-0.030f, -0.012f, p.y - face_y(p)); }
static float trunk_skin(v3 p, float d) {
	tim q = frame(p);
	float top = on_top(p), bk = barked(q) * (1.0f - top);
	if (top > 0.0f) {                                                                 // 劈平的面露着年轮，脚踩的当中磨光
		float worn = walked(q), r = ringr(q);
		return d + top * ((0.0042f - 0.0026f * worn) * (1.0f - hard(r, RINGW)) + 0.0010f * gn(V(q.a * 170.0f, q.t * 5.0f, q.b * 170.0f), 523) + 0.0038f * (1.0f - worn) * step01(0.05f, 0.0f, std::fabs(gn(V(q.a * 48.0f, q.t * 1.5f, 0.5f), 525))));
	}
	float w = wood_skin(p, d);
	return bk > 0.0f ? mix(w, d + 0.0030f * gn(V(q.a * 60.0f, q.t * 14.0f, q.b * 60.0f), 627) - 0.0040f * chips(V(q.a, q.t * 0.6f, q.b), 0.035f, 628), bk) : w;
}
// 根、枝子跟树干长在一起的那一圈：两边的丝在这儿拧到一处，顺着根往外走。不能让两种丝叠着，会织成席子
static float knit_grain(v3 p) {
	const cord& k = CORDS[ON.which]; const v3 ax = norm(k.p[1] - k.p[0]), q = p - ax * dot(p, ax);
	return gn(q * 34.0f + ax * (dot(p, ax) * 2.2f), 683) + 0.5f * gn(q * 88.0f + ax * (dot(p, ax) * 5.0f), 684);
}
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	AT = nearest(p);
	if (AT.kind == 3) return rock_skin(p);
	if (AT.kind == 2) {
		v3 f; if (p.y < T3[4].y && p.x > 1.40f && AT.id >= 0 && CORDS[AT.id].seed == 53 && tuft(p, &f) < ON.d + 0.004f * gn(p * 90.0f, 674)) return d - 0.0022f * gn(f, 673);          // 散开的那一把：一根一根的麻丝
		return d - 0.0036f * std::fabs(std::sin(RA * 62.0f + RF * 1.0f)) + 0.0012f * gn(V(RA * 260.0f, RF * 3.0f, 0.5f), 671) + 0.0010f;
	}
	if (AT.kind == 4) return d - 0.0075f * fbm(p * 15.0f, 4, 315, 0.60f) - 0.0040f * std::fmax(-chips(p, 0.030f, 311), 0.0f);
	if (AT.kind == 1 && AT.over >= 1.0f && AT.knit <= 0.0f) return bark_skin(d, ON);
	const float t = trunk_skin(p, d), u = AT.kind == 1 ? mix(t, bark_skin(d, ON), AT.over) : t;
	return AT.knit > 0.0f && AT.kind < 2 ? mix(u, d - 0.0042f * knit_grain(p), sat(1.6f * AT.knit) * (1.0f - on_top(p))) : u;
}
static Paint blend(Paint a, Paint b, float t) { return {mix(a.alb, b.alb, t), mix(a.rough, b.rough, t), mix(a.damp, b.damp, t)}; }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	AT = nearest(p);
	if (AT.kind == 3) { Paint c = rock_paint(p, n, flow, ao, cave, edge); c.alb = c.alb * BLOCK[AT.id].tone * 0.8f; return c; }
	if (AT.kind == 2) {
		float t = 0.235f * (1.0f + 0.35f * gn(p * 30.0f, 672) + 0.25f * gn(V(RA * 260.0f, RF * 3.0f, 0.5f), 671)) * (0.55f + 0.55f * std::fabs(std::sin(RA * 62.0f + RF))) * mix(1.0f, 0.35f, cave);
		return {V(1.06f, 1.0f, 0.88f) * t, 0.93f, 0.45f};
	}
	float wet = step01(-0.62f, -0.92f, p.y);
	Paint c;
	if (AT.kind == 4) { float t = 0.092f * (1.0f + 0.40f * fbm(p * 5.0f, 3, 321) + 0.22f * gn(p * 46.0f, 323)) * (1.0f + 0.7f * edge) * mix(1.0f, 0.5f, cave); c = {V(1.12f, 1.0f, 0.84f) * t, 0.93f, 0.60f}; }
	else {
		Paint limb{}; const float w = AT.kind == 1 ? AT.over : 0.0f;
		if (w > 0.0f) { limb = bark_paint(p, ON, cave, edge); int k = CORDS[ON.which].kind; if (k >= 13) limb.alb = limb.alb * 1.45f; if (CORDS[ON.which].seed == 23) limb.alb = limb.alb * 1.2f; }
		tim q = frame(p);
		c = wood_paint(p, n, flow, cave, edge);
		float top = on_top(p) * step01(0.4f, 0.8f, n.y), bk = barked(q) * (1.0f - top);
		if (bk > 0.0f) {
			float g = 1.0f + 0.35f * gn(V(q.a * 40.0f, q.t * 9.0f, q.b * 40.0f), 629) + 0.7f * edge;
			c = blend(c, {V(1.05f, 1.0f, 0.90f) * (0.115f * g * mix(1.0f, 0.25f, cave)), 0.95f, 0.40f}, bk);
		}
		if (top > 0.0f) {
			float worn = walked(q), h = hard(ringr(q), RINGW), film = step01(-0.10f, 0.35f, gn(V(p.x * 2.3f, 0, p.z * 5.0f), 662));
			float t = 0.200f * (0.65f + 0.55f * h) * (1.0f + 0.3f * gn(V(q.a * 150.0f, q.t * 4.0f, 0), 531)) * mix(1.0f, 0.4f, cave) * (1.0f + 0.5f * edge);
			c = blend(c, {V(1.03f, 1.0f, 0.93f) * t, mix(0.80f, 0.50f, std::fmax(worn, 0.6f * film)), 0.35f + 0.55f * film}, top);
		}
		if (w > 0.0f) c = blend(c, limb, w);
		if (AT.knit > 0.0f) { float t = 0.235f * (1.0f + 0.42f * knit_grain(p)) * (1.0f + 0.6f * edge) * mix(1.0f, 0.25f, cave); c = blend(c, {V(1.02f, 1.0f, 0.93f) * t, 0.88f, 0.42f}, sat(1.6f * AT.knit) * (1.0f - on_top(p))); }
	}
	// 泡在水里的那一截：水线上一圈黑的，往上洇
	c.alb = c.alb * mix(1.0f, 0.45f, wet); c.damp = std::fmax(c.damp, 0.9f * wet); c.rough = mix(c.rough, 0.60f, wet);
	return c;
}
#include "kernels.hpp"
