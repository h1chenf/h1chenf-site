// 路里头那半边，贰拾（泥路用）：后头坡上滑下来一舌泥，涌到路里头停住了，盖住半条路。没人铲，坡上的草皮跟着泥漂下来几块，歪在上头，草还活着。
// 谁做的：下了一个月的雨。怎么坏的：坡脚的土泡成了稀的，一天夜里整片往下走，走到平地没了劲，一舌压着一舌停下来。
// 影子：往里一道矮矮的坎，不是一条线，是三舌叠着，左边那舌伸得最远、最高也不到人小腿一半；上头几块撕开的草皮各歪各的，右边沿着泥舌淌出来一线水。
static const int VAR = 181;
#define INNER_MUD(x) 1.0f
#define VERGE_TOP 0.48f
#include "inner.hpp"
// 三舌泥：正中在哪儿、半宽、伸到哪儿（z）、后头多高、往哪边歪
struct tongue { float x, w, z, h, lean; };
static const tongue TON[3] = {{5.62f, 0.95f, -2.36f, 0.150f, -0.10f}, {2.86f, 1.42f, -1.80f, 0.205f, 0.16f}, {4.42f, 0.98f, -2.10f, 0.178f, 0.10f}};
static inline float ragged(float x, float z) { return 0.13f * gn(V(x * 1.5f, 0.5f, z * 1.8f), 18101) + 0.065f * gn(V(x * 4.2f, 0.5f, z * 4.8f), 18102) + 0.030f * gn(V(x * 11.0f, 0.5f, z * 12.0f), 18103); }
static inline float inside_(int k, float x, float z) { const tongue& t = TON[k]; const float run = t.z + 3.85f, v = (z + 3.85f) / run; return std::hypot((x - t.x - t.lean * v) / (t.w * (1.0f - 0.18f * v)), std::fmax(v, 0.0f)) + ragged(x, z) + 0.05f * gn(V(x * 2.0f, k * 3.1f, z * 2.0f), 18104); }      // 1 是边，往里小
// 一舌的面：边上陡陡地起来，往里慢慢高；面上几道横着的褶，是停下来的时候后头的还在推，断断续续
static inline float rise_(int k, float x, float z) {
	const float e = inside_(k, x, z); if (e >= 1.0f) return 0.0f;
	const float s = 1.0f - e, up = 0.30f * step01(0.0f, 0.10f, s) + 0.70f * step01(0.02f, 0.86f, s), a = x * 1.7f + k * 5.3f;
	const float fold = 0.022f * bell(s - 0.21f - 0.05f * gn(V(a, 0.5f, 0.5f), 18105), 0.055f) * step01(-0.15f, 0.20f, gn(V(a * 1.3f, 1.5f, 0.5f), 18106)) + 0.018f * bell(s - 0.40f - 0.06f * gn(V(a, 2.5f, 0.5f), 18107), 0.070f) * step01(-0.05f, 0.25f, gn(V(a * 1.2f, 3.5f, 0.5f), 18108)) - 0.016f * bell(s - 0.31f, 0.045f) * step01(0.0f, 0.3f, gn(V(a * 1.4f, 4.5f, 0.5f), 18109));
	return TON[k].h * up + fold;
}
static inline float mud_(float x, float z, float* edge = nullptr) {
	float y = 0.0f, e = 9.0f; for (int k = 0; k < 3; k++) { y = std::fmax(y, rise_(k, x, z)); e = std::fmin(e, inside_(k, x, z)); }
	if (edge) *edge = e;
	return y;
}
// 漂下来的草皮：在哪儿、大半宽、小半宽、转多少、多厚、往镜头歪多少、往右歪多少。草皮是黑的，一块别长过八十厘米，左右隔开半米往上；挨着摆，平时的镜头里就连成一道黑，横在人小腿后头
static const float SOD[6][8] = {{2.20f, -2.62f, 0.41f, 0.25f, 0.28f, 0.050f, 0.20f, -0.05f}, {3.46f, -2.22f, 0.21f, 0.15f, -0.60f, 0.042f, 0.26f, 0.13f}, {4.56f, -2.74f, 0.33f, 0.24f, 0.50f, 0.046f, 0.18f, 0.12f}, {6.06f, -2.96f, 0.33f, 0.17f, -0.32f, 0.044f, 0.18f, -0.08f}, {2.44f, -3.18f, 0.22f, 0.14f, 0.15f, 0.040f, 0.12f, 0.06f}, {1.12f, -2.12f, 0.13f, 0.10f, 0.90f, 0.044f, 0.10f, 0.14f}};
static inline float raft_(int k, float x, float z, float* lift) {      // 1 是草皮的边，往里小
	const float* s = SOD[k]; const float c = std::cos(s[4]), n = std::sin(s[4]), dx = x - s[0], dz = z - s[1], u = c * dx + n * dz, v = -n * dx + c * dz;
	float r = 0.0f; for (int i = 0; i < 6; i++) { const float a = (i + 0.8f * rnd1(i + 10 * k, 18151)) * 1.047f; r = std::fmax(r, (u / s[2] * std::cos(a) + v / s[3] * std::sin(a)) / (0.70f + 0.46f * rnd1(i + 10 * k, 18152))); }          // 撕下来的一块，有棱有角，不是圆饼
	r += 0.20f * gn(V(x * 3.6f, k * 2.7f, z * 3.6f), 18111) + 0.12f * gn(V(x * 10.0f, k * 2.7f, z * 10.0f), 18112) + 0.05f * gn(V(x * 24.0f, k * 2.7f, z * 24.0f), 18113);
	if (lift) *lift = s[5] + s[6] * v * -0.9f + s[7] * u * 0.6f; return r;
}
static inline float rafts(float x, float z, float* near_ = nullptr) { float y = 0.0f, best = 9.0f; for (int k = 0; k < 6; k++) { float l; const float r = raft_(k, x, z, &l); best = std::fmin(best, r); y = std::fmax(y, std::fmax(l, 0.012f) * step01(1.0f, 0.86f, r)); } if (near_) *near_ = best; return y; }
static float LAND(float x, float z, float y) {
	const float in = step01(-1.70f, -2.50f, z), n = gn(V(x * 0.9f, 0.5f, z * 1.5f), 18114), m = gn(V(x * 2.7f, 0.5f, z * 3.6f), 18115); float e;
	const float t = mud_(x, z, &e), fade = step01(-3.84f, -3.40f, z);
	y = y * (1.0f - 0.40f * in) + in * (0.016f * n + 0.013f * m) - 0.012f * in;
	y -= 0.024f * bell(e - 1.10f, 0.085f) * step01(-0.15f, 0.15f, gn(V(x * 1.1f, 0.5f, z * 1.1f), 18116));                                             // 泥舌跟前压出来的浅沟，断断续续汪着水
	y -= 0.026f * bell(x - 6.72f - 0.42f * (z + 2.4f) - 0.10f * gn(V(z * 2.6f, 0.5f, 0.5f), 18117), 0.13f) * step01(-1.35f, -1.75f, z);                       // 右边沿着泥舌淌出来的一线水
	return y + (t + rafts(x, z)) * mix(0.55f, 1.0f, fade) + hump(x, z, 7.36f, -3.12f, 0.50f, 0.32f, 0.046f) + hump(x, z, 0.62f, -3.10f, 0.52f, 0.32f, 0.046f);
}
static float SPARED(float x, float z) { float e, r; mud_(x, z, &e); rafts(x, z, &r); return 0.35f * step01(-1.5f, -2.0f, z) * step01(1.04f, 1.16f, e) + 0.55f * step01(0.80f, 0.60f, e) * step01(1.15f, 1.30f, r); }          // 坎边上、草皮边上不让雨冲
static mixes TILT(float x, float z) {
	float e, r; mud_(x, z, &e); rafts(x, z, &r); const float in = step01(-1.9f, -2.6f, z), on = step01(1.02f, 0.94f, e), sod = step01(0.98f, 0.84f, r); mixes m{0, 0, 0};
	m.sod = -0.28f + 0.26f * in * (1.0f - on) - 0.45f * on * (1.0f - sod) + 0.95f * sod; m.grit = 0.03f + 0.12f * on * (1.0f - sod) + 0.08f * bell(e - 1.03f, 0.05f); m.litter = -0.06f + 0.14f * in * (1.0f - on) + 0.08f * sod; return m;
}
static float BRIGHT(float x, float z) { float e; mud_(x, z, &e); return mix(0.75f, 0.20f, step01(-1.5f, -2.3f, z)) - 0.04f * step01(1.0f, 0.9f, e); }
static void STONES(std::vector<block>& q) {
	PAVED = 0;
	// 跟着泥滚下来的，陷在泥里一多半
	drop_stone(q, 3.880f, -2.120f, V(0.190f, 0.105f, 0.140f), 0.5f, 0.10f, 0.10f, 18121, 0.44f, 0.80f, 1.0f, 3, 0.014f);
	drop_stone(q, 2.060f, -2.040f, V(0.120f, 0.070f, 0.095f), 1.8f, -0.08f, 0.14f, 18122, 0.42f, 0.78f, 1.0f, 3, 0.012f);
	drop_stone(q, 5.120f, -2.360f, V(0.140f, 0.080f, 0.105f), 0.2f, 0.12f, -0.10f, 18123, 0.46f, 0.80f, 1.0f, 3, 0.012f);
	drop_stone(q, 3.160f, -1.690f, V(0.085f, 0.050f, 0.066f), 2.4f, 0.06f, 0.10f, 18124, 0.32f, 0.76f, 1.0f, 2, 0.008f);
	drop_stone(q, 6.420f, -2.180f, V(0.105f, 0.060f, 0.080f), 1.1f, 0.10f, 0.08f, 18125, 0.38f, 0.78f, 1.0f, 2, 0.010f);
	for (int i = 0; i < 52; i++) {                                     // 舌头前沿滚下来的小土块、小石子
		const bool h = i % 4; const float x = 0.30f + 7.4f * rnd1(i, 18131), z = -1.20f - 2.0f * rnd1(i, 18132), r = 0.010f + 0.030f * std::pow(rnd1(i, 18133), 2.0f); float e; mud_(x, z, &e); if (h && (e < 0.90f || e > 1.24f)) continue;
		drop_stone(q, x, z, V(r * 1.3f, r * 0.85f, r), 6.28f * rnd1(i, 18134), 0.4f * (rnd1(i, 18135) - 0.5f), 0.4f * (rnd1(i, 18136) - 0.5f), 18140 + i, 0.34f, 0.62f + 0.3f * rnd1(i, 18137), 1.0f, 1, 0);
	}
}
static void GRASS(std::vector<tuft>& q) {                              // 草长在漂下来的草皮上，跟着草皮歪；泥上一根没有
	for (int i = 0, k = 0; i < 140 && k < 30; i++) {
		const int s = i % 5; const float a = 6.28f * rnd1(i, 18181), w = std::sqrt(rnd1(i, 18182)), x = SOD[s][0] + w * 0.86f * SOD[s][2] * std::cos(a), z = SOD[s][1] + w * 0.86f * SOD[s][3] * std::sin(a); if (raft_(s, x, z, nullptr) > 0.80f || z < -3.45f) continue; k++;
		const bool lip = z > SOD[s][1] + 0.35f * SOD[s][3]; tuft_at(q, x, z, 0.024f + 0.020f * rnd1(i, 18183), 0.075f + (lip ? 0.060f : 0.115f) * rnd1(i, 18184), 0.40f + 0.45f * rnd1(i, 18185), (SOD[s][7] > 0 ? 3.14f : 0.0f) + 1.6f * (rnd1(i, 18187) - 0.5f) + (lip ? 0.7f : 0.0f), 18200 + i);
	}
	static const float T[6][4] = {{0.560f, -2.840f, 0.036f, 0.130f}, {0.980f, -3.120f, 0.040f, 0.160f}, {7.220f, -2.940f, 0.038f, 0.145f}, {7.540f, -2.520f, 0.030f, 0.095f}, {6.960f, -3.200f, 0.036f, 0.135f}, {0.360f, -2.260f, 0.026f, 0.080f}};
	for (int i = 0; i < 6; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.30f + 0.50f * rnd1(i, 18191), 6.28f * rnd1(i, 18192), 18390 + i);
}
#include "inner_skin.hpp"
