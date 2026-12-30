// 水边·薄石檐：地底的水年年涨落，贴着水面往石头里啃进去一道槽，上头就剩一条薄薄的石檐探在水上。檐子断过：左边掉了一截，斜在水里，一个角还翘着；右边一截裂开了往下沉着。
// 人踩的是檐子后头那一整片平石头，薄薄地起了几层皮，低处汪着水。
// 四米宽，左右能一直接下去，接缝正好是石头上的一道裂。人踩的面是 y = 0，水面在 -0.60，底下做到 -1.0，插在水里。
#include "core.hpp"
static const box BOX = {{-2.24f, -1.06f, -1.30f}, {2.24f, 0.50f, 1.96f}};
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.22f
#include "cave_scan.hpp"

// 四米一个轮回的噪声：x 绕成一个圈取，右头跟左头自己就接上了。f 一米几下
static inline float ring_(float x, float f, float z, int s) { const float r = f * 0.6366f, a = 1.5707963f * x; return gn(V(std::cos(a) * r, z * f + s * 2.7f, std::sin(a) * r), s); }
static float bed(v3 p) { return p.y + 0.030f * p.x + 0.03f * gn(p * 0.7f, 71) + 0.010f * gn(p * 2.3f, 72); }
static const float WET = -0.60f;                                                   // 水面

