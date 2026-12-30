// 水边·地底的泥滩：地底河退了水，淤泥一层一层露出来。水停一回留一道坎，弯弯扭扭七八道；上半截晾干了，裂成一片一片，边儿翘着；下半截还是湿的，亮的。
// 一条小水沟从人脚边扭到水里，把一道道坎冲断，到了水边散成两股。洞顶滴水砸出来一窝小坑，坑里汪着水。几块石头半截陷在泥里，朝水那边拖着一条冲出来的窝。
// 四米宽，左右能一直接下去。人踩的面是 y = 0，往前一路斜到水里：水面在 -0.60，底下做到 -0.98。
#include "core.hpp"
static const box BOX = {{-2.24f, -1.04f, -1.30f}, {2.24f, 0.34f, 3.30f}};
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.45f
#include "cave_scan.hpp"

static const float WET = -0.60f;
// 四米一个轮回：x 绕成一个圈，右头跟左头自己就接上了。离得近的两点，圈上量的跟平面上量的差不多
static inline v3 loop(float x, float z) { const float a = 1.5707963f * x; return V(std::cos(a) * 0.63662f, z, std::sin(a) * 0.63662f); }
static inline float ln(float x, float z, float f, int s) { v3 q = loop(x, z) * f; q.y += s * 2.7f; return gn(q, s); }
static inline float away(float x) { return x - 4.0f * std::floor(x * 0.25f + 0.5f); }          // 左右绕过来量的远近

// ---------------- 小水沟：先走出折线 ----------------
struct wayp { float x, z, w; };
static const wayp RUN[] = {{0.52f, 0.30f, 0.018f}, {0.60f, 0.62f, 0.026f}, {0.30f, 0.90f, 0.030f}, {0.36f, 1.18f, 0.034f}, {0.02f, 1.46f, 0.036f}, {0.10f, 1.74f, 0.040f}, {-0.26f, 2.02f, 0.046f}, {-0.30f, 2.34f, 0.060f}, {-0.52f, 2.72f, 0.085f}, {-0.60f, 3.10f, 0.11f}};
static const wayp RUN2[] = {{0.02f, 2.12f, 0.030f}, {0.24f, 2.34f, 0.040f}, {0.22f, 2.62f, 0.055f}, {0.40f, 3.00f, 0.080f}};
static const wayp RUN3[] = {{0.98f, 0.72f, 0.012f}, {0.80f, 0.96f, 0.017f}, {0.58f, 1.06f, 0.020f}, {0.34f, 1.18f, 0.024f}};
template <int N> static void near_run(const wayp (&R)[N], float x, float z, float* d, float* w) {
	for (int i = 0; i + 1 < N; i++) {
		const float ax = away(x - R[i].x), az = z - R[i].z, bx = R[i + 1].x - R[i].x, bz = R[i + 1].z - R[i].z, t = sat((ax * bx + az * bz) / (bx * bx + bz * bz)), e = std::hypot(ax - bx * t, az - bz * t) - mix(R[i].w, R[i + 1].w, t);
		if (e < *d) { *d = e; *w = mix(R[i].w, R[i + 1].w, t); }
	}
}
static float gully(float x, float z, float* w) {
	const float qx = x + 0.055f * ln(x, z, 2.6f, 21) + 0.018f * ln(x, z, 8.0f, 22), qz = z + 0.045f * ln(x, z, 2.6f, 23);
	float d = 9.0f; *w = 0.03f; near_run(RUN, qx, qz, &d, w); near_run(RUN2, qx, qz, &d, w); near_run(RUN3, qx, qz, &d, w); return d;
}
// 滴水砸的坑：在哪、多大
static const wayp PIT[] = {{-1.18f, 0.92f, 0.062f}, {-1.04f, 1.06f, 0.040f}, {-1.30f, 1.10f, 0.034f}, {-0.96f, 0.88f, 0.024f}, {-1.16f, 1.20f, 0.021f}, {-1.42f, 0.90f, 0.026f}, {-0.84f, 1.08f, 0.018f}};

