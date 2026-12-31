// 薄石片码的石阶：一级五六层石片平着摞，没有一块比巴掌厚，边都是毛的，一层一层全是细黑缝。四米升两米，十一级，最安静的一样。
// 谁做的：山上只出这种一揭一片的石头，村里人就拿它盖顶、码墙、铺台阶，不用灰，一片压一片。怎么坏的：没怎么坏，几辈人踩下来，踏面的头几片磨薄了；坡脚往上三尺的地方肚子鼓过一回，漏出来一小摊，没人收。
// 影子：平平稳稳一溜台阶，边沿是毛的；朝镜头那面从上到下全是横着的细道，当中一个巴掌大的黑窝，底下淌出来几片。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.74f}};
static const int VAR = 41;
static const float CELL = 0.0062f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.58f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 11, STEPS = NS * 2;
static inline float nose(int i) { return 0.392f + 0.2985f * i + 0.026f * (rnd1(i, 4401) - 0.5f); }
static inline float high(int i) { return 0.1818f * (i + 1) + (i < NS - 1 ? 0.010f * (rnd1(i, 4402) - 0.5f) : 0.0f); }
static inline float line_(float x) { return clampf((x - R0) / (R1 - R0), 0.0f, 1.0f) * RISE; }
// 当中鼓出来漏掉的那个窝
static inline float burst(float x, float y) { return std::hypot((x - 2.330f) / 0.235f, (y - 0.735f) / 0.125f); }
static std::vector<block> make() {
	std::vector<block> q; int id = 4400;
	// 踏面：每级靠外一片、靠里一片，都是挑出来的大片，往外探一指
	for (int i = 0; i < NS; i++) {
		const float x = nose(i) - 0.018f, w = 0.385f + 0.05f * rnd1(i, 4403), y = high(i), h = 0.0235f + 0.005f * rnd1(i, 4404), cutz = -0.08f + 0.50f * (rnd1(i, 4405) - 0.5f), z1 = 0.985f + 0.05f * (rnd1(i, 4406) - 0.5f);
		q.push_back({V(x + 0.5f * w, y - h, 0.5f * (cutz + z1)), V(0.5f * w, h, 0.5f * (z1 - cutz) - 0.003f), 0.030f * (rnd1(i, 4407) - 0.5f), 0.014f + 0.012f * rnd1(i, 4408), 0.016f * (rnd1(i, 4409) - 0.5f), id++, 0.44f + 0.16f * rnd1(i, 4410), 1 + (i * 5) % 3, 0, 0.94f + 0.16f * rnd1(i, 4411), 0.012f, 0, 0.004f, i == 4 || i == 8 ? 0.30f - 0.12f * (i - 4) : 0.0f});
		q.push_back({V(x + 0.5f * w + 0.008f * (rnd1(i, 4412) - 0.5f), y - h - 0.004f, 0.5f * (cutz - 1.0f)), V(0.5f * w, h, 0.5f * (cutz + 1.0f) - 0.003f), 0.030f * (rnd1(i, 4413) - 0.5f), 0.008f, 0.016f * (rnd1(i, 4414) - 0.5f), id++, 0.50f, 2, 0, 0.88f + 0.12f * rnd1(i, 4415), 0.008f, 0, 0.004f, 0});
	}
	// 每级的立面：顺着踏步往里也是一片一片码的。人往上走，镜头从左边看得见它们，空着就透天了
	for (int i = 0; i < NS; i++) {
		const float bot = i ? high(i - 1) - 0.034f : -0.030f; float yy = high(i) - 0.050f;
		for (int r = 0; r < 5 && yy > bot + 0.010f; r++) {
			const int h0 = i * 8 + r; const float t = std::fmin(0.032f + 0.024f * rnd1(h0, 4451), yy - bot), cy = yy - 0.5f * t; yy -= t;
			float z = -1.00f - 0.12f * rnd1(h0, 4458);
			for (int k = 0; k < 8 && z < 0.74f; k++) {
				const int h = h0 * 8 + k; const float l = std::fmin(0.20f + 0.42f * rnd1(h, 4452), 0.90f - z), cz = z + 0.5f * l; z += l + 0.004f;
				q.push_back({V(nose(i) + 0.106f + 0.030f * (rnd1(h, 4453) - 0.35f), cy, cz), V(0.100f, 0.5f * t - 0.0014f, 0.5f * l), 0.060f * (rnd1(h, 4454) - 0.5f), 0.020f * (rnd1(h, 4455) - 0.5f), 0.020f * (rnd1(h, 4456) - 0.5f), id++, 0.56f + 0.28f * rnd1(h, 4457), 1, 0, 0.58f + 0.26f * rnd1(h, 4459), 0, 0, 0.0035f, 0});
			}
		}
	}
	// 踏面底下一层一层码的：横着通长分层，每层厚薄不一样；左头抵着踏步的立面，右头钻进土里
	float y = high(NS - 1) - 0.052f;
	for (int row = 0; row < 80; row++) {
		const float t = 0.034f + 0.024f * std::pow(rnd1(row, 4421), 1.4f), cy = y - 0.5f * t; y -= t;
		if (y < -0.52f) break;
		// 这一层最左能到哪儿：上头那块踏面底下
		int s = 0; while (s < NS && high(s) - 0.050f < cy + 0.5f * t) s++;          // 第一级比它高的踏步
		if (s >= NS) continue;
		const float from = std::fmax(nose(s) + 0.004f + 0.022f * rnd1(row, 4422), 0.50f), to = std::fmin(R0 + (cy + 0.64f) / RISE * (R1 - R0), 3.92f);
		float x = from;
		for (int k = 0; k < 9 && x < to; k++) {
			const int h = row * 16 + k; const float w = 0.16f + 0.38f * std::pow(rnd1(h, 4423), 1.2f), cx = x + 0.5f * w; x += w + 0.004f;
			const float b = burst(cx, cy); if (b < 1.0f + 0.16f * (rnd1(h, 4424) - 0.5f)) continue;
			if (rnd1(h, 4425) < 0.035f) continue;                                    // 零星掉了一片
			const float belly = 0.050f * std::exp(-0.6f * b * b) , under_ = line_(cx) - cy;
			const float z1 = 0.952f - 0.055f * step01(0.10f, 0.50f, under_) + 0.050f * (rnd1(h, 4426) - 0.5f) + (rnd1(h, 4427) < 0.12f ? 0.030f : 0.0f) + belly, dz = 0.150f + 0.07f * rnd1(h, 4428);
			q.push_back({V(cx, cy, z1 - dz), V(0.5f * w, 0.5f * t - 0.0016f, dz), 0.040f * (rnd1(h, 4429) - 0.5f), 0.020f * (rnd1(h, 4430) - 0.4f), 0.022f * (rnd1(h, 4431) - 0.5f) + 0.05f * std::exp(-0.9f * b * b) * (cx > 2.33f ? 1.0f : -1.0f), id++, 0.50f + 0.30f * rnd1(h, 4432), rnd1(h, 4433) < 0.45f ? 2 : 1, 0, 0.60f + 0.26f * rnd1(h, 4434), 0, 0, 0.0035f, 0});
		}
	}
	// 漏出来的那一小摊：顺着坡往下，一片搭一片，右边高左边低
	static const float F[13][8] = {{2.30f, 0.545f, 1.040f, 0.150f, 0.024f, 0.120f, 0.30f, 0.30f}, {2.13f, 0.470f, 1.130f, 0.170f, 0.026f, 0.130f, -0.40f, 0.36f}, {2.42f, 0.500f, 1.150f, 0.120f, 0.022f, 0.100f, 0.80f, 0.20f}, {1.96f, 0.360f, 1.200f, 0.160f, 0.024f, 0.140f, 0.60f, 0.42f}, {2.20f, 0.375f, 1.270f, 0.130f, 0.021f, 0.110f, -0.20f, 0.24f},
		{1.80f, 0.235f, 1.260f, 0.140f, 0.023f, 0.120f, 0.10f, 0.50f}, {2.03f, 0.245f, 1.350f, 0.150f, 0.025f, 0.110f, 1.10f, 0.30f}, {2.36f, 0.340f, 1.350f, 0.095f, 0.020f, 0.080f, 0.50f, 0.16f}, {1.62f, 0.120f, 1.300f, 0.125f, 0.022f, 0.105f, -0.70f, 0.46f}, {1.86f, 0.110f, 1.420f, 0.115f, 0.021f, 0.095f, 0.30f, 0.34f},
		{2.32f, 0.640f, 0.900f, 0.110f, 0.022f, 0.090f, 0.20f, -0.18f}, {1.40f, -0.020f, 1.360f, 0.100f, 0.020f, 0.080f, 0.90f, 0.40f}, {2.24f, 0.690f, 0.820f, 0.090f, 0.021f, 0.080f, -0.50f, 0.30f}};
	for (int i = 0; i < 13; i++) q.push_back({V(F[i][0], F[i][1], F[i][2]), V(F[i][3], F[i][4], F[i][5]), F[i][6], 0.16f + 0.14f * rnd1(i, 4441), F[i][7], id++, 0.60f, 2 + i % 2, 0, 0.70f + 0.24f * rnd1(i, 4442), 0, 0, 0.004f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3 p) { const float y = p.y - line_(p.x); return 0.13f * step01(-0.66f, -0.50f, y) + 0.16f * bell(burst(p.x, p.y), 0.8f); }
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#define PLUG 0.16f
#define GULLY 0.5f
#define NICKS 90
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.12f, 0.46f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.22f, 0.050f, 0.52f, -0.10f, 1}, {1, 3.05f, 0.036f, 1.62f, 1.10f, 2}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < STEPS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f), 0.30f) - p.y);
	}
}
