// 踩着断墙头下来的路：原先沿路砌过一道厚墙，外头两皮大石头，当中填碎石和土。墙头一皮一皮塌下去，塌出来的茬口正好当台阶，走的人多了，就成了路。四米下去两米。
// 谁做的：砌墙的人没想过有人会从上头走，石头有长有短，茬口也就一级长一级短。怎么坏的：雨灌进墙芯，外头那皮让里头的土顶得鼓出来，鼓破的地方掉了三块石头，剩一个黑窟窿；掉下来的还在墙根底下。
// 影子：一级宽一级窄的断茬，有的石头往外多伸半拳；墙面横着一皮一皮的，当中一个肚子。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define FLOOR_Y -2.60f
#define PLUG 0.12f
#define GULLY 0.5f
#define NICKS 130
static const float LEN = 4.0f, RISE = -2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -2.82f, -1.16f}, {4.04f, 0.15f, 1.78f}};
static const int VAR = 65;
static const float CELL = 0.0066f;
static const slab S[] = {
	{0.02f, 0.40f, -0.13f, 1.00f, 0.150f,  0.004f, 0.012f, -0.008f,  0.02f,  0.00f},
	{3.72f, 3.99f, -0.12f, 1.02f, 0.160f, RISE + 0.002f, -0.008f, 0.010f, 0.00f, 0.03f},
	{0.34f, 0.50f, -1.02f, -0.17f, 0.150f, -0.004f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.70f, 4.32f, -1.00f, -0.16f, 0.150f, RISE - 0.005f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 一皮一皮：第 i 皮的顶上就是第 i 级踏面，从 E[i] 露到 E[i + 1]
static const int NC = 9;
static const float E[NC + 1] = {0.405f, 0.640f, 1.090f, 1.375f, 1.850f, 2.120f, 2.560f, 2.905f, 3.180f, 3.735f};
static const float Y[NC + 1] = {-0.208f, -0.432f, -0.640f, -0.868f, -1.085f, -1.322f, -1.548f, -1.772f, -2.000f, -2.235f};
static inline float belly(float x, float y) { return 0.115f * bell(x - 1.70f, 0.60f) * bell(y + 1.42f, 0.42f); }          // 墙肚子鼓出来多少
struct gone { float x0, x1; int row; };
static const gone LOST[] = {{1.52f, 2.02f, 6}, {1.62f, 1.96f, 5}};                                                      // 肚子上掉了石头的地方
static std::vector<block> make() {
	std::vector<block> q; int id = 7200;
	for (int i = 0; i < NC; i++) {
		const float up = i ? Y[i - 1] : 0.0f, h = 0.5f * (up - Y[i]) - 0.0035f, y0 = Y[i] - 0.5f * (Y[i] - Y[i + 1]);          // 这一皮的石头：顶在 Y[i]，底在 Y[i + 1]
		const float th = 0.5f * (Y[i] - Y[i + 1]) - 0.003f; (void)h;
		// 外头那皮：从茬口往左一块接一块，长短差三倍，露出来的那头参差
		float x = E[i + 1] + 0.012f + 0.050f * (rnd1(i, 7201) - 0.35f); const float left = std::fmax(0.42f, E[i + 1] - 2.15f);
		for (int k = 0; k < 9 && x > left; k++) {
			const int g = i * 16 + k; float w = 0.24f + 0.44f * std::pow(rnd1(g, 7202), 1.3f); if (k == 0) w = std::fmax(w, 0.34f); if (x - w < left + 0.10f) w = x - left;
			const float cx = x - 0.5f * w; x -= w + 0.004f;
			bool lost = false; for (const gone& l : LOST) if (l.row == i && cx > l.x0 && cx < l.x1) lost = true;
			if (lost) continue;
			const float bul = belly(cx, y0), out = 0.985f + 0.050f * (rnd1(g, 7203) - 0.5f) + bul, deep = 0.19f + 0.10f * rnd1(g, 7204);
			q.push_back({V(cx, y0 + 0.004f * (rnd1(g, 7205) - 0.5f), out - deep), V(0.5f * w, th - 0.004f * rnd1(g, 7206), deep), 0.070f * (rnd1(g, 7207) - 0.5f) - 0.55f * bul * (cx > 1.70f ? 1.0f : -1.0f), (k == 0 ? 0.012f : 0.035f * (rnd1(g, 7208) - 0.5f)) + 0.5f * bul * (y0 > -1.42f ? -1.0f : 1.0f), 0.022f * (rnd1(g, 7209) - 0.5f), id++, 0.60f + 0.22f * rnd1(g, 7210), 1 + int(2.6f * rnd1(g, 7211)), 0, 0.72f + 0.34f * rnd1(g, 7212), k == 0 ? 0.014f : 0.0f, 0, g % 4 == 1 ? 0.014f : 0.007f, w > 0.56f && k ? 0.24f : 0.0f});
		}
		// 里头那皮：镜头只看得见它露在外头的踏面跟茬口
		float xb = E[i + 1] - 0.020f + 0.060f * (rnd1(i, 7221) - 0.5f);
		for (int k = 0; k < 2; k++) { const int g = i * 8 + k; const float w = 0.30f + 0.24f * rnd1(g, 7222), cx = xb - 0.5f * w; xb -= w + 0.004f; if (cx < 0.40f) continue; q.push_back({V(cx, y0 - 0.006f, -0.800f + 0.03f * (rnd1(g, 7223) - 0.5f)), V(0.5f * w, th, 0.250f), 0.06f * (rnd1(g, 7224) - 0.5f), -0.010f, 0.02f * (rnd1(g, 7225) - 0.5f), id++, 0.66f, 2, 0, 0.70f + 0.24f * rnd1(g, 7226), 0, 0, 0.007f, 0}); }
		// 墙芯：碎石头，比两皮石头低一点；茬口那面从前到后都塞满，不透天
		float z = -0.565f;
		for (int k = 0; k < 9 && z < 0.60f; k++) {
			const int g = i * 16 + k; const float l = 0.10f + 0.13f * rnd1(g, 7231), cz = z + 0.5f * l; z += l + 0.002f;
			q.push_back({V(E[i + 1] - 0.120f - 0.050f * rnd1(g, 7232), y0 - 0.010f - 0.016f * rnd1(g, 7233), cz), V(0.120f + 0.03f * rnd1(g, 7234), th - 0.004f, 0.5f * l), 0.30f * (rnd1(g, 7235) - 0.5f), 0.10f * (rnd1(g, 7236) - 0.5f), 0.12f * (rnd1(g, 7237) - 0.5f), id++, 0.86f, 2, 0, 0.56f + 0.26f * rnd1(g, 7238), 0, 0, 0, 0});
			if (E[i + 1] - E[i] > 0.36f) q.push_back({V(E[i + 1] - 0.350f - 0.050f * rnd1(g, 7241), y0 - 0.014f - 0.020f * rnd1(g, 7242), cz + 0.03f), V(0.110f, th - 0.004f, 0.5f * l), -0.30f * (rnd1(g, 7243) - 0.5f), 0.10f * (rnd1(g, 7244) - 0.5f), 0.12f * (rnd1(g, 7245) - 0.5f), id++, 0.86f, 2, 0, 0.54f + 0.26f * rnd1(g, 7246), 0, 0, 0, 0});
		}
	}
	// 拉住两皮石头的长丁石：有两块伸在墙外头，一块断了头
	q.push_back({V(1.180f, -0.980f, 0.880f), V(0.150f, 0.098f, 0.340f), 0.060f, 0.050f, 0.030f, id++, 0.52f, 2, 0, 0.92f, 0, 0.05f, 0.010f, 0});
	q.push_back({V(2.700f, -2.090f, 0.900f), V(0.130f, 0.090f, 0.310f), -0.090f, 0.080f, -0.050f, id++, 0.56f, 2, 0, 0.88f, 0, 0.05f, 0.010f, 0});
	// 肚子上掉下来的三块，滚在墙根
	q.push_back({V(2.080f, -2.030f, 1.440f), V(0.245f, 0.100f, 0.170f), 0.520f, 0.240f, -0.200f, id++, 0.62f, 3, 0, 0.80f, 0, 0, 0.010f, 0});
	q.push_back({V(2.560f, -2.330f, 1.560f), V(0.150f, 0.084f, 0.120f), -0.700f, 0.180f, 0.120f, id++, 0.74f, 2, 0, 0.72f, 0, 0, 0.006f, 0});
	q.push_back({V(1.700f, -1.960f, 1.500f), V(0.085f, 0.055f, 0.075f), 0.300f, 0.300f, 0.160f, id++, 0.82f, 2, 0, 0.62f, 0, 0, 0, 0});
	// 窟窿里头看得见的墙芯：填实了，不透亮
	static const float C[][7] = {{1.700f, -1.205f, 0.480f, 0.150f, 0.112f, 0.130f, 0.10f}, {1.940f, -1.215f, 0.520f, 0.110f, 0.105f, 0.120f, -0.15f}, {1.560f, -1.440f, 0.470f, 0.130f, 0.108f, 0.120f, -0.08f}, {1.800f, -1.430f, 0.500f, 0.140f, 0.114f, 0.140f, 0.18f}, {2.040f, -1.440f, 0.460f, 0.120f, 0.108f, 0.120f, 0.05f}};
	for (const auto& c : C) { const int g = id; q.push_back({V(c[0], c[1], c[2]), V(c[3], c[4], c[5]), c[6], 0.06f, 0.10f * (rnd1(g, 7255) - 0.5f), id++, 0.86f, 2, 0, 0.50f + 0.2f * rnd1(g, 7256), 0, 0, 0, 0}); }
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static inline float line_(float x) { if (x < E[0]) return 0.0f; int i = 0; while (i < NC - 1 && x > E[i + 1]) i++; return Y[i]; }
static float dig(v3 p) { const float y = p.y + 0.40f + 0.606f * clampf(p.x - 0.40f, 0.0f, 3.3f) + 0.06f * gn(p * 2.0f, 7251); return 0.02f + 0.60f * step01(-1.12f, -0.80f, y) - belly(p.x, p.y); }          // 墙脚底下的土顺着坡走；墙面露出来四皮石头
static float cut(v3 p) { return p.x > 0.40f && p.x < 3.74f ? std::fmax(std::fmax(line_(p.x) - 0.035f - p.y, 0.44f - p.x), p.x - 3.72f) : 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.10f, 0.46f); }
static float FRESH(v3 p) { return 0.55f * bell(p.x - 1.78f, 0.30f) * bell(p.y + 1.55f, 0.16f); }          // 新鼓破的地方茬口浅一点
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.98f, 0.030f, -0.70f, -1.20f, 1}, {1, 2.30f, 0.050f, -1.50f, -1.95f, 2}, {1, 3.05f, 0.030f, -1.95f, -2.25f, 3}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (p.y > line_(p.x) - 0.06f ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x), line_(p.x)) - 0.72f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
