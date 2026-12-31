// 洞壁·揭起来的石皮：一整面平整的石头，外头那一层从底下掀开了，一拃多厚、三米多宽，还挂在人头顶上。掀开的边从左上往右下斜着下来，
// 二十多度，一截一截都是断茬；边离墙半米，底下一道黑的空。光从右后上方来，边往右下走，底下那道空才背着光、才是黑的。
// 当中缺了一块，摔在脚前头，碎成几片，还挨着。下头这些数是照镜子里的样子写的（左右反着），最后一步 mir() 翻过来。
// 早晚要整张掉下来，人从底下走要快一点。五米宽、五米半高。
#include "core.hpp"
static const box BOX = {{-2.80f, -0.34f, -1.50f}, {2.90f, 5.62f, 1.60f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_wall.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

static const float DIP = -0.150f;                                                  // 岩层左低右高八九度
static inline v3 mir(v3 p) { p.x = -p.x; return p; }
static float bed0(v3 p) { return p.y + DIP * p.x - 0.04f * p.z + 0.07f * gn(p * 0.5f, 71) + 0.018f * gn(p * 1.9f, 72); }
static const span EDGE[] = {{-0.30f, -2.30f, 2.50f}, {0.50f, -2.38f, 2.40f}, {1.20f, -2.20f, 2.12f}, {1.90f, -2.30f, 2.20f}, {2.60f, -1.98f, 1.94f}, {3.40f, -2.06f, 2.14f}, {4.10f, -1.72f, 2.22f}, {4.80f, -1.84f, 1.98f}, {5.60f, -1.60f, 2.04f}};
static inline float top_y(float x) {
	const float u = x + 0.10f * gn(V(x * 2.0f, 0.4f, 0.9f), 75);
	return 5.02f + 0.08f * u - 0.30f * step01(-0.92f, -1.10f, u) + 0.24f * step01(0.70f, 0.84f, u) - 0.42f * step01(1.72f, 1.86f, u);
}
// 底下那面墙：掀掉了外头一层才露出来的，平整，只有一圈一圈裂开时停住的印子；石皮就是从它上头揭起来的，所以两边的起伏对得上
static inline float under_z(v3 p) { return -0.30f + 0.17f * gn(V(p.x * 0.42f, p.y * 0.36f, 0.4f), 11) + 0.050f * gn(V(p.x * 1.1f, p.y * 0.9f, 1.4f), 12); }
// 石皮的下沿：一截一截的断茬，从左下往右上。右边当中往上缺进去一块，就是摔在脚前头的那片
struct at2 { float x, y; };
static const at2 RIM[] = {{-3.40f, 1.02f}, {-2.02f, 1.52f}, {-1.86f, 1.84f}, {-1.16f, 2.02f}, {-1.06f, 1.86f}, {-0.22f, 2.26f}, {-0.02f, 2.88f}, {0.62f, 3.02f}, {0.98f, 2.72f}, {1.52f, 2.98f}, {1.62f, 3.26f}, {3.40f, 3.86f}};
// 离这条边多远：正的在边上头（有石皮的那边）
template <int N> static float above(const at2 (&R)[N], float x, float y) {
	float best = 1e9f, up = 1.0f;
	for (int i = 0; i + 1 < N; i++) {
		const float ex = R[i + 1].x - R[i].x, ey = R[i + 1].y - R[i].y, u = sat(((x - R[i].x) * ex + (y - R[i].y) * ey) / (ex * ex + ey * ey));
		best = std::fmin(best, sqr(x - R[i].x - u * ex) + sqr(y - R[i].y - u * ey));
		if (x >= R[i].x && x < R[i + 1].x) up = y > R[i].y + ey * (x - R[i].x) / ex ? 1.0f : -1.0f;
	}
	return up * std::sqrt(best);
}
static inline float torn(v3 p, int s) { return 0.045f * gn(V(p.x * 2.4f, p.y * 2.4f, 0.4f), s) + 0.030f * facets(p * V(1, 1, 0.5f), 0.26f, s + 1) + 0.012f * facets(p, 0.09f, s + 2); }
static inline float lift(float in, float x) {                                         // 离墙多远：下沿最远，越往上越贴；左头翘得多，右头还连着
	const float g = 0.40f + 0.60f * step01(2.3f, -1.4f, x), u = std::fmax(in, 0.0f) / 1.25f;
	return 0.50f * g / (1.0f + u * u * (1.0f + 2.2f * u));
}
// 裂开时一停一停的印子：从石皮撕开的那一头（左边，翘得最高）往外散。离那头近的密，越远越稀，一道比一道浅；两道断过，当中有一大截干脆没有
static float arrest(v3 p) {
	const float cx = p.x + 2.30f, cy = p.y - 1.62f, r = std::hypot(cx, 0.86f * cy) + 0.11f * gn(p * V(0.9f, 0.9f, 0.2f), 31) + 0.030f * gn(p * V(2.6f, 2.6f, 0.4f), 32), turn = std::atan2(cy, cx) + 0.10f * gn(p * 1.3f, 35);
	static const float R[] = {0.0f, 0.40f, 0.52f, 0.82f, 1.14f, 1.62f, 2.80f, 3.90f, 9.0f}, HIGH[] = {0.80f, 0.40f, 1.15f, 0.70f, 0.95f, 0.65f, 0.50f, 0.0f};
	int k = 0; while (k < 6 && r > R[k + 1]) k++;
	const float gone = k == 3 ? step01(0.10f, 0.20f, std::fabs(turn + 0.98f)) : k == 5 ? step01(0.15f, 0.27f, std::fabs(turn + 0.66f)) : k == 6 ? step01(-0.60f, -0.42f, turn) : 1.0f;          // 断两处；最外头那道只剩上半截
	const float in = R[k + 1] - r, long_ = std::fmin(R[k + 1] - R[k], 0.55f);
	return k < 6 || in < long_ ? HIGH[k] * gone * (in < 0.050f ? in / 0.050f : std::fmax(0.0f, 1.0f - (in - 0.050f) / long_)) : 0.0f;          // 往外慢慢鼓起来，到头一道坎落下去
}
static float wall(v3 p) {
	const v3 w = p + V(gn(p * 0.9f, 1), 0.3f * gn(p * 0.9f + V(31, 0, 0), 2), 0) * 0.07f;
	const float b = bed0(w), ring = arrest(p);
	const shard s = shards(w.x, b, -3.2f, -0.6f, 3.2f, 6.2f, 2, 59, 0.30f, -DIP, [](float, float, float a, float h) { return step01(3.0f, 1.5f, std::fmin(a, h)) * 0.90f + 0.10f; });
	const float r = shard_out(s, w.x, b, 0.08f, 0.16f, 0.12f, 0.005f);
	return (p.z - under_z(p) - r - 0.022f * ring * step01(0.2f, 0.8f, p.y) + 0.030f * std::fmax(0.0f, facets(V(p.x * 0.8f, p.y, 0.3f), 1.30f, 34))) * 0.92f;
}
// 一层石皮：里子在 z0，厚 t，下沿离断边 in；外头这面多崩掉一点，看得见它有多厚
static inline float leaf(v3 p, float z0, float t, float in, float slope) {
	const float u = sat((p.z - z0) / std::fmax(t, 0.03f));
	return smax(std::fmax((z0 - p.z) / slope, (p.z - z0 - t) / slope), -(in - 0.45f * t * u), 0.010f) * 0.92f;
}
static float flake(v3 p) {
	// 顺着断口往上有两道裂，三大块各翘各的；最左边那块已经松了，坠下来一拃，往外斜着，跟旁边那块当中张着一道口
	const float c0 = p.x - (-1.12f + 0.16f * (p.y - 2.0f) + 0.05f * gn(V(p.y * 1.3f, 0.3f, 0.6f), 38)), c1 = p.x - (0.34f + 0.22f * (p.y - 3.0f) + 0.05f * gn(V(p.y * 1.3f, 0.3f, 1.6f), 39));
	const int k = c0 < 0.0f ? 0 : c1 < 0.0f ? 1 : 2;
	const float open_ = 0.012f + 0.045f * step01(3.9f, 1.8f, p.y), apart = k == 0 ? -c0 : k == 1 ? std::fmin(c0, -c1 + 0.03f) : c1;
	if (!k) p = into(p - V(-1.7f, 2.4f, 0.1f), 0.05f, 0.06f, 0.045f) + V(-1.7f, 2.4f, 0.1f) + V(0.02f, 0.10f, -0.06f);
	const float in = above(RIM, p.x, p.y) + torn(p, 16);
	if (in < -0.7f) return 0.6f;
	static const float OFF_[3] = {0.030f, -0.020f, 0.015f};
	const float up = lift(in, p.x), z0 = under_z(p) + up + OFF_[k] * step01(1.6f, 0.2f, in), slope = 1.0f + 0.30f * step01(1.5f, 0.0f, in);
	const float t1 = 0.150f + 0.030f * gn(V(p.x * 0.7f, p.y * 0.7f, 5.4f), 18), t2 = 0.135f + 0.040f * gn(V(p.x * 0.9f, p.y * 0.8f, 7.4f), 19);
	// 本身又分两层，外头那层断得更靠上，断得也更碎
	const float in2 = in - 0.13f - 0.17f * step01(-0.05f, 0.05f, gn(V(p.x * 1.1f, p.y * 0.5f, 2.4f), 20)) - 0.05f * std::fabs(facets(p * V(1, 1, 0.4f), 0.34f, 21));
	return smax(std::fmin(leaf(p, z0, t1, in, slope), leaf(p, z0 + t1 - 0.012f, t2, in2, slope)), (open_ - apart + 0.02f * facets(p, 0.16f, 40)) * 0.9f, 0.008f);
}
// 再上头还有一层，只剩左边一角，下沿也是斜的，不跟底下那条平行
static const at2 RIM2[] = {{-3.40f, 3.30f}, {-1.62f, 3.44f}, {-1.48f, 3.72f}, {-0.46f, 3.86f}, {-0.30f, 4.18f}, {0.72f, 4.34f}, {0.90f, 4.66f}, {3.40f, 5.10f}};
static float over(v3 p) {
	if (p.y < 2.9f) return 0.6f;
	const float in = above(RIM2, p.x, p.y) + 1.2f * torn(p, 36);
	if (in < -0.6f) return 0.6f;
	const float z0 = under_z(p) + lift(above(RIM, p.x, p.y), p.x) + 0.20f, up = 0.10f * step01(0.9f, 0.0f, in);
	return leaf(p, z0, 0.24f + up + 0.04f * gn(V(p.x * 0.8f, p.y * 0.8f, 9.4f), 37), in, 1.10f);
}
// 掉下来的那片：平着拍在地上碎了，几片还挨着，看得出原来是一块
static const fallen B[] = {
	{{ 0.10f, 0.13f, 0.92f}, {0.38f, 0.080f, 0.25f},  0.24f,  0.10f,  0.06f, 21, 0.014f},
	{{ 0.76f, 0.10f, 0.98f}, {0.26f, 0.075f, 0.21f}, -0.16f, -0.06f, -0.16f, 22, 0.014f},
	{{ 0.40f, 0.07f, 1.24f}, {0.17f, 0.060f, 0.10f},  0.60f,  0.12f,  0.05f, 23, 0.012f},
	{{-0.52f, 0.07f, 1.12f}, {0.13f, 0.055f, 0.11f}, -0.80f,  0.08f,  0.14f, 24, 0.012f},
	{{-1.92f, 0.17f, 0.42f}, {0.27f, 0.18f, 0.22f},   0.40f, -0.14f,  0.18f, 25, 0.018f},
};
static float blocks_d(v3 p) { float d = 9.0f; for (const fallen& k : B) d = std::fmin(d, fallen_d(p, k)); return d; }
static inline float heap(float x, float z) { return 0.05f + 0.20f * step01(0.70f, 0.10f, z) * (0.6f + 0.6f * gn(V(x * 0.8f, 0.3f, 0.4f), 62)) - 0.42f * step01(0.95f, 1.45f, z + 0.16f * gn(V(x * 1.1f, 0.3f, 0.6f), 65)) + 0.04f * gn(V(x * 1.7f, 0.2f, z * 1.7f), 63); }
static float bed(v3 p) { return bed0(mir(p)); }
static float shape(v3 p) {
	p = mir(p);
	const float b = bed0(p);
	float d = std::fmin(wall(p), std::fmin(flake(p), over(p)));
	const float in = from_side(p, EDGE, b, 0.110f, 61);
	d = trim(d, p, in, 0.55f, 1.65f);
	d = smax(d, (p.y - top_y(p.x) + 0.14f * facets(p * V(1, 0.4f, 1), 0.7f, 72)) * 0.9f, 0.04f);
	d = std::fmax(d, -1.30f - p.z);
	d = std::fmin(d, blocks_d(p));
	const float ends = std::fmax(-2.34f - p.x, p.x - 2.46f + 0.12f * gn(V(p.z * 2.0f, 0.3f, 0.2f), 66));
	d = smin(d, std::fmax((p.y - heap(p.x, p.z) - 0.02f * gn(p * 5.1f, 64)) * 0.9f, ends), 0.04f);
	if (p.y < 0.6f) d = std::fmin(d, scree(p, 0.075f, 319, [](float x, float z) { return step01(-2.2f, -2.0f, x) * step01(2.4f, 2.1f, x) * step01(1.36f, 1.05f, z) * (0.25f + 0.6f * bell(x + 0.6f, 0.9f)); }, heap));
	if (p.y < 0.5f) d = std::fmin(d, scree(p, 0.036f, 323, [](float x, float z) { return 0.6f * step01(-2.2f, -2.0f, x) * step01(2.4f, 2.1f, x) * (0.35f + 0.65f * bell(x + 0.5f, 1.2f)) * step01(1.42f, 1.1f, z); }, heap));
	return d;
}
static v3 turned(v3 p, v3& n) { p = mir(p); n = mir(n); return blocks_d(p) < 0.03f ? follow(B, p, n) : facing(p, n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.90f, 0.62f, -11.0f, 4.4f, 5.1f); return c; }          // 跟洞口、崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_face_03", 0.28f, 0.95f, 5.0f, 9.2f, 4.9f, 0.9f, 0.45f); return c; }
static float grit(v3 p) { return mix(0.60f, 1.0f, step01(-0.12f, 0.22f, gn(p * 0.6f, 93))); }
extern "C" void prepare() {
	const float c = DRY ? 0.022f : QUICK ? 0.018f : 0.012f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.003f * gn(p * 11.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	knock(G, QUICK ? 420 : 700, 0.022f, 0.11f, 5, [](v3 p, v3 n) { return step01(0.05f, 0.25f, p.y); });
	knock(G, QUICK ? 420 : 900, 0.014f, 0.07f, 7, [](v3 p, v3 n) { return 0.6f * step01(0.05f, 0.25f, p.y); }, true);
	redistance(G, 6);
	field big = G;
	const float f = QUICK ? 0.0135f : 0.0085f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	keep_big(G, 0.002f, 1500);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
// 新崩开的断面：石皮的边，和它后头那片刚露出来的墙
static float fresh(v3 p) { const float in = above(RIM, -p.x, p.y); return 0.65f * step01(-0.45f, -0.10f, in) * step01(0.45f, 0.20f, in) * step01(-0.15f, 0.20f, gn(p * 0.9f + V(0, 9, 4), 91)); }
static const crack CRACK[] = {{norm(V(-0.80f, 0.55f, 0.1f)), 1.30f, 0.05f, 0.9f, 141}, {norm(V(-0.90f, -0.20f, 0.3f)), -0.60f, 0.06f, 0.6f, 145}};
static const seam SEAM[] = {{0.92f, 0.018f, 0.016f, 171}};
static const float LOW = 0.25f;
static const inkline INK[] = {{1, -1.10f, 0.10f, 4.60f, 1.6f, 1}, {1, -0.80f, 0.04f, 4.50f, 2.2f, 2}, {1, 1.30f, 0.06f, 4.30f, 2.0f, 3}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) {
	const float hang = gn(V(p.x * 6.0f, p.y * 0.8f, p.z * 6.0f), 222) + 0.5f * gn(V(p.x * 17.0f, p.y * 1.9f, p.z * 17.0f), 227);
	return sat(0.50f * step01(0.7f, 0.1f, p.y) + 0.35f * hang + 0.45f * sat(flow - 0.4f) + 0.15f);
}
static float polish(v3 p) { return 0.0f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 1.0f;
static const float PITS = 0.4f;
#define UNDER
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
