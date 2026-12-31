// 两代人的石阶：底下是老的，一级一级又高又长，棱全磨圆了，往右歪着沉下去；后来的人嫌它难走，拿薄石板在上头又铺了一层，一级拆成两级。从侧面看得见两道台阶，一道压着一道，步子不一样。四米下去两米。
// 谁做的：老的不知道是谁，石头一块四五百斤；新的是村里人自己铺的，石板一个人搬得动，底下拿碎石头垫平。怎么坏的：老的第三级往外一歪，上头跟着塌了一块，又露出老的来。
// 影子：上头一道细碎的台阶，底下探出来半尺，又一道大的，步子是上头的两倍多。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define FLOOR_Y -2.60f
#define PLUG 0.10f
#define GULLY 0.5f
#define NICKS 130
static const float LEN = 4.0f, RISE = -2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -2.82f, -1.16f}, {4.04f, 0.15f, 1.78f}};
static const int VAR = 52;
static const float CELL = 0.0066f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.155f,  0.003f, 0.010f, -0.010f,  0.00f,  0.04f},
	{3.72f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.010f, 0.03f, 0.00f},
	{0.34f, 0.52f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.66f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 11, NO = 5;
static inline float edge(int i) { return 0.405f + 0.2985f * i + (i > 0 && i < NS ? 0.030f * (rnd1(i, 5701) - 0.5f) : 0.0f); }           // 新的第 i 级从哪儿起（左沿）；右沿是下一级的左沿
static inline float high(int i) { return -0.1818f * (i + 1) + (i < NS - 1 ? 0.012f * (rnd1(i, 5702) - 0.5f) : 0.0f); }
// 老的那几级：鼻尖在哪、面多高、往外探到哪
static const float OX[NO] = {1.040f, 1.735f, 2.360f, 3.060f, 3.720f}, OY[NO] = {-0.545f, -0.965f, -1.385f, -1.775f, -2.180f}, OZ[NO] = {1.130f, 1.195f, 1.290f, 1.150f, 1.110f};
static inline float old_top(float x) { int j = 0; while (j < NO - 1 && x > OX[j]) j++; return OY[j]; }
static std::vector<block> make() {
	std::vector<block> q; int id = 5700;
	for (int i = 0; i < NS; i++) {                                                 // 新铺的薄石板，靠外靠里各一块
		const float x0 = edge(i) - 0.115f, x1 = (i < NS - 1 ? edge(i + 1) : 3.735f) + 0.016f + 0.018f * rnd1(i, 5703), h = 0.052f + 0.010f * rnd1(i, 5704), cutz = (i % 2 ? 0.20f : -0.26f) + 0.20f * (rnd1(i, 5705) - 0.5f), z1 = (i == 0 || i == NS - 1 ? 0.960f : 0.800f) + 0.090f * (rnd1(i, 5706) - 0.5f);
		const float yaw = 0.050f * (rnd1(i, 5707) - 0.5f), roll = 0.022f * (rnd1(i, 5708) - 0.5f), cx = 0.5f * (x0 + x1), hw = 0.5f * (x1 - x0);
		if (i != 6) q.push_back({V(cx, high(i) - h, 0.5f * (cutz + z1)), V(hw, h, 0.5f * (z1 - cutz) - 0.003f), yaw, 0.012f + 0.012f * rnd1(i, 5709), roll, id++, 0.44f + 0.16f * rnd1(i, 5710), 1 + (i * 5) % 3, 0, 0.92f + 0.16f * rnd1(i, 5711), 0.016f, 0, 0.008f, i == 3 ? 0.30f : 0.0f});
		q.push_back({V(cx + 0.012f * (rnd1(i, 5712) - 0.5f), high(i) - h - 0.004f, 0.5f * (cutz - 1.03f)), V(hw, h, 0.5f * (cutz + 1.03f) - 0.003f), 0.030f * (rnd1(i, 5713) - 0.5f), 0.006f, 0.014f * (rnd1(i, 5714) - 0.5f), id++, 0.46f, 1, 0, 0.88f + 0.12f * rnd1(i, 5715), 0.016f, 0, 0.008f, 0});
		// 石板底下垫的碎石头：右头的立面从前到后都塞满，不透天
		const float bot = high(i) - 2.0f * h + 0.006f, floor_ = i < NS - 1 ? high(i + 1) - 0.030f : RISE - 0.10f; float z = -1.02f - 0.10f * rnd1(i, 5716);
		for (int k = 0; k < 12 && z < 0.72f; k++) {
			const int g = i * 16 + k; const float l = std::fmin(0.12f + 0.20f * rnd1(g, 5717), 0.80f - z), cz = z + 0.5f * l, t = 0.5f * (bot - floor_); z += l + 0.004f; if (t < 0.012f) continue;
			q.push_back({V(x1 - 0.120f - 0.040f * rnd1(g, 5718), 0.5f * (bot + floor_), cz), V(0.085f, t, 0.5f * l), 0.12f * (rnd1(g, 5719) - 0.5f), 0.04f * (rnd1(g, 5720) - 0.5f), 0.05f * (rnd1(g, 5721) - 0.5f), id++, 0.70f + 0.20f * rnd1(g, 5722), 2, 0, 0.66f + 0.24f * rnd1(g, 5723), 0, 0, 0.006f, 0});
		}
	}
	// 朝镜头那面，新石板跟老石头当中的三角空当，拿小石头一层一层填
	for (int row = 0; row < 26; row++) {
		const float hr = 0.040f + 0.008f * rnd1(row, 5731), y = -0.300f - 0.0860f * row; float x = 0.30f + 0.20f * rnd1(row, 5732);
		for (int k = 0; k < 22; k++) {
			const int g = row * 40 + k; const float w = 0.11f + 0.19f * rnd1(g, 5733), xl = x, cx = x + 0.5f * w; x += w + 0.004f; if (cx > 3.70f || cx < 0.44f) continue;
			int s = 0; while (s < NS - 1 && edge(s + 1) < xl + w - 0.02f) s++;
			const float top = high(s) - 0.118f, up = std::fmin(y + hr, top), lo = std::fmax(y - hr, std::fmin(old_top(xl), old_top(xl + w)) - 0.02f); if (up - lo < 0.030f) continue;
			if (rnd1(g, 5734) < 0.05f) continue;
			q.push_back({V(cx, 0.5f * (up + lo), 0.660f + 0.050f * (rnd1(g, 5735) - 0.5f)), V(0.5f * w, 0.5f * (up - lo) - 0.002f, 0.120f + 0.03f * rnd1(g, 5736)), 0.08f * (rnd1(g, 5737) - 0.5f), 0.03f * (rnd1(g, 5738) - 0.5f), 0.05f * (rnd1(g, 5739) - 0.5f), id++, 0.70f + 0.22f * rnd1(g, 5740), 1 + int(2.0f * rnd1(g, 5741)), 0, 0.56f + 0.30f * rnd1(g, 5742), 0, 0, 0.006f, 0});
		}
	}
	// 老的：一级一整块，大半压在新的底下，只有头子探在外头
	static const float ROLL[NO] = {0.018f, -0.030f, -0.075f, 0.026f, -0.012f}, PITCH[NO] = {0.030f, 0.020f, 0.125f, 0.035f, 0.020f}, YAW[NO] = {0.030f, -0.040f, -0.105f, 0.045f, -0.02f};
	for (int j = 0; j < NO; j++) {
		const float x0 = (j ? OX[j - 1] : 0.420f) - 0.140f, x1 = OX[j], h = 0.205f + 0.030f * rnd1(j, 5751), z0 = 0.30f;
		q.push_back({V(0.5f * (x0 + x1), OY[j] - h, 0.5f * (z0 + OZ[j])), V(0.5f * (x1 - x0), h, 0.5f * (OZ[j] - z0)), YAW[j], PITCH[j], ROLL[j], id++, 0.50f, 3, 0, 0.74f + 0.14f * rnd1(j, 5752), 0.030f, 0, 0.020f, j == 3 ? -0.26f : 0.0f});
	}
	// 掉下来的那块新石板，斜搭在老的第四级上；还有两块碎的
	q.push_back({V(2.690f, -1.640f, 1.060f), V(0.190f, 0.050f, 0.150f), 0.260f, 0.160f, -0.420f, id++, 0.56f, 3, 0, 0.86f, 0, 0, 0.008f, 0});
	q.push_back({V(3.330f, -2.300f, 1.300f), V(0.110f, 0.066f, 0.090f), -0.420f, 0.140f, -0.200f, id++, 0.78f, 2, 0, 0.66f, 0, 0, 0, 0});
	q.push_back({V(1.420f, -1.360f, 1.240f), V(0.085f, 0.052f, 0.070f), 0.600f, 0.160f, -0.260f, id++, 0.82f, 2, 0, 0.60f, 0, 0, 0, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static inline float line_(float x) { int i = 0; while (i < NS - 1 && x > edge(i + 1)) i++; return x < edge(0) ? 0.0f : high(i); }
static float dig(v3 p) { const float y = p.y + 0.40f + 0.606f * clampf(p.x - 0.40f, 0.0f, 3.3f) + 0.05f * gn(p * 2.2f, 5762); return 0.05f + 0.16f * step01(-0.66f, -0.36f, y); }          // 顺着坡走，别跟着老石头一坎一坎的
static float cut(v3 p) { return p.x > 0.40f && p.x < 3.74f ? std::fmax(std::fmax(line_(p.x) - 0.110f - p.y, 0.44f - p.x), p.x - 3.72f) : 9.0f; }          // 石板往上没有土
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.10f, 0.46f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.90f, 0.030f, -0.60f, -0.95f, 1}, {1, 2.24f, 0.040f, -1.42f, -1.78f, 2}, {1, 3.02f, 0.030f, -1.80f, -2.10f, 3}};
// 老石头泡过更多年的雨，颜色深
#define LAST_COAT(p, n, c) if (AT.kind == 3 && AT.id >= NB - 3 - NO && AT.id < NB - 3) c.alb = c.alb * (0.70f + 0.10f * gn(p * 4.0f, 5761));
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (BLOCK[AT.id].dish > 0.0f ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x), line_(p.x)) - 0.50f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
