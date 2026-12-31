// 爬三道田坎：一小块一小块的水田，一块比一块高，路就从田坎上直着翻过去。每道坎上斜插着两块踏脚石，田里头还汪着一层泥水，去年的稻茬一行一行立着。四米升两米，三道坎。
// 谁做的：种田的人拿锄头拍出来的坎，踏脚石是图省事插进去的。怎么坏的：没人种了，坎没人拍：头一道的沿口塌下去一块；第二道早年就塌过，拿毛石垒过半边；第三道让田水冲开一个豁口，水顺着往下淌，坎脚冲出一个坑。
// 影子：三大级平平的台子，每级的沿上鼓一道圆埂，埂底下往外戳着两截石头。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.7f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.76f, -1.16f}, {4.04f, 2.20f, 1.78f}};
static const int VAR = 157;
static const float CELL = 0.0066f;
static const float E_[3] = {0.690f, 1.800f, 2.860f}, H_[4] = {0.0f, 0.630f, 1.360f, 2.000f};
static inline float edge_(int i, float z) { return E_[i] + 0.055f * gn(V(z * 1.5f, i * 3.7f, 0.5f), 15701) + 0.022f * gn(V(z * 5.0f, i * 3.7f, 0.5f), 15702) + 0.008f * gn(V(z * 14.0f, i * 3.7f, 0.5f), 15703) + (i == 0 ? 0.06f : i == 1 ? -0.07f : 0.05f) * z + (i == 0 ? 0.110f * bell(z - 0.86f, 0.17f) : 0.0f); }
static const float SPILL_Z = 0.560f;                                            // 第三道坎上水冲开的豁口
static float terr(float x, float z) {
	int i = -1; while (i < 2 && x > edge_(i + 1, z)) i++;
	const float end = step01(3.62f, 3.36f, x);
	if (i < 0) return -0.030f * step01(0.30f, 0.55f, x) + (0.050f * bell(x - 0.60f, 0.10f)) * step01(0.0f, 0.4f, gn(V(x * 3.0f, 0.5f, z * 3.0f), 15704));          // 坎脚
	const float u = x - edge_(i, z), spill = i == 2 ? bell(z - SPILL_Z - 0.02f * gn(V(x * 7.0f, 0.5f, 0.5f), 15705), 0.075f) : 0.0f, far = i < 2 ? edge_(i + 1, z) - x : 9.0f;
	const float bund = (0.075f + 0.022f * gn(V(z * 2.2f, i * 5.1f, 0.5f), 15706) + 0.010f * gn(V(z * 9.0f, i * 5.1f, 0.5f), 15707) - (i == 0 ? 0.045f * bell(z - 0.80f, 0.20f) : 0.0f)) * bell(u - 0.150f, 0.085f);          // 沿上拍出来的埂
	const float front = 0.055f * bell(z - 0.80f - 0.03f * gn(V(x * 2.0f, 0.5f, 0.5f), 15708), 0.095f) * step01(0.0f, 0.2f, u);                       // 靠镜头这边的埂，拦着田水
	const float foot = 0.050f * step01(0.20f, 0.02f, far) * step01(-0.1f, 0.3f, gn(V(z * 2.4f, i * 2.2f, 0.5f), 15709)) - (i == 1 ? 0.100f * bell(far - 0.11f, 0.13f) * bell(z - SPILL_Z, 0.17f) : 0.0f);          // 上头掉下来的土；豁口底下冲出来的坑
	const float floor_ = H_[i + 1] - 0.036f * end + 0.016f * gn(V(x * 1.7f, i * 2.9f, z * 1.7f), 15710) + 0.010f * gn(V(x * 5.0f, i * 2.9f, z * 5.0f), 15711) + 0.022f * step01(0.10f, 0.40f, gn(V(x * 2.2f, i * 7.1f, z * 2.0f), 15712)) * end;
	const float y = std::fmax(floor_, H_[i + 1] - 0.030f + end * std::fmax(bund, front)) + foot - spill * (0.105f * step01(0.75f, 0.10f, u) + 0.02f) * end, before = i ? H_[i] - 0.030f : -0.030f;
	const float face = 0.110f + 0.060f * gn(V(z * 2.6f, i * 2.3f, 0.5f), 15713) + 0.160f * spill + (i == 0 ? 0.12f * bell(z - 0.86f, 0.17f) : 0.0f);
	return mix(before, y, step01(0.0f, face, u));
}
static inline float lumps(v3 p) { return 0.034f * gn(p * V(3.5f, 7.0f, 4.5f), 15721) + 0.020f * gn(p * V(9.0f, 17.0f, 8.0f), 15722) + 0.024f * chips(p * V(1.0f, 1.6f, 0.9f), 0.110f, 15723) + 0.010f * chips(p, 0.045f, 15724); }
#define MUD_RUT(x) (1.0f - step01(0.08f, 0.40f, x) * step01(3.92f, 3.60f, x))
#define MUD_MORE(x, z, y) (mix((y), 0.30f * (y) - 0.012f, step01(0.18f, 0.46f, x) * step01(3.88f, 3.62f, x)) + terr((x) + 0.7f * lumps(p), z) - ramp(x) + 0.006f * loose(x) * gn(V((x) * 15.0f, 0.5f, (z) * 15.0f), 15726))
#define MUD_BITE(p, y) (0.080f * bell((p).x - 1.10f, 0.22f) * step01(-0.02f, -0.30f, y) + 0.070f * bell((p).x - 2.40f, 0.26f) * bell((y) + 0.30f, 0.18f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.52f, -0.010f, -0.02f, 0.130f}, {0.86f, 0.070f, 0.06f, 0.060f}, {1.16f, -0.014f, -0.03f, 0.150f}, {1.60f, 0.020f, 0.01f, 0.100f}, {2.00f, -0.016f, -0.02f, 0.160f}, {2.46f, 0.030f, 0.03f, 0.080f}, {2.80f, -0.012f, -0.02f, 0.140f}, {3.20f, 0.018f, 0.02f, 0.095f}, {3.60f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x) * step01(-0.52f, -0.26f, (p).y - ramp((p).x)))      // 只冲上头那两拃：再往下冲出来一道一道竖槽，像梳子齿
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0, TOPS = 6;
static std::vector<block> make() {
	std::vector<block> q; int id = 15730;
	// 踏脚石：一道坎两块，一左脚一右脚，尾巴埋在坎里头，头往外戳
	// 扁的，长短厚薄都不一样；头一道上头那块断了半截，第二道底下那块让人踩得往下耷拉
	static const float F[TOPS][8] = {{0.585f, 0.205f, 0.060f, 0.230f, 0.040f, 0.235f, 0.10f, 0.015f}, {0.760f, 0.415f, 0.420f, 0.150f, 0.052f, 0.205f, -0.22f, 0.030f}, {1.670f, 0.872f, 0.340f, 0.215f, 0.036f, 0.225f, -0.12f, 0.115f}, {1.830f, 1.110f, -0.060f, 0.170f, 0.048f, 0.215f, 0.20f, 0.010f}, {2.725f, 1.575f, 0.020f, 0.235f, 0.034f, 0.245f, 0.06f, 0.055f}, {2.900f, 1.790f, 0.330f, 0.165f, 0.050f, 0.185f, -0.26f, -0.020f}};
	for (int i = 0; i < TOPS; i++) q.push_back({V(F[i][0], F[i][1] - F[i][4], F[i][2]), V(F[i][3], F[i][4], F[i][5]), F[i][6], 0.050f * (rnd1(i, 15731) - 0.3f), F[i][7], id++, 0.58f, i == 1 || i == 5 ? 3 : 1 + i % 2, i % 2 ? 0.10f : 0.16f, 0.94f + 0.12f * rnd1(i, 15733), 0.016f, i == 1 ? 0.06f : i == 3 ? 0.03f : 0.0f, 0.007f, 0});
	// 第二道坎塌过，拿毛石垒的那半边：只垒了靠外头的
	// 一皮一皮压着缝，越往上越往里收；外头这一头长短错开，像墙头不像一摞砖
	static const float R_[5][2] = {{0.000f, 0.086f}, {0.158f, 0.062f}, {0.272f, 0.078f}, {0.416f, 0.056f}, {0.520f, 0.066f}};
	for (int row = 0; row < 5; row++) for (int k = 0; k < 5; k++) {
		const int h = row * 8 + k; const float hh = R_[row][1] * (0.92f + 0.16f * rnd1(h, 15741)), w = (row & 1 ? 0.105f : 0.165f) + 0.045f * rnd1(h, 15742), z = 0.99f - 0.255f * k - 0.040f * (row & 1) - 0.03f * rnd1(h, 15743), y = H_[1] - 0.030f + R_[row][0] + hh; if ((k && rnd1(h, 15744) < 0.08f) || z < -0.05f + 0.13f * row) continue;
		q.push_back({V(edge_(1, clampf(z, -1.0f, 1.0f)) - 0.075f + w + 0.030f * row + 0.030f * rnd1(h, 15745), y, z), V(w, hh, 0.128f + 0.010f * rnd1(h, 15746)), 0.16f * (rnd1(h, 15747) - 0.5f), 0.06f * (rnd1(h, 15748) - 0.5f), 0.07f * (rnd1(h, 15749) - 0.5f), id++, 0.72f, 2 + h % 2, 0.10f, 0.42f + 0.20f * rnd1(h, 15750), 0, 0, 0.007f, 0});
	}
	// 田里捡出来扔在埂上的、豁口冲下来的
	static const float P[9][7] = {{1.060f, 0.700f, 0.780f, 0.070f, 0.045f, 0.060f, 0.4f}, {1.160f, 0.690f, 0.850f, 0.048f, 0.034f, 0.042f, -0.6f}, {2.560f, 1.300f, 0.620f, 0.100f, 0.066f, 0.082f, 0.3f}, {2.470f, 1.310f, 0.460f, 0.060f, 0.042f, 0.052f, 0.9f}, {3.360f, 2.000f, 0.760f, 0.090f, 0.046f, 0.070f, -0.3f},
		{0.880f, -0.120f, 1.120f, 0.130f, 0.076f, 0.090f, 0.2f}, {2.080f, 0.400f, 1.100f, 0.110f, 0.066f, 0.080f, -0.4f}, {3.060f, 1.060f, 1.060f, 0.140f, 0.080f, 0.090f, 0.3f}, {1.420f, -0.060f, 1.260f, 0.080f, 0.050f, 0.064f, 0.8f}};
	for (int i = 0; i < 9; i++) q.push_back({V(P[i][0], P[i][1], P[i][2]), V(P[i][3], P[i][4], P[i][5]), P[i][6], 0.2f * (rnd1(i, 15751) - 0.3f), 0.4f * (rnd1(i, 15752) - 0.4f), id++, 0.84f, 2, 0, 0.62f + 0.2f * rnd1(i, 15753), 0, 0, 0, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
// 稻茬：一行一行横着，人走的那一溜踩没了
struct stub { v3 at; float r, tall, lean, dir; int seed; };
static std::vector<stub> STUB;
static bool sow() {
	int id = 0; static const float X[7] = {1.170f, 1.400f, 1.600f, 2.260f, 2.480f, 2.670f, 3.260f};
	for (int r = 0; r < 7; r++) for (int k = 0; k < 10; k++) {
		const int h = id++; const float x = X[r] + 0.045f * (rnd1(h, 15761) - 0.5f), z = -1.00f + 0.205f * k + 0.05f * (rnd1(h, 15762) - 0.5f); if (z > 0.70f || rnd1(h, 15763) < 0.16f + 0.75f * bell(z - 0.12f, 0.17f)) continue;
		STUB.push_back({V(x, terr(x, z) - 0.030f, z), 0.022f + 0.012f * rnd1(h, 15764), 0.100f + 0.085f * rnd1(h, 15765), 0.20f + 0.65f * std::pow(rnd1(h, 15766), 2.0f), 6.28f * rnd1(h, 15767), h});
	}
	return true;
}
static const bool SOWN = sow();
extern "C" int stubs(float* out, int cap) {
	for (int i = 0; i < (int)STUB.size() && i < cap; i++) { const stub& b = STUB[i]; const float r[8] = {b.at.x, b.at.y, b.at.z, b.r, b.tall, b.lean * 0.5f, b.dir, (float)b.seed}; for (int k = 0; k < 8; k++) out[8 * i + k] = r[k]; }
	return (int)STUB.size();
}
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) { *k = 2; return p.y - 0.606f * (p.x - 0.35f) < -0.32f && p.z > 0.8f ? fallen_mud(p) : 9.0f; }
#define WORN(p) bell((p).z - 0.12f, 0.26f)
#define LAST_COAT(p, n, c) c.alb = c.alb * mix(1.0f, 0.40f, step01(-0.36f, -0.78f, (p).y - ramp((p).x)))                                       // 越往下越黑，底边别露成一条亮带子
#define BOTTOM(p) (-0.60f - 0.170f * ((p).z + 1.1f))
#include "mudroad.hpp"