// ---------------- 泥面 ----------------
static float slope_(float x, float z) {                                             // 没有坎的时候多高：人脚下平，往前越来越斜，快到水里又缓下来
	const float q = z - 0.58f + 1.55f * ln(x, 0.45f * z, 0.80f, 31) + 0.46f * ln(x, 0.6f * z, 2.0f, 32) + 0.060f * ln(x, z, 6.5f, 33), s = 0.24f * std::log(1.0f + std::exp(q / 0.24f));
	return -0.345f * s + 0.030f * sqr(std::fmax(s - 0.9f, 0.0f));
}
static float dry_at(float x, float z, float h) {                                     // 晾干了几成：只有地势高的那两三片干透了，别处还潮着
	const float high = step01(-0.27f, -0.10f, h + 0.10f * ln(x, z, 1.5f, 41) + 0.03f * ln(x, z, 5.0f, 42));
	return high * step01(-0.20f, 0.12f, ln(x, z, 0.95f, 44) + 0.30f * ln(x, z, 2.6f, 40) + 0.08f * ln(x, z, 9.0f, 39));
}
// 一道一道的坎：水停在哪儿就留一道，高矮不一，有几道走着走着就淡没了
static const float MARK[] = {0.0f, 0.052f, 0.118f, 0.158f, 0.252f, 0.330f, 0.372f, 0.470f, 0.545f, 0.640f, 0.760f, 0.920f, 1.200f, 9.0f};
static float bench(float h, float x, float z, float* edge) {
	const float t = -h; if (t < 0.004f) { *edge = 0; return h; }
	int k = 0; while (k < 11 && t >= MARK[k + 1]) k++;
	const float tall = MARK[k + 1] - MARK[k], f = (t - MARK[k]) / tall, at = 0.70f + 0.10f * ln(x, z, 3.2f, 43), wide = (0.014f + 0.016f * rnd1(k, 46)) / tall;
	const float hard = (0.45f + 0.55f * rnd1(k, 45)) * step01(-0.20f, 0.10f, ln(x, 1.7f * k, 1.0f, 47)), drop = step01(at - wide, at + 0.3f * wide, f), g = mix(f, 0.40f * f + 0.60f * drop, hard);
	*edge = hard * bell((f - at) * tall + 0.002f, 0.010f);
	return -(MARK[k] + g * tall);
}
static float mud_y(float x, float z, float* edge = nullptr, float* pool = nullptr) {
	const float h = slope_(x, z); float e = 0, w = 0.03f, y = bench(h, x, z, &e);
	y += 0.012f * ln(x, z, 1.9f, 51) + 0.006f * ln(x, z, 6.0f, 52);
	const float d = gully(x, z, &w), deep = 0.022f + 0.42f * w;
	y += 0.010f * bell(d - 0.035f, 0.030f);                                             // 沟沿上淤起来一点
	y -= deep * step01(0.020f + 0.25f * w, -0.8f * w, d) * step01(-0.72f, -0.50f, y);
	if (pool) *pool = step01(0.2f * w, -0.6f * w, d) * 0.8f;
	for (const wayp& p : PIT) {
		const float r = std::hypot(away(x - p.x), (z - p.z)) / p.w; if (r > 2.4f) continue;
		y += p.w * (0.20f * bell(r - 1.18f, 0.26f) - 0.42f * step01(1.05f, 0.25f, r));
		if (pool) *pool = std::fmax(*pool, step01(0.92f, 0.70f, r));
	}
	if (edge) *edge = e;
	return std::fmax(y, -0.90f + 0.02f * ln(x, z, 1.3f, 53));
}
static const fallen F[] = {
	{{-1.62f, -0.035f, 0.55f}, {0.21f, 0.120f, 0.16f},  0.45f,  0.12f,  0.22f, 1, 0.05f},
	{{-1.28f, -0.045f, 0.42f}, {0.09f, 0.055f, 0.08f}, -0.60f,  0.20f, -0.10f, 2, 0.03f},
	{{ 1.28f, -0.265f, 1.42f}, {0.30f, 0.150f, 0.20f}, -0.30f,  0.10f, -0.20f, 3, 0.06f},
	{{ 1.66f, -0.300f, 1.62f}, {0.12f, 0.075f, 0.10f},  0.80f,  0.14f,  0.20f, 4, 0.03f},
	{{-0.78f, -0.470f, 2.08f}, {0.14f, 0.090f, 0.11f},  0.20f,  0.10f,  0.24f, 5, 0.03f},
	{{ 0.86f, -0.580f, 2.50f}, {0.21f, 0.120f, 0.15f}, -0.50f, -0.10f,  0.16f, 6, 0.05f},
	{{-1.72f, -0.560f, 2.46f}, {0.27f, 0.130f, 0.18f},  0.60f,  0.16f, -0.18f, 7, 0.05f},
	{{ 0.92f, -0.020f, 0.10f}, {0.11f, 0.055f, 0.08f},  0.35f,  0.12f,  0.14f, 8, 0.03f},
	{{ 0.02f, -0.300f, 1.62f}, {0.07f, 0.050f, 0.06f}, -0.20f,  0.20f, -0.30f, 9, 0.02f},
	{{-0.20f, -0.045f,-0.55f}, {0.13f, 0.065f, 0.10f},  0.90f,  0.10f,  0.10f, 10, 0.03f},
	{{ 1.02f, -0.345f, 1.70f}, {0.06f, 0.040f, 0.05f},  0.40f,  0.10f,  0.12f, 11, 0.02f},
	{{-1.02f, -0.505f, 2.22f}, {0.07f, 0.045f, 0.06f}, -0.70f,  0.12f,  0.10f, 12, 0.02f},
};
// 河里滚过的石头：没有利棱，几面磨平了，一头大一头小
static float cobble(v3 p, const fallen& f) {
	const v3 q = into(p - f.at, f.yaw, f.pitch, f.roll); const float big = f.r.x + f.r.y + f.r.z;
	if (len(q) > 1.6f * big) return len(q) - big;
	const v3 w = q + V(gn(q * (0.9f / f.r.x) + V(f.seed * 3.1f, 0, 0), 81), gn(q * (0.9f / f.r.x) + V(0, f.seed * 3.1f, 0), 82), gn(q * (0.9f / f.r.x) + V(0, 0, f.seed * 3.1f), 83)) * (0.42f * f.r.y);
	const v3 a = V(w.x / f.r.x, w.y / f.r.y, w.z / f.r.z), b = V(a.x / f.r.x, a.y / f.r.y, a.z / f.r.z); const float k0 = len(a);
	float d = k0 * (k0 - 1.0f) / std::fmax(len(b), 1e-3f);
	for (int i = 0; i < 5; i++) {
		const uint32_t h = hsh(i, 5, 9, f.seed); const v3 n = norm(V(rnd(h) - 0.5f, 0.8f * (rnd(mixh(h + 1)) - 0.4f), rnd(mixh(h + 2)) - 0.5f));
		const float far = std::sqrt(sqr(n.x * f.r.x) + sqr(n.y * f.r.y) + sqr(n.z * f.r.z));
		d = smax(d, dot(q, n) - far * (0.55f + 0.26f * rnd(mixh(h + 3))), 0.22f * f.r.y);
	}
	return d;
}
static float stones(v3 p) {
	float d = 9.0f; for (const fallen& f : F) d = std::fmin(d, cobble(p, f));
	if (p.y > -0.75f && p.y < 0.10f) d = std::fmin(d, scree(p, 0.019f, 323, [](float x, float z) { return 0.30f * step01(0.02f, 0.25f, gn(V(x * 1.3f, 0.4f, z * 1.3f), 324)) * step01(2.0f, 1.8f, std::fabs(x)) * step01(3.0f, 2.6f, z); }, [](float x, float z) { return mud_y(x, z) - 0.006f; }));
	return d;
}
static float moat(float x, float z) {                                              // 石头跟前让水淘出来的窝，朝水那边拖长
	float m = 0; for (const fallen& f : F) { const float dx = away(x - f.at.x) / (f.r.x + 0.05f), dz = (z - f.at.z - 0.10f) / (f.r.z + 0.13f); m = std::fmax(m, f.r.y * 0.26f * step01(1.35f, 0.65f, std::sqrt(dx * dx + dz * dz))); }
	return m;
}
static float shape(v3 p) {
	const float g = mud_y(p.x, p.z) - moat(p.x, p.z);
	float d = (p.y - g) * 0.72f;
	d = smin(d, std::fmax(stones(p), std::fabs(p.x) - 2.04f), 0.014f);
	d += 0.12f * std::fmax(std::fabs(p.x) - 1.985f, 0.0f);
	d = std::fmax(d, std::fabs(p.x) - 2.12f);
	return std::fmax(std::fmax(d, std::fmax(-1.24f - p.z, p.z - 3.22f)), -0.96f - p.y);
}
static v3 turned(v3 p, v3& n) { return follow(F, p, n); }
static const coat& MAIN() { static const coat c("rock_2", 0.30f, 0.90f, 0.0f, 0.2f, 1.3f, 1.0f, 0.5f); return c; }          // 石头
static const coat& FINE() { static const coat c("rock_08", 0.10f, 0.60f, 0.0f, 0.2f, 0.8f, 0.8f, 0.5f); return c; }
static const coat& SILT() { static const coat c("damp_beach_sand_02", 0.45f, 1.10f, 25.0f, 0.3f, 0.1f, 1.6f, 0.6f); return c; }          // 湿泥
static const coat& CRUST() { static const coat c("mud_cracked_dry_riverbed_002", 0.60f, 1.25f, 12.0f, 0.4f, 0.7f, 1.6f, 0.6f); return c; }          // 晾干的泥
static float grit(v3 p) { return 0.0f; }
extern "C" void prepare() {
	const float c = QUICK ? 0.0100f : 0.0066f;
	fill(G, BOX.lo, BOX.hi, c, shape, 1.8f);
	redistance(G, 4);
	keep_big(G, 0.02f, 300);
	redistance(G, 2);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float stoned(v3 p) { return step01(0.012f, 0.002f, stones(p)); }
// 晾裂的泥：先裂成一尺见方的大片，大片里头再裂，后裂的走到先裂的跟前就停住。缝有宽有窄，边儿往上翘。返回高低（米），*gap 是缝（0 到 1）
static float plates(float x, float z, float dry, float* gap) {
	*gap = 0; if (dry < 0.02f) return 0.0f;
	const v3 q = loop(x + 0.070f * ln(x, z, 3.0f, 61) + 0.012f * ln(x, z, 13.0f, 60), z + 0.070f * ln(x, z, 3.0f, 62) + 0.012f * ln(x, z, 13.0f, 59));
	const cell a = worley(q * 3.1f, 63, 0.95f), b = worley(q * 7.4f + V(rnd(mixh(a.id + 1)), rnd(mixh(a.id + 2)), rnd(mixh(a.id + 3))) * 40.0f, 64, 0.95f);
	const float e = (a.f2 - a.f1) / 3.1f, e2 = (b.f2 - b.f1) / 7.4f, open = step01(-0.30f, 0.32f, ln(x, z, 1.9f, 67));
	const float w1 = sqr(dry) * (0.0035f + 0.0135f * open), w2 = sqr(dry) * 0.0075f * std::fmax(rnd(mixh(a.id + 9)) - 0.25f, 0.0f) * (0.4f + open);
	const float big = w1 > 0.0012f ? step01(w1, 0.30f * w1, e) : 0.0f, small = w2 > 0.0012f ? 0.75f * step01(w2, 0.25f * w2, e2) : 0.0f;
	*gap = std::fmax(big, small);
	const float curl = step01(0.35f, 0.95f, dry), lift = curl * (0.0060f * (0.25f + rnd(mixh(a.id + 13))) * std::exp(-e / 0.034f) + 0.0028f * std::exp(-e2 / 0.018f) * step01(0.0f, 0.002f, w2)), lean = 0.012f * (rnd(mixh(a.id + 21)) - 0.5f) * curl;
	return lift + lean * 0.5f - (0.004f + 0.75f * w1) * big - 0.0045f * small;
}
struct mudp { float dry, edge, pool, gap, high; };
static mudp mud_at(v3 p) {
	mudp m; m.edge = 0; m.pool = 0; mud_y(p.x, p.z, &m.edge, &m.pool);
	m.dry = dry_at(p.x, p.z, slope_(p.x, p.z)) * (1.0f - 0.9f * m.pool); m.high = plates(p.x, p.z, m.dry, &m.gap);
	return m;
}
static float skin(v3 p) {
	const float d = body(p);
	if (d > 0.05f || d < -0.05f) return d;
	const float st = stoned(p);
	v3 n = G.up(p, 0.020f), m0 = G.up(p, 0.030f);
	float r = d, s = d;
	if (st < 0.99f) {
		const mudp m = mud_at(p); v3 q = V(p.x, p.y, p.z * 0.55f);
		float h = mix(SILT().high(q, m0, 0), CRUST().high(q, m0, 0) * 0.8f, step01(0.35f, 0.8f, m.dry)) * (1.0f - m.pool) + m.high;
		// 湿的那半截：水退的时候留下一道道细纹，顺着坎走
		h += 0.0012f * (1.0f - m.dry) * std::sin(slope_(p.x, p.z) * 6.2831853f / 0.017f + 4.5f * ln(p.x, p.z, 2.6f, 65) + 1.2f * ln(p.x, p.z, 9.0f, 68)) * step01(0.0f, 0.35f, ln(p.x, p.z, 1.6f, 66)) * (1.0f - m.pool);
		s = d - h * step01(0.2f, 0.7f, n.y);
	}
	if (st > 0.01f) { v3 q = turned(p, m0); r = d - MAIN().high(q, m0, 0) - 0.7f * FINE().high(q, m0, 0); }
	return mix(s, r, st);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c; const float st = stoned(p), low = step01(0.05f, -0.03f, p.y - WET + 0.02f * gn(p * 3.0f, 71));                          // 常泡着的
	const mudp m = mud_at(p); v3 q = V(p.x, p.y, p.z * 0.55f), up = G.up(p, 0.030f);          // 坎的立面从前头贴，平的从上头贴，不然立面上拉成一条条
	const float dry = m.dry, tone = mix(SILT().tone(q, up, 0), CRUST().tone(q, up, 0), step01(0.35f, 0.8f, dry)), patch = fbm(loop(p.x, p.z) * 1.6f, 3, 72);
	float t = 0.115f * std::pow(tone, 0.8f) * (1.0f + 0.45f * patch) * mix(0.60f, 1.70f, dry);
	t *= (1.0f + 0.55f * m.edge * dry) * (1.0f - 0.40f * m.edge * (1.0f - dry));                                                  // 干的坎沿上发白，湿的发黑
	t *= mix(1.0f, 0.36f, m.gap) * mix(0.35f, 1.0f, step01(0.05f, 0.65f, ao)) * mix(1.0f, 0.55f, sat(cave)) * (1.0f + 0.25f * sat(edge)) * mix(1.0f, 0.50f, low);
	c.alb = V(1.06f, 1.0f, 0.90f) * clampf(t, 0.012f, 0.5f);
	c.rough = clampf(mix(0.42f, 0.92f, dry) + 0.9f * SILT().rough(q, up, 0) * (1.0f - dry) + 0.16f * patch - 0.10f * low, 0.20f, 1.0f);
	c.damp = sat(1.0f - dry + 0.2f * m.gap);
	c.alb = c.alb * mix(1.0f, 0.42f, m.pool); c.rough = mix(c.rough, 0.07f, m.pool); c.damp = mix(c.damp, 1.0f, m.pool);           // 沟里、坑里汪着水
	if (st > 0.01f) {
		v3 m0 = G.up(p, 0.030f), w = turned(p, m0);
		const float sm = step01(0.030f, -0.004f, p.y - mud_y(p.x, p.z) + 0.02f * gn(p * 9.0f, 73));                                  // 石头脚上糊着泥
		float r = 0.175f * std::pow(MAIN().tone(w, m0, 0), 0.8f) * std::pow(FINE().tone(w, m0, 0), 0.5f) * (1.0f + 0.35f * edge) * mix(1.0f, 0.5f, sat(cave)) * mix(0.35f, 1.0f, step01(0.05f, 0.65f, ao)) * mix(1.0f, 0.60f, low);
		r = mix(r, t * 0.9f, 0.8f * sm);
		c.alb = mix(c.alb, V(1.03f, 1.0f, 0.94f) * clampf(r, 0.012f, 0.6f), st); c.rough = mix(c.rough, clampf(0.62f - 0.18f * low + 0.6f * MAIN().rough(w, m0, 0), 0.25f, 1.0f), st); c.damp = mix(c.damp, 0.55f + 0.35f * low, st);
	}
	return c;
}
#define FLOOR_Y -99.0f
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