// ---------------- 檐子：一截一截的 ----------------
struct lip_ { float x0, x1, z, down, sag, lean, thick; int s; };                   // 从哪到哪、探到多前、整截沉了多少、前头再往下垂多少、断缝斜多少、多厚
static const lip_ LIP[] = {
	{-2.40f, -1.30f, 1.50f, 0.000f, 0.020f,  0.22f, 0.20f, 1},
	{-0.40f,  0.72f, 1.66f, 0.010f, 0.045f, -0.26f, 0.17f, 2},
	{ 0.745f, 1.20f, 1.28f, 0.000f, 0.000f, -0.26f, 0.23f, 3},
	{ 1.225f, 2.40f, 1.50f, 0.050f, 0.110f,  0.12f, 0.19f, 4},
};
static float skinny(float x, float z) { return 0.010f * gn(V(x * 2.2f, 0.3f, z * 1.6f), 51) + 0.004f * gn(V(x * 7.0f, 0.3f, z * 5.0f), 52); }
// 石头面上起皮：两三厘米厚的一层，一片有一片没有，边是断开的
static float peel(float x, float z) {
	const float a = gn(V(x * 0.75f, 0.4f, z * 0.9f), 53) + 0.30f * gn(V(x * 2.6f, 0.4f, z * 2.6f), 54), b = gn(V(x * 1.3f, 0.9f, z * 1.5f), 55) + 0.30f * gn(V(x * 4.0f, 0.9f, z * 4.0f), 56);
	return -0.026f * step01(0.10f, 0.125f, a) - 0.017f * step01(0.16f, 0.185f, b);
}
static const float PUD = -0.034f;                                                 // 低处汪着的水有多高
static float ledge_z(float x) { return -0.70f + 0.62f * ring_(x, 0.95f, 0.3f, 57) + 0.10f * ring_(x, 3.2f, 0.4f, 58); }
static float top_y(float x, float z) {                                             // 人踩的那片石头面
	const float dip = 0.030f * step01(-0.05f, -0.40f, gn(V(x * 0.62f + 3.0f, 0.7f, z * 1.1f), 59));
	return -0.004f + skinny(x, z) + peel(x, z) - dip;
}
static const float STEP[2] = {0.088f, 0.205f};                                     // 后头高起来的两级，各有多高
static float step_z(float x, int i) { return i ? -0.88f + 0.30f * gn(V(x * 1.1f, 0.5f, 0.2f), 60) - 0.9f * step01(0.30f, 0.62f, x) - 0.9f * step01(-1.30f, -1.62f, x) : ledge_z(x); }          // 上头那级只有当中偏左的一截
static float floor_(float x, float z) { return z < step_z(x, 1) ? STEP[1] : z < step_z(x, 0) ? STEP[0] : top_y(x, z); }
static float part(v3 p, const lip_& k) {
	if (p.z < 0.55f) return 9.0f;
	const v3 q = p + V(gn(p * 1.7f, 61), 0.3f * gn(p * 1.7f + V(9, 0, 0), 62), gn(p * 1.7f + V(0, 9, 0), 63)) * 0.045f;
	const float u = q.x + k.lean * (q.z - 1.0f), out = std::fmax(p.z - 0.92f, 0.0f), top = skinny(p.x, p.z) + peel(p.x, p.z) - k.down - k.sag * out - 0.05f * out * out;
	const float under = top - p.y, st = strata(p.y + 0.02f * q.x, q, 0.062f, 30 + k.s, 0.5f), fc = facets(q * V(1, 0.7f, 1), 0.30f, 64 + k.s), chip_ = 0.018f * facets(q, 0.10f, 65);
	const float front = (q.z - k.z - 0.13f * gn(V(q.x * 1.5f, 0.2f, k.s * 2.0f), 66) - 0.07f * fc - 0.045f * st + chip_) * 0.90f;
	const float ends = std::fmax(k.x0 - u, u - k.x1) + 0.030f * fc + 0.020f * st + chip_;
	const float thin = k.thick * (1.0f - 0.30f * sat(out / 0.8f)) + 0.030f * gn(V(q.x * 2.0f, 0.6f, q.z * 2.0f), 67);
	float d = smax(smax(front, ends, 0.018f), smax(-under * 0.95f, (under - thin) * 0.85f, 0.012f), 0.016f);
	return std::fmax(d, 0.60f - p.z);
}
// 水啃出来的槽：贴着水面最深，顶是平的，底下斜着出来。有两处石头硬，没啃动，檐子就靠它们托着
static float back_z(v3 p) {
	const float hard = std::fmax(bell(p.x + 0.22f + 0.05f * gn(p * 2.0f, 69), 0.20f), 0.8f * bell(p.x - 1.42f, 0.17f)), deep = (0.62f + 0.16f * gn(V(p.x * 1.1f, 0.3f, 0.6f), 70) + 0.05f * gn(V(p.x * 4.0f, p.y * 3.0f, 0.6f), 68)) * (1.0f - 0.72f * hard);
	const float t = (-0.20f - p.y) / 0.46f;                                          // 0 在檐子底下，1 到槽的下沿（在水里）
	const float bite = t < 0.0f ? 0.0f : t < 0.55f ? std::pow(t / 0.55f, 0.45f) : std::pow(sat(1.0f - (t - 0.55f) / 0.75f), 0.9f);
	return 1.02f + 0.06f * gn(V(p.x * 1.3f, 0.8f, 0.3f), 73) - deep * bite + 0.55f * step01(-0.72f, -1.0f, p.y);
}
static float rocks(v3 p) {
	const float st = strata(p.y, p, 0.085f, 74, 0.7f), fc = facets(p * V(1, 0.8f, 1), 0.26f, 75);
	float d = std::fmax((p.z - back_z(p) - 0.030f * st - 0.035f * fc * step01(-0.18f, -0.02f, p.y)) * 0.75f, (p.y - top_y(p.x, p.z)) * 0.90f);
	for (const lip_& k : LIP) d = std::fmin(d, part(p, k));
	if (p.z < 0.2f) for (int i = 0; i < 2; i++) {
		const float zf = step_z(p.x, i) + 0.040f * facets(p * V(1, 0.6f, 1), 0.19f, 76 + i) + 0.022f * strata(p.y + 0.02f * p.x, p, 0.034f, 78 + i, 0.4f);
		d = std::fmin(d, smax((p.z - zf) * 0.85f, (p.y - STEP[i] - skinny(p.x * 1.3f, p.z + 3.0f * i) - 0.6f * peel(p.x + 5.0f, p.z + 2.0f * i)) * 0.90f, 0.008f));
	}
	return d;
}
static const fallen F[] = {
	{{-0.86f, -0.475f, 1.40f}, {0.43f, 0.080f, 0.30f},  0.42f, -0.10f,  0.36f, 1, 0.012f},          // 掉下去的那一截，左头在水里
	{{-1.18f, -0.640f, 1.62f}, {0.20f, 0.090f, 0.16f}, -0.50f,  0.20f,  0.14f, 2, 0.012f},
	{{-0.44f, -0.600f, 1.70f}, {0.15f, 0.075f, 0.11f},  0.80f,  0.30f, -0.22f, 3, 0.010f},
	{{ 1.06f, -0.620f, 1.52f}, {0.17f, 0.085f, 0.13f},  0.30f,  0.18f,  0.30f, 4, 0.010f},
	{{-1.62f,  0.110f, -0.96f}, {0.13f, 0.065f, 0.10f},  0.50f,  0.10f,  0.20f, 5, 0.010f},          // 后头台子上的
	{{ 0.56f,  0.115f, -0.94f}, {0.10f, 0.050f, 0.08f}, -0.40f,  0.16f, -0.14f, 6, 0.010f},
};
static float loose(v3 p) {                                                         // 散着的：掉下去的几块、台子脚下的碎石
	float d = 9.0f;
	for (const fallen& f : F) d = std::fmin(d, fallen_d(p, f));
	if (p.y > -0.12f && p.y < 0.40f && p.z < -0.35f) d = std::fmin(d, scree(p, 0.030f, 313, [](float x, float z) { const float l = step_z(x, 0), m = step_z(x, 1); return 0.65f * step01(l + 0.16f, l + 0.03f, z) * step01(l - 0.01f, l + 0.02f, z) + 0.35f * step01(m + 0.10f, m + 0.02f, z) * step01(m - 0.01f, m + 0.02f, z); }, floor_));
	return std::fmax(d, std::fabs(p.x) - 2.05f);
}
static float shape(v3 p) {
	float d = rocks(p) + 0.12f * std::fmax(std::fabs(p.x) - 1.985f, 0.0f);            // 过了格线往里缩一点，藏进隔壁那一截里头
	d = std::fmax(d, std::fabs(p.x) - 2.12f);
	return std::fmax(std::fmax(d, -1.24f - p.z), -0.96f - p.y);
}
static v3 turned(v3 p, v3& n) { return follow(F, p, n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.55f, 0.70f, -4.0f, 7.3f, 1.9f, 1.0f, 0.5f); return c; }          // 跟洞壁、洞口同一张，取另一处
static const coat& FINE() { static const coat c("rock_2", 0.18f, 0.85f, 0.0f, 1.1f, 0.3f, 0.8f, 0.5f); return c; }
static float film(v3 p) { return p.y > -0.12f && p.y < 0.02f && p.z > ledge_z(p.x) + 0.02f && p.z < 1.0f ? step01(PUD + 0.006f, PUD - 0.004f, top_y(p.x, p.z)) : 0.0f; }          // 低处汪着水：1 是水
static float grit(v3 p) { return mix(0.75f, 0.35f, step01(-0.22f, -0.32f, p.y)) * (1.0f - 0.7f * film(p)); }                    // 槽里水磨过，纹浅
extern "C" void prepare() {
	const float c = QUICK ? 0.0110f : 0.0072f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.2f);
	redistance(G, 4);
	if (!DRY) {
		auto dry = [](v3 p) { return step01(-0.30f, -0.18f, p.y); };
		knock(G, QUICK ? 220 : 320, 0.018f, 0.08f, 5, [&](v3 p, v3 n) { return dry(p) * step01(0.85f, 1.05f, p.z); });
		knock(G, QUICK ? 260 : 420, 0.009f, 0.040f, 7, [&](v3 p, v3 n) { return 0.7f * dry(p); }, true);
	}
	keep_big(G, 0.02f, 300);
	field big = G;
	fill(big, BOX.lo, BOX.hi, c, [&](v3 p) { return std::fmin(G.at(p), loose(p)); }, 1.8f);
	const float f = QUICK ? 0.0095f : 0.0052f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.96f, 0.05f, 0.26f)), 0.74f, 0.03f, 0.8f, 141}, {norm(V(0.90f, 0.10f, -0.42f)), -1.52f, 0.05f, 0.7f, 151}, {norm(V(0.42f, 0.0f, 0.90f)), 0.36f, 0.06f, 0.6f, 161}};
static const seam SEAM[] = {{-0.10f, 0.012f, 0.014f, 171}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.35f + 0.6f * step01(-0.05f, -0.45f, p.y) + 0.45f * gn(p * V(1.6f, 1.0f, 1.6f), 222)); }
static float polish(v3 p) { return 0.55f * step01(-0.20f, -0.34f, p.y); }
static float flood(v3 p) { return 0.8f * step01(-0.26f, -0.42f, p.y + 0.03f * gn(p * 2.0f, 335)); }          // 常泡着的一截：挂泥，一道一道水位线
static float gloom(v3 p) { return 0.0f; }
#define FLOOD_Y -0.30f
static const float FILM = 1.0f;
static const float PITS = 0.15f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
static float skin(v3 p) {
	const float d = rock_face(p), w = film(p);
	return w > 0.02f && d < 0.03f && d > -0.03f ? mix(d, (p.y - PUD) * 0.95f, w) : d;
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_coat(p, n, flow, ao, cave, edge);
	const float w = film(p);
	c.alb = c.alb * mix(1.0f, 0.42f, w); c.rough = mix(c.rough, 0.06f, w); c.damp = mix(c.damp, 1.0f, w);
	return c;
}
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
