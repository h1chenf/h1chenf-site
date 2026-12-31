// 三块整石凿的石阶：一块石头上就凿好了三四级，三块接起来正好两米高。后来底下的土走了，三块各歪各的：头一块往后仰，当中那块往前栽，顶上那块没动；块跟块当中张开一掌宽的缝，拿石片塞着。人在山上凿的，一级高一级矮，差着三四厘米；年头久了棱全磨圆，三块接头的地方各崩掉一个角。
// 谁做的：采石头的人在山上就把踏步凿好，整块放下来，省得一级一级垒。怎么坏的：石头太沉，土托不住。当中那块让自己压裂了，右下角崩下来一大块，躺在坡脚。
// 影子：三段小锯齿，一段仰、一段俯、一段平，当中两道黑缝。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define PLUG 0.30f
#define GULLY 0.6f
#define NICKS 60
#define HUSH_ROCK 1
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.78f}};
static const int VAR = 64;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.39f, -0.13f, 0.98f, 0.150f,  0.003f, 0.010f, -0.008f,  0.00f, 0.03f},
	{3.72f, 3.99f, -0.12f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.34f, 0.40f, -1.02f, -0.17f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.16f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 三块石头：头一级的脚在哪儿、歪多少、几级、一级多长多高、前后到哪儿、往下多深
struct monolith { float x, y, tilt; int n; float run, rise, z0, z1, deep; int seed; };
static const monolith H[3] = {
	{0.392f, -0.016f,  0.072f, 3, 0.298f, 0.176f, -1.040f, 1.020f, 0.470f, 71},
	{1.336f,  0.572f, -0.058f, 4, 0.297f, 0.184f, -1.000f, 1.115f, 0.500f, 72},
	{2.574f,  1.258f,  0.010f, 4, 0.284f, 0.183f, -1.050f, 0.995f, 0.520f, 73},
};
static inline v3 in_stone(v3 p, int k) { const monolith& m = H[k]; const float c = std::cos(m.tilt), s = std::sin(m.tilt), x = p.x - m.x, y = p.y - m.y; return V(c * x + s * y, -s * x + c * y, p.z); }
static inline int which_stone(v3 p) { return p.x - 0.05f * (p.y - 0.5f) < 1.300f ? 0 : p.x + 0.055f * (p.y - 1.2f) < 2.555f ? 1 : 2; }
static const float UP[3][4] = {{0.148f, 0.346f, 0.528f, 0.0f}, {0.208f, 0.366f, 0.566f, 0.736f}, {0.160f, 0.366f, 0.530f, 0.732f}};          // 一级一级的踏面多高：高矮不匀
static inline float line_(int k, float x) { const monolith& m = H[k]; return UP[k][(int)clampf(std::floor(x / m.run), 0.0f, m.n - 1.0f)]; }          // 石头自己的坐标里，踏面多高
static inline float tread_wear(float z) { return bell(z - 0.03f, 0.44f); }
// 一级一级让脚磨成什么样：正中在哪儿、多宽、多狠。人上台阶不是级级都踩在一个地方，有几级几乎没磨
static const float FEET[3][4][3] = {{{0.10f, 0.40f, 0.90f}, {-0.12f, 0.50f, 0.55f}, {0.06f, 0.36f, 1.10f}, {0, 1, 0}}, {{0.20f, 0.46f, 0.45f}, {-0.04f, 0.34f, 1.15f}, {0.14f, 0.52f, 0.70f}, {-0.18f, 0.38f, 0.40f}}, {{0.02f, 0.42f, 1.05f}, {0.22f, 0.34f, 0.60f}, {-0.10f, 0.48f, 0.85f}, {0.08f, 0.40f, 0.50f}}};
static inline float worn_at(float z, int k, int i) { return FEET[k][i][2] * bell(z - FEET[k][i][0], FEET[k][i][1]); }
static inline int step_of(int k, float x) { const monolith& m = H[k]; return (int)clampf(std::floor(x / m.run), 0.0f, m.n - 1.0f); }
// 接头的地方各崩一个角，深浅、朝向都不一样：正的是崩掉的那边
static float spall(v3 q, v3 w, v3 o, int k) {
	static const float C[5][8] = {{0, 0.862f, 0.500f, 0.930f, 0.60f, 0.46f, 0.65f, 0.26f}, {1, 0.045f, 0.180f, 1.010f, -0.52f, 0.44f, 0.73f, 0.22f}, {1, 1.140f, 0.700f, 1.000f, 0.68f, 0.30f, 0.67f, 0.28f}, {2, 0.055f, 0.120f, 0.880f, -0.62f, 0.38f, 0.68f, 0.24f}, {2, 0.620f, 0.560f, 0.915f, 0.26f, 0.60f, 0.76f, 0.30f}};
	float d = -9.0f;
	for (const auto& c : C) if ((int)c[0] == k) d = std::fmax(d, dot(w - V(c[1], c[2], c[3]), norm(V(c[4], c[5], c[6]))) + 0.034f * std::fmin(chips(q + o, c[7], 7137), 0.4f) + 0.010f * gn(q * 6.0f + o, 7138) + 0.004f * gn(q * 22.0f + o, 7139));
	return d;
}
static inline float bend(float t, int s) { const int k = int(std::floor(t)); const float f = t - k; return mix(rnd1(k, s), rnd1(k + 1, s), f) - 0.5f; }
static inline float split_(v3 q) { return q.x - 0.735f + 0.16f * (q.y - 0.2f) - 0.10f * (q.z - 1.0f) + 0.085f * bend(q.y * 4.7f, 7101) + 0.026f * bend(q.y * 17.0f + 2.0f * q.z, 7102); }          // 当中那块自己压出来的裂
// 石头自己的层：一层厚一层薄，有的探着有的缩着，一层里还崩掉几段。探着的那层，上沿磨成斜的（接得着天光），下沿是齐的（底下一道黑）
static float courses(float by, float x, int k) {
	static const float B[3][10] = {{-0.480f, -0.330f, -0.190f, -0.110f, 0.050f, 0.150f, 0.310f, 0.390f, 0.560f, 0.800f}, {-0.520f, -0.380f, -0.290f, -0.120f, 0.010f, 0.170f, 0.250f, 0.430f, 0.560f, 0.820f}, {-0.540f, -0.410f, -0.230f, -0.140f, 0.060f, 0.230f, 0.300f, 0.470f, 0.620f, 0.860f}};
	const float torn = 0.30f * gn(V(x * 5.0f, by * 7.0f, k * 3.0f), 7158) + 0.16f * gn(V(x * 13.0f, by * 17.0f, k * 3.0f), 7159);          // 崩口的边是毛的，不是拿尺子划的
	const auto out = [&](int j) { return 0.046f * (2.0f * rnd1(j + 10 * k, 7152) - 1.0f) + 0.032f * gn(V(x * 1.9f, j * 3.7f + k * 11.0f, 0.5f), 7153) - (0.040f + 0.040f * rnd1(j + 10 * k, 7160)) * step01(0.12f, 0.24f, gn(V(x * 2.3f + 0.9f * by, j * 5.3f + k * 7.0f, 1.5f), 7154) + 0.42f * torn); };
	int j = 0; while (j < 8 && by > B[k][j + 1]) j++;
	const float me = out(j); float r = me;
	if (j < 8) { const float up = out(j + 1), gap = B[k][j + 1] - by; if (up < me) r = mix(up, me, sat(gap / (0.018f + (0.30f + 0.35f * step01(-0.2f, 0.3f, gn(V(x * 3.1f, j * 2.9f, k * 5.0f), 7161))) * (me - up)))); }          // 上头那层缩着：我的上沿是斜的
	if (j > 0) { const float low = out(j - 1), gap = by - B[k][j]; if (low < me) r = std::fmin(r, mix(low, me, step01(0.0f, 0.011f, gap))); }                    // 底下那层缩着：我的下沿齐着断
	return r;
}
static float one(v3 p, int k) {
	const monolith& m = H[k]; const v3 q = in_stone(p, k); const float wide = m.n * m.run, tall = m.n * m.rise;
	const float rude = std::fmax(std::fmax(-q.x, q.x - wide), std::fmax(std::fmax(-m.deep - q.y, q.y - tall), std::fmax(m.z0 - q.z, q.z - m.z1)));
	if (rude > 0.20f) return rude - 0.13f;
	const v3 o = V(k * 7.3f, k * 3.1f, k * 5.7f), w = q + V(gn(q * 1.7f + o, 7111), gn(q * 1.7f + o, 7112), gn(q * 1.7f + o, 7113)) * 0.030f + V(gn(q * 6.0f + o, 7114), gn(q * 6.0f + o, 7115), gn(q * 6.0f + o, 7116)) * 0.007f;
	float top = 9.0f;
	for (int i = 0; i < m.n; i++) { const float wear = worn_at(q.z, k, i);                                        // 踏步：先凿直的，再让脚磨秃
		const float X = m.run * i + 0.010f * gn(V(q.z * 1.6f, i * 3.1f + k, q.y * 5.0f), 7117) + 0.004f * gn(V(q.z * 5.0f, i * 3.1f + k, q.y * 9.0f), 7118) - (UP[k][i] - q.y) * 0.06f;
		const float Y = UP[k][i] + 0.010f * gn(V(q.x * 1.8f, i * 1.7f + k, q.z * 2.0f), 7119) - 0.024f * wear * bell(q.x - X - 0.13f, 0.13f) - (0.016f + 0.018f * (2.0f * rnd1(i + 10 * k, 7156) - 1.0f)) * q.z;
		top = std::fmin(top, smax(X - q.x, q.y - Y, 0.026f + 0.030f * wear + 0.026f * step01(-0.1f, 0.35f, gn(V(q.z * 3.0f, i * 1.3f, k * 2.7f), 7120))));
	}
	const float by = w.y + 0.05f * w.x + 0.030f * gn(q * 1.4f + o, 7121);                                                          // 石头自己的层，跟着石头一起歪
	const float ply = -courses(by, q.x + 0.05f * gn(q * 3.1f + o, 7136), k);
	// 朝镜头那面没修过：劈下来是什么样就什么样，一大片一大片的
	const v3 u = V(q.x + 0.060f * gn(q * 2.6f + o, 7123), 1.25f * q.y + 0.060f * gn(q * 2.6f + o, 7134), 0.4f) + o;          // 一瓣一瓣崩下来的凹面，面跟面当中是棱
	const float front = m.z1 - 0.018f + 0.036f * gn(V(q.x * 1.6f, q.y * 2.0f, k * 3.1f + 0.4f), 7140) + 0.040f * std::fmin(chips(u, 0.52f, 7124), 0.45f) * step01(-0.50f, 0.10f, gn(V(q.x * 1.3f, q.y * 1.5f, k * 2.3f), 7147)) + 0.019f * std::fmin(chips(u, 0.21f, 7135), 0.45f) * step01(-0.20f, 0.30f, gn(V(q.x * 2.1f, q.y * 2.5f, k * 2.3f + 4.0f), 7148)) + 0.006f * std::fmin(chips(u, 0.080f, 7125), 0.4f) + 0.10f * step01(-0.10f, -0.45f, q.y);
	float d = std::fmax(w.z - front + ply, m.z0 - w.z);
	d = smax(d, std::fmax(-w.x + 0.05f * (q.y - 0.1f) * (k == 1 ? 1.0f : -0.4f), w.x - wide - 0.02f * (q.y - 0.3f)) + 0.5f * ply * step01(0.2f, 0.9f, q.z) + 0.018f * std::fmax(chips(V(0.3f, q.y, q.z) + o, 0.22f, 7126), 0.0f), 0.040f + 0.020f * step01(-0.1f, 0.3f, gn(q * 2.3f + o, 7155)));
	d = smax(d, -m.deep + 0.10f * gn(V(q.x * 1.5f, k * 2.0f, q.z * 1.5f), 7127) + 0.05f * chips(V(q.x, 0.4f, q.z) + o, 0.30f, 7128) - w.y, 0.05f);
	d = smax(d, top, 0.022f);
	d = smax(d, spall(q, w, o, k), 0.014f);
	d += (0.020f * std::fmax(chips(q + o, 0.090f, 7129), 0.0f) + 0.050f * std::fmax(chips(q + o, 0.230f, 7157) - 0.12f, 0.0f)) * step01(-0.12f, -0.02f, top) * step01(-0.14f, -0.02f, q.z - front);                 // 沿口磕掉的
	if (k == 1) {
		d = smax(d, 0.0080f + 0.012f * step01(0.35f, -0.35f, q.y) - std::fabs(split_(q)), 0.004f);                                             // 压裂的那道
		d = smax(d, dot(w - V(0.960f, -0.020f, 1.040f), V(0.66f, -0.40f, 0.635f)) + 0.045f * facets(q, 0.17f, 7130) + 0.020f * gn(q * 9.0f, 7131), 0.012f);          // 右下角崩掉的
	}
	if (k == 0) d = smax(d, dot(w - V(0.050f, 0.060f, 0.900f), V(-0.62f, 0.45f, 0.64f)) - 0.05f + 0.030f * facets(q, 0.14f, 7132), 0.012f);                         // 左上角磕掉的
	if (k == 2) d = smax(d, dot(w - V(0.100f, -0.330f, 0.960f), V(-0.60f, -0.62f, 0.50f)) + 0.035f * facets(q, 0.16f, 7133), 0.012f);
	return d;
}
static float trio(v3 p) { float d = 9.0f; for (int k = 0; k < 3; k++) d = std::fmin(d, one(p, k)); return d; }
static std::vector<block> make() {
	static const float B[][11] = {
		// 缝里塞的石片、底下垫的石头
		{1.292f, 0.330f, 0.960f, 0.028f, 0.090f, 0.075f, 0.10f, 0.05f, 0.05f, 0.74f, 2}, {1.306f, 0.055f, 0.930f, 0.040f, 0.070f, 0.090f, -0.15f, 0.10f, -0.20f, 0.68f, 2}, {1.286f, 0.500f, 0.300f, 0.026f, 0.050f, 0.110f, 0.05f, 0.0f, 0.12f, 0.80f, 2},
		{1.420f, 0.000f, 0.900f, 0.130f, 0.075f, 0.150f, 0.20f, 0.06f, -0.08f, 0.66f, 2}, {1.250f, -0.160f, 0.980f, 0.105f, 0.066f, 0.120f, -0.30f, 0.08f, 0.14f, 0.62f, 2},
		{2.552f, 1.000f, 0.940f, 0.030f, 0.105f, 0.080f, 0.08f, 0.05f, -0.04f, 0.72f, 2}, {2.560f, 0.700f, 0.920f, 0.044f, 0.080f, 0.090f, -0.20f, 0.10f, 0.22f, 0.66f, 2}, {2.548f, 1.190f, -0.200f, 0.026f, 0.050f, 0.130f, 0.0f, 0.0f, -0.10f, 0.80f, 2},
		{2.690f, 0.650f, 0.900f, 0.120f, 0.070f, 0.140f, -0.12f, 0.05f, 0.10f, 0.62f, 2}, {2.420f, 0.560f, 0.960f, 0.115f, 0.075f, 0.120f, 0.35f, 0.08f, -0.12f, 0.60f, 2},
		{0.560f, -0.545f, 0.960f, 0.140f, 0.070f, 0.130f, 0.15f, 0.06f, 0.06f, 0.62f, 2}, {0.900f, -0.430f, 0.980f, 0.115f, 0.075f, 0.120f, -0.25f, 0.08f, 0.10f, 0.64f, 2},
		// 崩下来的那一角，跟它的碎渣
		{1.560f, -0.300f, 1.360f, 0.255f, 0.150f, 0.185f, 0.62f, 0.26f, 0.34f, 0.78f, 3}, {1.140f, -0.545f, 1.460f, 0.110f, 0.066f, 0.090f, -0.50f, 0.12f, 0.16f, 0.70f, 2}, {1.930f, -0.080f, 1.280f, 0.085f, 0.055f, 0.070f, 0.40f, 0.16f, 0.30f, 0.66f, 2},
		{0.820f, -0.600f, 1.560f, 0.062f, 0.040f, 0.052f, 0.80f, 0.10f, 0.05f, 0.72f, 1}, {1.360f, -0.480f, 1.620f, 0.050f, 0.032f, 0.044f, -0.20f, 0.08f, 0.20f, 0.68f, 1},
	};
	std::vector<block> q; int id = 7150;
	for (const auto& b : B) { const int h = id - 7150; q.push_back({V(b[0], b[1], b[2]), V(b[3], b[4], b[5]), b[6], b[7], b[8], id++, 0.66f + 0.22f * rnd1(h, 7141), (int)b[10], 0, b[9], 0, h == 12 ? 0.06f : 0.0f, h % 3 == 0 ? 0.012f : 0.0f, 0}); }
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE; return 0.14f * step01(-0.85f, -0.60f, y) + 0.10f * gn(V(p.x * 1.7f, p.y * 1.7f, 0.5f), 7142) + 0.04f * gn(V(p.x * 5.0f, p.y * 5.0f, 0.5f), 7143); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return trio(p); }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p);
static float FRESH(v3 p) { const v3 q = in_stone(p, 1); const float c = dot(q - V(0.960f, -0.020f, 1.040f), V(0.66f, -0.40f, 0.635f)); return which_stone(p) == 1 ? 0.75f * step01(-0.075f, -0.045f, c) * step01(0.40f, 0.20f, q.y) * step01(0.45f, 0.60f, q.x) : 0.0f; }          // 新崩的茬浅一点
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static inline float bedding(v3 p) { const int k = which_stone(p); const v3 q = in_stone(p, k); return q.y + 0.05f * q.x + 0.030f * gn(q * 1.4f + V(k * 7.3f, k * 3.1f, k * 5.7f), 7121) + 3.0f * k; }
#define ROCK_BED(p) bedding(p)
// 离上沿多远：顺着一级一级的边量，级跟级之间不跳，不然水渍会在踏步底下断成一道直缝
static inline float below_edge(v3 p) { const int k = which_stone(p); const monolith& m = H[k]; const v3 q = in_stone(p, k); float d = -9.0f; for (int i = 0; i < m.n; i++) d = std::fmax(d, std::fmin(q.x - m.run * i + 0.02f, UP[k][i] - q.y)); return 2.4f * d; }
// 水痕只在朝镜头那面挂；踏步的立面斜着看过去，几道竖的就成了一排条纹
static inline float lip_(v3 p) { const int k = which_stone(p); return in_stone(p, k).z < H[k].z1 - 0.13f ? 9.0f : below_edge(p); }
#define ROCK_LIP(p) lip_(p)
#define STREAK_BEND(p) (0.055f * gn(V((p).x * 2.2f, (p).y * 4.0f, 0.7f), 7149) + 0.020f * gn(V((p).x * 7.0f, (p).y * 12.0f, 0.7f), 7151))
// 水从沿上往下挂的一缕一缕：老的那条在又大又平的脸上挂得太匀，像一排直条纹。这里歪着走，东一片西一片，好些地方没有
#define HANG(p) (gn(V(((p).x + 1.6f * STREAK_BEND(p)) * 13.0f, (p).y * 1.9f, ((p).z + 1.6f * STREAK_BEND(p)) * 13.0f), 221) * step01(-0.05f, 0.30f, gn(V((p).x * 1.1f, (p).y * 1.7f, (p).z * 1.1f), 7162)))
// 踏步的立面、踏面上一下一下的錾道，朝镜头那面没有
static inline float pecked(v3 p, v3 n) {
	const float on = step01(0.45f, 0.20f, std::fabs(n.z)); if (on <= 0) return 0.0f;
	const int k = which_stone(p); const v3 q = in_stone(p, k); if (spall(q, q, V(k * 7.3f, k * 3.1f, k * 5.7f), k) > -0.035f) return 0.0f; const float t = (q.x * 0.8f + q.y + 0.42f * q.z + 0.03f * gn(q * 2.3f, 7144)) / 0.026f + 1.3f * gn(q * 1.1f, 7145), f = t - std::floor(t);
	return on * 0.0030f * bell(f - 0.5f, 0.22f) * step01(-0.02f, 0.32f, gn(q * V(5.0f, 5.0f, 2.2f), 7146)) * (1.0f - 0.85f * tread_wear(q.z) * step01(0.5f, 0.8f, n.y));
}
#define ROCK_MARK(p, n) pecked(p, n)
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float foot_worn(v3 p) { const int k = which_stone(p); const v3 q = in_stone(p, k); return AT.kind == 4 ? std::fmin(worn_at(q.z, k, step_of(k, q.x)), 1.0f) : tread_wear(p.z); }
// 离脚踩的那一面往下多少：贴着踏面照实量；深处顺着一级一级的边慢慢变，不然每一级底下拖一道笔直的竖线
static float walk(v3 p) {
	if (AT.kind == 3) return -0.5f;
	if (AT.kind != 4) return p.y - ramp(p.x);
	const int k = which_stone(p); const v3 q = in_stone(p, k); const float t = line_(k, q.x + 0.015f) - q.y;
	return -mix(t, 1.5f * below_edge(p) * (1.0f / 2.4f), step01(0.10f, 0.26f, t));
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
