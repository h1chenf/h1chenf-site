// 滑下去的石阶：底下的泥坡走了，踏步的大石板一块一块往下溜，像瓦一样一块压着一块停在坡脚。上头两级还在原处，第二级底下已经空了。四米下去两米。
// 谁做的：山脚村子的人，拿崖上起下来的薄石板铺的，底下没垒石头，直接坐在泥上。怎么坏的：年年雨水泡，泥先走，石板跟着走；中间露出一道刚刮出来的泥疤，一条一条全是石板拖过去的印子。
// 影子：左边两级平平的，当中空一截光溜溜的斜坡，右边五块板子歪着往右下排下去，一块搭一块，缝里是黑的；坡脚前头还有一块断了角的，自己滑得最远。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define ROUND
#include "strand.hpp"
#define FLOOR_Y -2.60f
#define PLUG 0.10f
#define GULLY 0.4f
#define NICKS 160
static const float LEN = 4.0f, RISE = -2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -2.84f, -1.16f}, {4.04f, 0.15f, 2.02f}};
static const int VAR = 39;
static const float CELL = 0.0066f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.155f,  0.003f, 0.010f, -0.010f,  0.00f,  0.04f},
	{3.68f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.010f, 0.03f, 0.00f},
	{0.34f, 0.52f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.66f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 滑下去的五块，从坡脚往上数：半长、半厚、往右歪多少、右头搭在底下那块的哪儿（离那块正中多远）、前后半长、前后挪了多少、左右转、前后倒
static const int NT = 5;
static const float T[NT][8] = {
	{0.370f, 0.074f, 0.155f, 0.00f, 0.960f, -0.030f, -0.040f, 0.030f},
	{0.345f, 0.082f, 0.262f, 0.03f, 0.880f,  0.205f,  0.150f, 0.052f},          // 这块往镜头这边窜出来一截，还拧了一点
	{0.392f, 0.066f, 0.128f, -0.02f, 0.985f, -0.045f, -0.052f, 0.034f},
	{0.352f, 0.078f, 0.225f, 0.01f, 0.930f,  0.070f,  0.066f, 0.046f},
	{0.372f, 0.070f, 0.318f, -0.03f, 0.955f, -0.055f, -0.030f, 0.040f},
};
struct lie { float x, y, a; };
static lie AT_[NT];
static std::vector<block> make() {
	std::vector<block> q;
	// 还在原处的两级；第二级右头悬空，已经往下耷拉了
	q.push_back({V(0.625f, -0.258f, -0.015f), V(0.222f, 0.088f, 1.000f),  0.014f, 0.022f, -0.012f, 4201, 0.36f, 1, 0, 0.98f, 0.022f, 0.03f, 0.012f, 0});
	q.push_back({V(1.015f, -0.438f, 0.020f), V(0.262f, 0.080f, 0.965f), -0.022f, 0.030f, -0.075f, 4202, 0.40f, 2, 0, 0.92f, 0.022f, 0.03f, 0.014f, 0});
	// 从坡脚往上一块一块码：每块的右下角搁在底下那块的面上
	float px = 3.625f, py = RISE + 0.006f;
	for (int i = 0; i < NT; i++) {
		const float L = T[i][0], h = T[i][1], a = T[i][2], c = std::cos(a), s = std::sin(a);
		if (i) { const float A = T[i - 1][2], u = T[i][3], H = T[i - 1][1]; px = AT_[i - 1].x + u * std::cos(A) + H * std::sin(A); py = AT_[i - 1].y - u * std::sin(A) + H * std::cos(A) - 0.004f; }
		AT_[i] = {px - L * c + h * s, py + L * s + h * c, a};
		q.push_back({V(AT_[i].x, AT_[i].y, T[i][5]), V(L, h, T[i][4]), T[i][6], T[i][7], -a, 4210 + i, 0.38f + 0.14f * rnd1(i, 4231), 1 + (i * 7) % 3, 0, 0.90f + 0.14f * rnd1(i, 4232), i == 2 ? 0.0f : 0.018f, 0.0f, i % 2 ? 0.016f : 0.011f, i == 2 ? 0.34f : 0.0f});
	}
	// 坡脚前头：滑得最远的一块，断了一个角，斜扎在泥里；一块薄的压在它底下；第二级底下原先垫的毛石，松了两块
	q.push_back({V(2.500f, -1.720f, 1.400f), V(0.365f, 0.068f, 0.285f), 0.420f, 0.240f, -0.480f, 4221, 0.46f, 3, 0, 0.98f, 0, 0.0f, 0.014f, 0});
	q.push_back({V(3.060f, -2.020f, 1.400f), V(0.260f, 0.056f, 0.230f), -0.350f, 0.160f, -0.170f, 4222, 0.60f, 3, 0, 0.84f, 0, 0.0f, 0.012f, 0});
	q.push_back({V(0.700f, -0.468f, 0.690f), V(0.190f, 0.115f, 0.220f), 0.120f, 0.040f, -0.070f, 4223, 0.82f, 2, 0, 0.56f, 0, 0, 0.014f, 0});
	q.push_back({V(0.930f, -0.640f, 0.640f), V(0.150f, 0.095f, 0.200f), -0.260f, 0.060f, -0.240f, 4224, 0.86f, 2, 0, 0.52f, 0, 0, 0.012f, 0});
	q.push_back({V(1.330f, -0.905f, 0.990f), V(0.098f, 0.062f, 0.085f), 0.500f, 0.100f, -0.420f, 4225, 0.90f, 2, 0, 0.62f, 0, 0, 0, 0});
	q.push_back({V(1.760f, -1.190f, 1.120f), V(0.135f, 0.070f, 0.100f), -0.400f, 0.140f, -0.360f, 4226, 0.88f, 1, 0, 0.60f, 0, 0, 0.012f, 0});
	q.push_back({V(3.420f, -2.290f, 1.190f), V(0.110f, 0.060f, 0.086f), 0.700f, 0.080f, -0.160f, 4227, 0.90f, 2, 0, 0.58f, 0, 0, 0, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size(), TREADS = 2 + NT;
// 泥坡：石板底下那条线，左头接第二级底下，右头钻到坡脚的路底下
static inline float under(float x) {
	static const float P[][2] = {{0.40f, -0.36f}, {0.86f, -0.52f}, {1.02f, -0.600f}, {1.24f, -0.650f}, {1.58f, -0.905f}, {1.90f, -1.055f}, {2.24f, -1.290f}, {2.58f, -1.515f}, {2.92f, -1.705f}, {3.24f, -1.945f}, {3.62f, -2.110f}, {4.20f, -2.160f}};
	const int n = sizeof(P) / sizeof(P[0]); if (x <= P[0][0]) return P[0][1];
	for (int i = 1; i < n; i++) if (x < P[i][0]) return mix(P[i - 1][1], P[i][1], step01(0.0f, 1.0f, (x - P[i - 1][0]) / (P[i][0] - P[i - 1][0])) * 0.5f + 0.5f * (x - P[i - 1][0]) / (P[i][0] - P[i - 1][0]));
	return P[n - 1][1];
}
static inline float scar(float x, float z) { x += 0.16f * gn(V(z * 1.7f, 0.5f, x * 0.6f), 4244) + 0.05f * gn(V(z * 6.0f, 0.5f, 1.5f), 4240); return step01(1.10f, 1.40f, x) * step01(1.98f, 1.62f, x); }          // 刚刮出来的那一截
// 拖痕：石板底下的棱刮出来的几道，宽窄深浅都不一样，刮着刮着就没了；不是一排梳子印
static float drag(float x, float z) {
	static const float R[7][4] = {{0.84f, 0.085f, 0.034f, 0.0f}, {0.60f, 0.040f, 0.016f, 0.4f}, {0.37f, 0.120f, 0.042f, 0.1f}, {0.06f, 0.035f, 0.014f, 0.5f}, {-0.16f, 0.070f, 0.026f, 0.2f}, {-0.47f, 0.100f, 0.030f, 0.0f}, {-0.78f, 0.045f, 0.018f, 0.3f}};
	float r = 0.0f; const float w = z + 0.07f * (x - 1.3f);
	for (int i = 0; i < 7; i++) { const float c = w - R[i][0] - 0.06f * gn(V(x * 1.5f, i * 3.0f, 0.5f), 4245), on = step01(1.14f + 0.5f * R[i][3], 1.30f + 0.5f * R[i][3], x) * (0.55f + 0.9f * gn(V(x * 2.4f, i * 5.0f, 1.5f), 4246) + 0.45f); r += -R[i][2] * std::fmax(on, 0.0f) * bell(c, R[i][1]) + 0.35f * R[i][2] * std::fmax(on, 0.0f) * bell(std::fabs(c) - 1.9f * R[i][1], 0.6f * R[i][1]); }
	return r;
}
static float mud_y(float x, float z) {
	const float lump = 0.050f * gn(V(x * 1.7f, 0.5f, z * 1.5f), 4241) + 0.024f * gn(V(x * 4.4f, 0.5f, z * 4.0f), 4242) + 0.007f * gn(V(x * 14.0f, 0.5f, z * 14.0f), 4243), bare = scar(x, z);
	const float t = std::fmax(z - 0.90f - 0.14f * gn(V(x * 1.3f, 0.5f, 2.5f), 4249) - 0.16f * bell(x - 2.75f, 0.55f), 0.0f);
	const float shove = 0.130f * bell(x - 2.98f, 0.42f) * bell(z - 1.52f, 0.20f) * (1.0f + 0.5f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 4251));          // 坡脚前头让石板推起来的一道泥棱
	return under(x) + mix(lump, drag(x, z) + 0.30f * lump, bare) - 0.36f * t - 0.26f * t * t + shove - 0.05f * step01(-0.62f, -1.05f, z) * bare;
}
// 前头到了坎边，往下是一面塌断的土壁：不是淌下来的，是一块一块掰断的，断面一片一片，陡，背着光，几乎全黑。坡脚往右伸出一个小台子，滑得最远的两块石板搁在上头
static inline float brow(float x, float y) {
	const float out = std::fmax(step01(1.95f, 2.42f, x) * step01(3.95f, 3.50f, x), 0.46f * step01(0.92f, 0.47f, x));          // 左头跟路底下的土接平
	return mix(0.985f, 1.60f, out) + 0.060f * gn(V(x * 2.2f, 0.5f, 6.5f), 4250) + 0.045f * gn(V(x * 6.0f, y * 2.0f, 6.5f), 4252);
}
static float mud(v3 p) {
	const float b = brow(p.x, p.y), top = (p.y - mud_y(p.x, p.z)) * 0.78f, drop = std::fmax(mud_y(p.x, b) - p.y, -0.2f);
	const float broken = 0.085f * facets(V(p.x, p.y * 0.8f, p.z), 0.230f, 4253) + 0.036f * facets(p, 0.090f, 4254) + 0.030f * gn(V(p.x * 2.6f, p.y * 2.6f, 0.5f), 4255);
	const float clod = (0.030f * facets(V(p.x, p.y * 0.8f, p.z), 0.120f, 4256) + 0.012f * facets(p, 0.048f, 4257)) * (1.0f - 0.85f * scar(p.x, p.z) * step01(1.02f, 0.90f, p.z));          // 小台子上是一块一块的碎土，不是化开的稀泥
	return smax(top + clod, (p.z - b - 0.16f * drop + broken * step01(0.47f, 0.80f, p.x)) * 0.90f, 0.022f);
}
// 第二级底下撕断的草根，耷拉在泥疤上
static const v3 R1_[] = {V(1.12f, -0.560f, 0.86f), V(1.235f, -0.640f, 0.90f), V(1.300f, -0.745f, 0.93f), V(1.330f, -0.830f, 0.92f)}, R2_[] = {V(1.10f, -0.565f, 0.62f), V(1.250f, -0.655f, 0.66f), V(1.375f, -0.755f, 0.63f)}, R3_[] = {V(1.13f, -0.560f, 0.34f), V(1.245f, -0.645f, 0.30f), V(1.335f, -0.720f, 0.36f), V(1.420f, -0.785f, 0.33f)},
	R4_[] = {V(1.06f, -0.580f, 0.97f), V(1.130f, -0.690f, 1.04f), V(1.150f, -0.820f, 1.06f)}, R5_[] = {V(1.12f, -0.560f, 0.05f), V(1.260f, -0.660f, 0.02f), V(1.360f, -0.735f, 0.06f)}, R6_[] = {V(1.11f, -0.560f, -0.35f), V(1.240f, -0.640f, -0.31f), V(1.330f, -0.715f, -0.36f)};
static const strand STRAND[] = {{R1_, 4, 0.0100f, 0.003f, 11, 21}, {R2_, 3, 0.0085f, 0.003f, 11, 22}, {R3_, 4, 0.0075f, 0.002f, 11, 23}, {R4_, 3, 0.0090f, 0.003f, 11, 24}, {R5_, 3, 0.0080f, 0.003f, 11, 25}, {R6_, 3, 0.0085f, 0.003f, 11, 26}};
static const bool STRUNG = (string_up(STRAND, 6), true);
static float dig(v3) { return 0.30f; }
static float cut(v3 p) { return p.x > 0.42f && p.x < 3.72f ? std::fmax(std::fmax(under(p.x) - 0.16f - p.y, 0.46f - p.x), p.x - 3.70f) : 9.0f; }
static float extra(v3 p, int* k) {
	const on_cord o = cords(p); float d = o.d; *k = 10;
	const float m = smax(mud(p), std::fmax(0.45f - p.x + 0.55f * (p.z - 0.95f) + 0.10f * facets(p, 0.170f, 4258), p.x - 3.86f), 0.03f); if (m < d) { d = m; *k = 40; } return d;
}
#include "way.hpp"
static float soil_near(v3 p) { return std::fmin(earth(p), mud(p)); }
static float trodden(v3) { return 0.0f; }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.08f, 0.44f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.56f, 0.020f, -0.17f, -0.42f, 1}, {1, 1.10f, 0.026f, -0.36f, -0.62f, 2}, {1, 2.42f, 0.024f, -1.20f, -1.52f, 3}, {1, 3.12f, 0.028f, -1.62f, -1.92f, 4}};
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int k) {
	if (k == 10) { const on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
	// 碎土：一粒一粒，夹着小石子；刮过的地方平一些，只有几丝淡淡的拖痕
	const float bare = scar(p.x, p.z) * step01(0.0f, 0.03f, mud_y(p.x, p.z) - p.y + 0.03f) * step01(0.05f, 0.0f, p.z - brow(p.x, p.y) + 0.05f);
	d += mix(1.0f, 0.45f, bare) * (0.0062f * fbm(p * 15.0f, 4, 4261, 0.60f) + 0.0040f * std::fmax(-chips(p, 0.032f, 4262), 0.0f)) + 0.0012f * bare * gn(V(p.x * 5.0f, p.y * 5.0f, p.z * 70.0f), 4263);
	const cell c = worley(p * 21.0f, 4265); if (rnd(c.id) < 0.20f) d -= 0.0080f * step01(0.36f, 0.12f, c.f1 + 0.10f * chips(p, 0.030f, 4266));          // 泥里的小石子
	const cell b = worley(p * V(7.0f, 9.0f, 7.0f), 4267); if (rnd(b.id) < 0.26f) d -= 0.0260f * step01(0.34f, 0.20f, b.f1 + 0.16f * chips(p, 0.050f, 4268)) * step01(0.6f, 0.2f, bare);          // 拳头大的，露半个
	return d;
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) {
	if (k == 10) { const on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
	const float bare = scar(p.x, p.z), up = step01(0.35f, 0.80f, n.y), wet = mix(step01(-0.15f, 0.25f, gn(p * 3.6f, 4271)) * 0.6f, 0.72f, bare * up);
	float t = 0.044f * (1.0f + 0.32f * fbm(p * 5.0f, 3, 4272) + 0.20f * gn(p * 42.0f, 4273) + 0.5f * edge) * mix(1.0f, 0.42f, cave) * mix(1.25f, 0.95f, wet) * mix(0.62f, 1.0f, up);
	const cell b = worley(p * V(7.0f, 9.0f, 7.0f), 4267), c = worley(p * 21.0f, 4265);
	const float st = std::fmax(rnd(b.id) < 0.26f ? step01(0.35f, 0.24f, b.f1 + 0.10f * chips(p, 0.050f, 4268)) : 0.0f, rnd(c.id) < 0.20f ? step01(0.37f, 0.22f, c.f1) : 0.0f);
	v3 a = mix(V(1.08f, 1.0f, 0.88f) * t, V(0.105f, 0.103f, 0.098f) * (0.65f + 0.6f * rnd(mixh(b.id + 3))) * mix(0.55f, 1.0f, up) * mix(1.0f, 0.5f, cave), st);
	LEANING = 0.10f * step01(0.70f, 0.95f, n.y) + 0.42f * step01(0.05f, 0.65f, dot(n, norm(V(0.45f, 0.55f, -0.70f))));          // 土壁朝着逆光那几面别抢石板
	return {a, mix(0.96f, 0.80f, wet), mix(0.16f, 0.42f, wet)};
}
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < TREADS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - (p.x < 0.5f ? 0.0f : RISE); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x), under(p.x) + 0.20f) - 0.26f - 0.160f * (p.z + 1.1f) - p.y);          // 斜着切掉看不见的底
	}
}
