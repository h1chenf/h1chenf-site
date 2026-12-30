// 边石坝：水漫过沿儿流了几百年，沿儿上一点点结出石头，把水兜成一汪一汪的。
// 一只只石头浅盆，沿儿薄、肚子鼓、脚往里收，大小高矮都不一样（十五到四十多公分），一级往后退一截；左后头高出来几汪。前头有一只塌了个口，漏光了，看得见盆壁里一层层的断面。
// 四米宽，左右能一直接下去：接头落在鼓肚子的正中间，那儿的坡是平的，看不出缝。人踩的面是 y = 0，前头降到 -0.60，跟路桥那条串的水岸对得上。
#include "core.hpp"
static const box BOX = {{-2.24f, -1.04f, -1.30f}, {2.24f, 0.62f, 1.84f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_mite.hpp"
#include "cave_tier.hpp"
#define OWN_TURN
#include "cave_scan.hpp"

static float bed(v3 p) { return p.y + 0.04f * gn(p * 0.8f, 71); }
// 四米一个轮回的噪声：x 绕成一个圈取，右头跟左头自己就接上了。f 一米几下
static inline float ring_(float x, float f, float z, int s) { const float r = f * 0.6366f, a = 1.5707963f * x; return gn(V(std::cos(a) * r, z * f + s * 2.7f, std::sin(a) * r), s); }
// 一汪水 = 一只石头浅盆：正中在哪、左右和前后多大、沿儿多高、肚子从沿儿往下多深、盆里多深。高矮、大小都不一样，大盆的脸上还挂着小盆
struct pool_ { float x, z, rx, rz, top, tall, deep, tip; };                        // rx 小于 0 的是去掉了的（太小的几只，留着位置，别的盆的样子才不跟着变）
//                        // tip 盆沿往左高出来几成（年头久了，坐歪了）
static const pool_ LV[] = {
	// 后头高出来的，左边高右边低
	{-1.02f, -1.24f, 0.58f, 0.44f,  0.235f, 0.25f, 0.08f, 0.050f}, {-0.36f, -1.28f, 0.36f, 0.36f,  0.225f, 0.22f, 0.07f, -0.04f}, { 0.20f, -1.30f, -1.0f, 0.26f,  0.180f, 0.18f, 0.06f}, { 1.22f, -1.30f, 0.50f, 0.36f,  0.205f, 0.20f, 0.07f, -0.05f},
	// 挨着人脚后头的一圈矮的
	{ 2.00f, -1.06f, 0.56f, 0.42f,  0.150f, 0.17f, 0.07f}, {-1.50f, -0.96f, -1.0f, 0.27f,  0.185f, 0.21f, 0.06f}, {-0.74f, -0.94f, 0.50f, 0.32f,  0.125f, 0.16f, 0.06f}, { 0.26f, -1.02f, 0.42f, 0.34f,  0.090f, 0.13f, 0.05f}, { 0.88f, -1.04f, 0.32f, 0.36f,  0.135f, 0.17f, 0.06f},
	// 人踩的：三只大的，沿儿就在脚边上
	{ 2.00f, -0.16f, 1.06f, 0.96f,  0.020f, 0.26f, 0.055f}, {-0.64f, -0.22f, 0.88f, 1.00f,  0.008f, 0.30f, 0.050f}, { 0.56f, -0.18f, 0.66f, 0.80f,  0.026f, 0.24f, 0.055f},
	// 往前往下
	{ 2.00f,  0.60f, 0.62f, 0.62f, -0.195f, 0.40f, 0.10f}, {-1.16f,  0.50f, 0.40f, 0.58f, -0.120f, 0.46f, 0.10f}, {-0.36f,  0.62f, 0.50f, 0.60f, -0.250f, 0.36f, 0.09f}, { 0.26f,  0.58f, 0.31f, 0.44f, -0.160f, 0.40f, 0.08f}, { 1.00f,  0.62f, 0.56f, 0.70f, -0.225f, 0.42f, 0.215f},
	{-0.76f,  1.02f, -1.0f, 0.19f, -0.395f, 0.24f, 0.05f}, { 0.42f,  0.98f, -1.0f, 0.20f, -0.430f, 0.24f, 0.05f},
	// 快到水面的
	{ 2.00f,  1.06f, 0.46f, 0.46f, -0.455f, 0.42f, 0.07f}, {-1.36f,  1.00f, 0.48f, 0.42f, -0.505f, 0.40f, 0.07f}, {-0.30f,  1.14f, 0.60f, 0.42f, -0.555f, 0.38f, 0.06f}, { 0.72f,  1.20f, 0.44f, 0.40f, -0.580f, 0.36f, 0.06f}, { 1.42f,  1.18f, 0.24f, 0.32f, -0.520f, 0.40f, 0.05f},
};
static const int POOLS = sizeof(LV) / sizeof(LV[0]), BROKE = 16;                     // 第几只塌了口
static inline bool new_step(int i) { return i == 4 || i == 9 || i == 12 || i == 17 || i == 19; }           // 从这一只起是下一级
static inline float water_of(int i) { return i >= 9 && i < 12 ? -0.016f : i == BROKE ? -0.418f : LV[i].top - 0.024f - std::fabs(LV[i].tip) * LV[i].rx; }
// 平面上离这只盆的边有多远（里头是负的），a 是转到几度
static inline float rim_at(float x, float z, const pool_& o, float* a) {
	float dx = x - o.x; dx -= 4.0f * std::floor(dx * 0.25f + 0.5f);                          // 四米一个轮回
	const float qx = dx / o.rx, qz = (z - o.z) / o.rz, k = std::sqrt(qx * qx + qz * qz) + 1e-5f, g = std::sqrt(sqr(qx / o.rx) + sqr(qz / o.rz)) + 1e-5f;
	*a = std::atan2(qz, qx);
	return k * (k - 1.0f) / g;
}
static inline void warp(float x, float z, float* wx, float* wz) {
	*wx = x + 0.060f * ring_(x, 1.7f, z, 21) + 0.022f * ring_(x, 5.0f, z, 22); *wz = z + 0.070f * ring_(x, 1.5f, z, 23) + 0.024f * ring_(x, 5.5f, z, 24);
}
static const float GAP_X = 1.06f;                                                   // 前头那只塌掉的口
static float gap_d(v3 p) { return smax(smax(std::fabs(p.x - GAP_X - 0.25f * (p.y + 0.3f)) - 0.15f - 0.30f * (p.y + 0.42f), -0.425f - p.y, 0.02f), 1.02f - p.z, 0.02f) + 0.045f * facets(p, 0.17f, 41) + 0.016f * facets(p, 0.06f, 42); }
static float dam(v3 p, on_mite* at = nullptr) {
	float all = 9.0f, d = 9.0f, wx, wz; warp(p.x, p.z, &wx, &wz);
	for (int i = 0; i < POOLS; i++) {
		const pool_& L = LV[i];
		if (new_step(i)) { all = all > 8.0f ? d : smin(all, d, 0.012f); d = 9.0f; }       // 一级一级算：低的那级化不掉高的那级的沿，水才兜得住
		if (L.rx < 0) continue;
		if (p.y > L.top + 0.18f) { d = std::fmin(d, p.y - L.top - 0.12f); continue; }
		float ang; const float e0 = rim_at(wx, wz, L, &ang);
		if (e0 > 0.32f) { d = std::fmin(d, 0.7f * (e0 - 0.14f)); continue; }
		const float size = 0.5f * (L.rx + L.rz), ca = std::cos(ang), sa = std::sin(ang), sid = i * 1.37f;
		const float e1 = e0 - size * (0.075f * gn(V(ca * 1.3f + sid, 0.7f, sa * 1.3f), 26) + 0.030f * gn(V(ca * 3.6f + sid, 0.7f, sa * 3.6f), 30));
		const float lip = L.top - L.tip * L.rx * ca + 0.010f * gn(V(ca * 2.0f + sid, 2.0f, sa * 2.0f), 27) + 0.005f * gn(V(ca * 8.0f + sid, 2.0f, sa * 8.0f), 28);
		const float under = std::fmax(lip - p.y, 0.0f), t = under / L.tall;
		// 盆肚子：沿儿底下先往外鼓，再一路往里收，收到脚
		const float fat = 0.13f + 0.09f * gn(V(sid, ca * 1.2f, sa * 1.2f), 29), belly = L.tall * (fat * std::sin(3.14159f * std::pow(sat(t / 0.80f), 1.10f)) - 0.17f * step01(0.35f, 1.05f, t));
		// 淌出来的竖沟：一段有一段没有，宽的宽窄的窄，越往下越深
		const float some = step01(-0.15f, 0.25f, gn(V(ca * 1.6f + sid, 4.0f, sa * 1.6f), 35)), wide = 0.11f, w = ang * size / wide + 1.10f * gn(V(ca * 2.6f + sid, p.y * 2.0f, sa * 2.6f), 31) + 0.25f * gn(V(ca * 6.0f + sid, p.y * 9.0f, sa * 6.0f), 37) + 40.0f;
		float bowl; int near_; const float groove = flute(w, 97, 300 + i, &bowl, &near_) * 1.05f * wide * (0.25f + 0.75f * some) * step01(0.03f, 0.45f, t);
		const float bump = (0.014f * gn(V(ca * 3.0f + sid, p.y * 6.0f, sa * 3.0f), 32) + 0.010f * gn(V(ang * size * 11.0f, p.y * 2.2f, sid), 38)) * step01(0.0f, 0.20f, t);
		const float face = e1 - belly - bump + groove;
		const float back = 0.016f + 0.010f * gn(V(ca * 5.0f + sid, 1.3f, sa * 5.0f), 33) + 0.55f * std::fmax(under - 0.010f, 0.0f);                // 盆沿薄，越往下越厚
		const float bed_ = L.top - L.deep + 0.18f * L.deep * gn(V(wx * 2.1f, i, wz * 2.1f), 34) + 0.006f * gn(V(wx * 7.0f, i, wz * 7.0f), 36);
		float e = smax(face * 0.72f, (p.y - lip) * 0.95f, 0.006f);
		e = smax(e, -std::fmax((e1 + back) * 0.82f, bed_ - p.y), 0.008f);
		// 一般高的两只挨着，沿儿只留一道：后来的那只把先前伸进它肚里的沿儿化掉，不然当中圈出一个小绳圈
		if (i && d < 0.3f) for (int j = 0; j < i; j++) if (LV[j].rx > 0 && std::fabs(LV[j].top - L.top) < 0.055f && std::fabs(LV[j].z - L.z) < 1.0f) { d = smax(d, -std::fmax((e1 + back) * 0.82f, bed_ - 0.02f - p.y), 0.010f); break; }
		if (at && e < std::fmin(d, all)) *at = {80 + i, sat(t), e1, size, ang, 0, 0};
		d = d > 8.0f ? e : smin(d, e, 0.012f);
	}
	return smin(all, d, 0.012f);
}
// 盆和盆之间露出来的地：也是一级一级往前降的，铺着淤泥
static float under_(v3 p) {
	const float z = p.z + 0.10f * ring_(p.x, 1.2f, p.z, 51);
	return (p.y - (0.13f - 0.17f * step01(-1.10f, -0.72f, z) - 0.36f * step01(0.35f, 0.72f, z) - 0.40f * step01(0.92f, 1.30f, z) + 0.018f * ring_(p.x, 2.2f, p.z, 52) + 0.010f * ring_(p.x, 8.0f, p.z, 53) + 0.022f * strata(z * 0.8f + 0.10f * ring_(p.x, 3.0f, p.z, 54), V(0, 0, 0), 0.09f, 55))) * 0.62f;
}
static const fallen F[] = {
	{{1.16f, -0.60f, 1.56f}, {0.20f, 0.050f, 0.12f},  0.5f,  0.35f,  0.16f, 1, 0.010f},
	{{0.80f, -0.61f, 1.60f}, {0.13f, 0.042f, 0.09f}, -0.6f,  0.24f, -0.22f, 2, 0.010f},
	{{1.42f, -0.60f, 1.46f}, {0.09f, 0.045f, 0.07f},  0.9f,  0.40f,  0.30f, 3, 0.010f},
};
static float shape(v3 p) {
	float d = smin(dam(p), under_(p), 0.016f);
	if (p.y < -0.15f) d = smax(d, -gap_d(p), 0.006f);
	d = std::fmin(d, p.y + 0.94f);
	if (p.z > 1.0f) for (const fallen& f : F) d = std::fmin(d, fallen_d(p, f));
	d += 0.12f * std::fmax(std::fabs(p.x) - 1.985f, 0.0f);                          // 过了格线往里缩一点，藏进隔壁那一截里头
	d = std::fmax(d, std::fabs(p.x) - 2.12f);
	return std::fmax(d, -1.24f - p.z);
}
// 给水面用：第 i 只盆，转一圈 n 个点，水的边在哪（x, z），水面多高。边藏在盆沿的肚子里
extern "C" int pools() { return POOLS; }
extern "C" float rim_ring(int i, int n, float* xz) {
	const pool_& L = LV[i];
	const float size = 0.5f * (L.rx + L.rz);
	for (int k = 0; k < n; k++) {
		const float a = 6.2831853f * k / n, ux = std::cos(a) * L.rx, uz = std::sin(a) * L.rz;
		float lo = 0.3f, hi = 1.6f;
		for (int j = 0; j < 24; j++) {
			const float m = 0.5f * (lo + hi); float wx, wz, ang; warp(L.x + ux * m, L.z + uz * m, &wx, &wz);
			const float e = rim_at(wx, wz, L, &ang), ca = std::cos(ang), sa = std::sin(ang), sid = i * 1.37f;
			(e - size * (0.075f * gn(V(ca * 1.3f + sid, 0.7f, sa * 1.3f), 26) + 0.030f * gn(V(ca * 3.6f + sid, 0.7f, sa * 3.6f), 30)) < -0.012f ? lo : hi) = m;
		}
		xz[k * 2] = L.x + ux * lo; xz[k * 2 + 1] = L.z + uz * lo;
	}
	return water_of(i);
}
static v3 turned(v3 p, v3& n) { n = V(n.y, n.x, n.z); return V(p.y, p.x, p.z); }          // 石纹转个九十度：扫描里横着的纹竖过来，顺着水往下淌的方向
static const coat& MAIN() { static const coat c("rock_2", 0.45f, 1.45f, 0.0f, 0.3f, 0.9f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_08", 0.14f, 0.70f, 0.0f, 0.1f, 0.6f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return 0.40f; }
extern "C" void prepare() {
	const float c = DRY ? 0.013f : QUICK ? 0.010f : 0.0065f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.0f);
	redistance(G, 4);
	keep_big(G);
	redistance(G, 2);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float fresh(v3 p) { return p.z > 0.9f && std::fabs(p.x - GAP_X) < 0.45f && p.y > -0.44f ? step01(0.022f, 0.008f, std::fabs(gap_d(p))) : 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), 9.90f, 0.05f, 0.8f, 141}};
static const seam SEAM[] = {{9.30f, 0.024f, 0.022f, 171}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.75f + 0.5f * gn(p * V(2.0f, 1.0f, 2.0f), 222)); }
static float polish(v3 p) { return 0.5f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 0.0f;
static const float PITS = 0.1f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
// 外壁上竖着的细棱：水漫过沿儿往下淌，一绺一绺结出来的，一段密一段稀；沿儿上一圈是新结的，发白
static float skin_one(v3 p) {
	const float d = rock_face(p);
	if (d > 0.03f || d < -0.03f) return d;
	on_mite a{0, 0, 9, 1, 0, 0, 0};
	if (dam(p, &a) > 0.03f || !a.i) return d;
	const v3 n = G.up(p, 0.02f);
	const float side = step01(0.90f, 0.55f, std::fabs(n.y)) * (1.0f - fresh(p)), u = a.ang * a.R + 0.012f * gn(V(a.ang * a.R * 6.0f, p.y * 9.0f, a.i), 62);
	return d - side * step01(0.02f, 0.10f, a.t) * (0.0038f * gn(V(u * 21.0f, p.y * 1.7f, a.i), 63) + 0.0020f * gn(V(u * 52.0f, p.y * 3.6f, a.i), 64) * step01(-0.20f, 0.25f, gn(V(u * 5.0f, p.y * 3.0f, a.i), 65)));
}
static Paint paint_one(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_coat(p, n, flow, ao, cave, edge);
	on_mite a{0, 0, 9, 1, 0, 0, 0};
	const float e = dam(p, &a);
	if (e > 0.04f || !a.i) return c;          // 盆和盆之间的淤泥照石头皮的
	const float fr = fresh(p), u = a.ang * a.R + 0.02f * gn(V(a.ang * a.R * 5.0f, p.y * 6.0f, a.i), 62), wash = gn(V(u * 7.0f, p.y * 0.8f, a.i), 67) + 0.7f * gn(V(u * 21.0f, p.y * 1.5f, a.i), 68) + 0.3f * gn(V(u * 50.0f, p.y * 3.0f, a.i), 70);
	v3 q = c.alb * std::fmax(0.25f, 1.0f + 0.62f * wash) * mix(1.42f, 0.74f, step01(0.0f, 0.55f, a.t)) * mix(1.0f, 0.70f, step01(0.75f, 1.0f, a.t));          // 沿儿上白，往下脏
	q = q * mix(1.0f, 1.30f, step01(0.7f, 0.95f, n.y) * step01(0.10f, 0.0f, a.t));
	c.alb = mix(q, c.alb * (1.0f + 0.35f * strata(a.r * 3.0f + 0.3f * p.y, p, 0.05f, 69, 0.4f)), fr);
	return c;
}
// 右头最后二十公分，石纹慢慢换成隔壁那一截左头的：几截接着放，接头上看不出一道竖线
static inline float turn_over(float x) { return step01(1.78f, 1.985f, x); }
static float skin(v3 p) {
	const float w = turn_over(p.x), a = skin_one(p);
	return w > 0.0f ? mix(a, skin_one(p - V(4, 0, 0)), w) : a;
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	const float w = turn_over(p.x);
	Paint a = paint_one(p, n, flow, ao, cave, edge);
	if (w > 0.0f) { const Paint b = paint_one(p - V(4, 0, 0), n, flow, ao, cave, edge); a.alb = mix(a.alb, b.alb, w); a.rough = mix(a.rough, b.rough, w); a.damp = mix(a.damp, b.damp, w); }
	return a;
}
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
