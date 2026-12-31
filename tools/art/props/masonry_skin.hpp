// 砌石头的细处和颜色：石头那一层直接用 limestone.hpp（跟崖边的石头是一座山上的），这里添砌石头才有的：
// 凿子留下的道道、石头和石头之间的泥、每一块自己的层理和深浅、断口、顶上淋黑的一圈、脚下的土。
// 用它的 .cpp 先写好 CRACK[]、SEAM[]、INK[]（见 limestone.hpp），LOW、FILM、PITS 不写就用这儿的。
#pragma once
static float body(v3 p) { return G.at(p); }

// 同一个点要问好几遍是哪块石头，记住上一回的
static inline const touch& on(v3 p) {
	static thread_local v3 last{1e9f, 0, 0};
	static thread_local touch t;
	if (p.x != last.x || p.y != last.y || p.z != last.z) { t = touch(); pile_d(p, &t); last = p; }
	return t;
}
static float bed(v3 p) {
	const touch& t = on(p);
	return t.i < 0 ? 9.0f + p.y : layer(STONES[t.i], t.q);
}
static float fresh(v3 p) {
	const touch& t = on(p);
	if (t.i < 0) return 0.0f;
	const ash& s = STONES[t.i];
	return step01(0.024f, 0.006f, t.cut) * (1.0f - 0.62f * s.old);
}

// 往上看，离露天的顶多近（1 就在顶上）：从上往下量一遍，记在一张平面图里
static struct { int nx = 0, nz = 0; float h = 0.03f; std::vector<float> a; } ROOF;
static void find_roof() {
	ROOF.nx = (int)std::ceil((BOX.hi.x - BOX.lo.x) / ROOF.h) + 1; ROOF.nz = (int)std::ceil((BOX.hi.z - BOX.lo.z) / ROOF.h) + 1;
	std::vector<float> t((size_t)ROOF.nx * ROOF.nz, BOX.lo.y);
	#pragma omp parallel for schedule(dynamic, 4)
	for (int k = 0; k < ROOF.nz; k++) for (int i = 0; i < ROOF.nx; i++) {
		v3 p = V(BOX.lo.x + i * ROOF.h, BOX.hi.y, BOX.lo.z + k * ROOF.h);
		for (int s = 0; s < 200 && p.y > BOX.lo.y; s++) { float d = pile_d(p); if (d < 0.004f) { t[(size_t)k * ROOF.nx + i] = p.y; break; } p.y -= std::fmax(d * 0.8f, 0.004f); }
	}
	ROOF.a = t;
	const int r = 3;                                                          // 墙面正好在边上：往旁边十来厘米里找最高的
	for (int k = 0; k < ROOF.nz; k++) for (int i = 0; i < ROOF.nx; i++) {
		float m = BOX.lo.y;
		for (int c = std::max(0, k - r); c <= std::min(ROOF.nz - 1, k + r); c++) for (int a = std::max(0, i - 1); a <= std::min(ROOF.nx - 1, i + 1); a++) m = std::fmax(m, t[(size_t)c * ROOF.nx + a]);
		ROOF.a[(size_t)k * ROOF.nx + i] = m;
	}
}
static const bool ROOFED = []() { find_roof(); return true; }();
static float below_roof(v3 p) {
	float x = clampf((p.x - BOX.lo.x) / ROOF.h, 0.0f, ROOF.nx - 1.01f), z = clampf((p.z - BOX.lo.z) / ROOF.h, 0.0f, ROOF.nz - 1.01f);
	int i = (int)x, k = (int)z; float u = x - i, w = z - k;
	const float* q = &ROOF.a[(size_t)k * ROOF.nx + i];
	return mix(mix(q[0], q[1], u), mix(q[ROOF.nx], q[ROOF.nx + 1], u), w) - p.y;
}
#ifndef CROWN
#define CROWN 0.62f                  // 顶上淋黑到几成
#endif
static float crown(v3 p) {
	const touch& t = on(p);
	const float own = t.i < 0 ? 0.5f : rnd1(STONES[t.i].seed, 917);                                            // 有的石头爱长黑，有的一直是白的
	const float k = step01(0.42f, 0.02f, below_roof(p) + 0.18f * gn(p * 4.3f, 548)) * step01(0.22f, 0.60f, p.y) * step01(0.10f, 0.55f, own + 0.55f * gn(p * 2.1f, 549));
	return CROWN * (t.i < 0 ? 1.0f : STONES[t.i].grime) * step01(0.20f, 0.95f, k + 0.55f * fbm(p * 8.0f, 4, 550, 0.6f));                                // 一块一块斑驳着黑下来，不是刷上去的一道
}
// 蚀坑：有几块天生就松，坑多；别的只在下沿有
static float sore(v3 p) {
	const touch& t = on(p);
	if (t.i < 0) return 0.0f;
	const ash& s = STONES[t.i];
	float soft = rnd1(s.seed, 915);
	return sat(0.10f + (soft > 0.80f ? 0.50f : 0.0f) + (s.loose ? 0.28f : 0.55f) * step01(-0.45f, -0.95f, t.q.y / s.r.y));
}
#ifndef FILMY
#define FILMY 0.35f
#endif
#ifndef PITTED
#define PITTED 0.50f
#endif
#ifndef TONE
#define TONE 0.80f                   // 石头整体多亮：看样台里朝光的面要落在 4.5 到 6.5
#endif
#ifndef MOSS_UP
#define MOSS_UP 0.07f
#endif
static const float FILM = FILMY, PITS = PITTED, LOW = MOSS_UP;
#define OWN_SKIN
#ifndef WETROUGH
#define WETROUGH 0.50f               // 立着、斜着的石头挂不住多少水，不像地面那么滑
#endif
#include "limestone.hpp"

// 哪几块另外定深浅（{种子, 深浅}）：写在包这份之前，改了不用重新淋雨。正对着光的大面要压下来，不然比天还亮
#ifndef RETONE
#define RETONE {-1.0f, 1.0f}
#endif
static const float RETONED[][2] = {RETONE};
static inline float tone_of(const ash& s) { for (const float* t : RETONED) if ((int)t[0] == s.seed) return t[1]; return s.tone; }
// 哪几块另外压掉几成湿亮（{种子, 0 到 1}）：朝右上的大平面，雨水的反光正对着镜头，压深浅没用，得让它干一点、糙一点
#ifndef DULL
#define DULL {-1.0f, 0.0f}
#endif
static const float DULLED[][2] = {DULL};
static inline float dull_of(const ash& s) { for (const float* t : DULLED) if ((int)t[0] == s.seed) return t[1]; return 0.0f; }
// 0 石头，1 石头缝里的泥，2 脚下的土，3 木头
static inline int stuff(v3 p, const touch& t) {
	float s = soil(p), k = t.i >= 0 ? t.d : 9.0f;
	if (woodwork(p) < std::fmin(k, std::fmin(t.mud, s)) + 0.002f) return 3;
	if (k < std::fmin(t.mud, s) + 0.003f) return 0;
	return t.mud < s ? 1 : 2;
}
// 泥漫上石头多厚（0 没有，1 糊住了）：雨把泥溅上去、水把泥推上去，挨着土的地方厚，朝天的台子上积一点，边上一伸一缩
#ifndef MUDDY
#define MUDDY 0.15f                  // 平均漫上去多高（米）
#endif
static float mud_on(v3 p, v3 n) {
	const float up = soil(p), h = MUDDY * (1.0f + 1.5f * gn(V(p.x * 2.3f, 0.7f, p.z * 2.3f), 561) + 0.9f * gn(V(p.x * 7.0f, 0.7f, p.z * 7.0f), 562));
	if (up > 0.45f) return 0.0f;
	const float rag = 0.35f * fbm(p * 13.0f, 3, 563, 0.55f);
	return sat(step01(1.15f, 0.30f, up / std::fmax(h, 0.02f) + rag) * step01(-0.75f, 0.05f, n.y + 0.4f * rag) + 0.7f * step01(0.70f, 0.95f, n.y) * step01(0.30f, 0.10f, up) * step01(-0.05f, 0.30f, rag + 0.35f * gn(p * 3.1f, 564)));
}
// 凿子打的道道：一块石头一个方向，隔两三厘米一道，磨得只剩一半
static float chisel(const ash& s, v3 q, float* where) {
	float a = std::fabs(q.x) - s.r.x, b = std::fabs(q.y) - s.r.y, c = std::fabs(q.z) - s.r.z, u, v;
	if (s.kind == 1) { u = std::atan2(q.z, q.x) * s.r.x; v = q.y; if (b > -0.02f) { u = q.x; v = q.z; } }
	else if (s.kind == 2) { if (c > b) { u = q.x; v = q.y; } else { u = q.z; v = q.x; } }
	else if (c >= a && c >= b) { u = q.x; v = q.y; } else if (a >= b) { u = q.z; v = q.y; } else { u = q.x; v = q.z; }
	static const float TO[] = {18.0f, 62.0f, 90.0f, 118.0f, 74.0f, 105.0f};
	float th = (TO[s.seed % 6] + 16.0f * (rnd1(s.seed, 921) - 0.5f)) * 0.01745329f, co = std::cos(th), si = std::sin(th);
	v3 z = tint(s, q);
	float x = (co * v - si * u) / (0.021f + 0.012f * rnd1(s.seed, 922)) + 0.55f * gn(z * 5.0f, 531), y = co * u + si * v;
	if (s.kind == 1 && s.bore > 0.2f && std::hypot(q.x, q.z) < s.bore + 0.05f) return 0.0f;                    // 井圈里壁是绳子、水桶磨光的
	int i = (int)std::floor(x); float f = x - i;
	float hit = step01(-0.10f, 0.30f, gn(V(i * 1.37f, y * 7.0f, (s.seed % 41) * 0.7f), 532));                 // 一下一下打的，走一段断一段
	*where = step01(-0.02f, 0.30f, gn(z * 2.1f, 533) + 0.10f) * (s.kind == 3 ? 0.0f : step01(0.0f, 0.03f, -std::fmax(std::fmax(std::fmin(a, b), std::fmin(b, c)), std::fmin(a, c))));      // 乱石没凿过
	return hit * (0.35f + 0.65f * rnd1(i, s.seed + 9)) * std::pow(std::fmax(1.0f - std::fabs(f - 0.42f) * 2.3f, 0.0f), 1.3f);
}
static float pebble(v3 p, uint32_t* id) {               // 泥里嵌着的碎石子，有棱有角，稀稀拉拉的；返回露出来几成
	const v3 w = p + V(gn(p * 24.0f, 312), gn(p * 24.0f, 314), gn(p * 24.0f, 316)) * 0.010f;
	const cell b = worley(w * V(14.0f, 18.0f, 14.0f), 317);
	*id = b.id;
	return rnd(b.id) < 0.17f ? step01(0.10f, -0.02f, b.f1 - (0.16f + 0.20f * rnd(mixh(b.id + 5))) + 0.10f * facets(p, 0.018f, 318)) : 0.0f;
}
static float grit(v3 p, float k) {                      // 泥和土的面：捏不拢的坷垃，有棱有角、大小不一；有的地方让水抹平了
	const float loose = step01(-0.30f, 0.30f, gn(p * 4.6f, 319) + 0.4f * gn(p * 15.0f, 320));
	const v3 w = p + V(gn(p * 30.0f, 322), gn(p * 30.0f, 324), gn(p * 30.0f, 325)) * 0.007f;
	uint32_t id;
	return 0.0052f * loose * facets(w, 0.043f, 311) + (0.0010f + 0.0020f * loose) * facets(w, 0.017f, 313) + 0.0070f * fbm(p * 11.0f, 5, 315, 0.58f) - 0.0085f * k * pebble(p, &id);
}
// 一件自己的细处，不写就没有。包这份之前先声明，再写在后头也行（改了不用重新淋雨）：
//   #define OWN_RELIEF   float own_relief(const touch& t, v3 p, v3 n, float d, float r)　石头的凹凸最后再改一手：d 是大形，r 是凹凸做好以后的，改完还回来
//   #define OWN_PAINT    void own_paint(const touch& t, v3 p, v3 n, float cave, float edge, Paint& c)　石头的颜色最后再改一手（泥糊上去之前）
//   #define OWN_SOIL     float own_soil(v3 p, float d, float r)、void own_soil_paint(v3 p, v3 n, float cave, float edge, Paint& c)　大片露着的土：一层一层的、裂开的、长着根的
#ifdef OWN_SOIL
static float own_soil(v3 p, float d, float r);
static void own_soil_paint(v3 p, v3 n, float cave, float edge, Paint& c);
#endif
#ifdef OWN_RELIEF
static float own_relief(const touch& t, v3 p, v3 n, float d, float r);
#endif
#ifdef OWN_PAINT
static void own_paint(const touch& t, v3 p, v3 n, float cave, float edge, Paint& c);
#endif
#ifndef WOODTONE
#define WOODTONE 0.56f               // 木头压暗：看样台里背光的木头要落在 0.5 到 1.5，迎光的棱 3 到 4.5
#endif
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	const touch t = on(p);
	int k = stuff(p, t);
#ifdef WOODY
	if (k == 3) return wood_skin(p, d);
#endif
#ifdef OWN_SOIL
	if (k == 2) return own_soil(p, d, d + grit(p, 1.0f));
#endif
	if (k) return d + grit(p, k == 2 ? 1.0f : 0.5f);
	float r = rock_skin(p), w, cut = step01(0.006f, 0.020f, t.cut), h = chisel(STONES[t.i], t.q, &w);
	r += 0.0019f * h * w * cut * (1.0f - 0.8f * step01(0.4f, 0.9f, crown(p)));
#ifdef OWN_RELIEF
	r = own_relief(t, p, G.up(p, 0.012f), d, r);
#endif
	const float m = mud_on(p, G.up(p, 0.012f));                                                               // 泥糊上去，底下的坑纹看不见了，自己是一层疙瘩
	return m > 0.01f ? mix(r, d - 0.0045f + 0.6f * grit(p, 0.35f), 0.85f * m) : r;
}
#ifndef WOODRUNS
#define WOODRUNS 1.0f
#endif
#ifndef RUNS
#define RUNS 1.0f                       // 淌水的印子有多重；一大片平石面上印子一条挨一条像帘子，就调小
#endif
// 水迹是照着格子一路往下淌出来的，边是一条直上直下的线，像贴图拼的缝。取的时候跟着高低左右晃一晃，边就毛了、弯了
static float dribble(v3 p, v3 n) {
	const float w = 0.024f * gn(V(p.x * 3.0f, p.y * 11.0f, p.z * 3.0f), 571) + 0.010f * gn(V(p.x * 9.0f, p.y * 34.0f, p.z * 9.0f), 572);
	return FLOW.at(p + n * (FLOW.h * 0.3f) + V(n.z, 0, -n.x) * w);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	const touch t = on(p);
	int k = stuff(p, t);
	Paint c;
#ifdef WOODY
	if (k == 3 && body(p) < 0.012f) { c = wood_paint(p, n, WOODRUNS * flow, cave, edge); c.alb = c.alb * WOODTONE; return c; }
	if (k == 3) k = 1;
#endif
	if (k == 0) {
		const ash& s = STONES[t.i];
		c = rock_paint(p, n, RUNS * dribble(p, n), ao, cave, edge);
		// 每块自己的深浅；贴着缝的一圈吃进了泥
		float seam = step01(0.020f, -0.002f, t.mud + 0.010f * gn(p * 23.0f, 541));
		c.alb = c.alb * (TONE * tone_of(s) * mix(1.0f, 0.52f, seam));
		// 朝天的肩上、缝沿上长苔
		float lip = step01(0.10f, 0.42f, gn(p * 3.1f, 543) + 0.22f * gn(p * 14.0f, 544) + 0.30f * cave - 0.10f) * step01(0.25f, 0.75f, n.y);
		c.alb = mix(c.alb, V(0.085f, 0.108f, 0.055f) * (1.0f + 0.8f * gn(p * 75.0f, 545) + 0.5f * edge) * mix(1.0f, 0.35f, cave), 0.80f * lip);
		c.rough = mix(c.rough, 0.96f, 0.8f * lip);
		c.damp = sat(c.damp + 0.20f * seam);
		if (const float k = dull_of(s); k > 0) { c.rough = mix(c.rough, 0.95f, k); c.damp *= 1.0f - k; }
#ifdef OWN_PAINT
		own_paint(t, p, n, cave, edge, c);
#endif
		const float m = mud_on(p, n), dry = 0.064f * (1.0f + 0.40f * fbm(p * 4.0f, 3, 321) + 0.25f * gn(p * 46.0f, 323)) * (1.0f + 0.7f * edge) * mix(1.0f, 0.50f, cave);
		c.alb = mix(c.alb, V(1.12f, 1.0f, 0.84f) * dry, 0.90f * m);
		c.rough = mix(c.rough, 0.94f, m); c.damp = mix(c.damp, 0.30f, m);
	} else {
		float low = k == 2 ? 1.0f : 0.0f;
		float q = (k == 2 ? 0.060f : 0.072f) * (1.0f + 0.40f * fbm(p * 4.0f, 3, 321) + 0.22f * gn(p * 46.0f, 323)) * (1.0f + 0.7f * edge) * mix(1.0f, 0.50f, cave);
		c.alb = V(1.12f, 1.0f, 0.84f) * q; c.rough = 0.95f; c.damp = 0.22f + 0.20f * low;
		uint32_t id; const float stone = pebble(p, &id);
		c.alb = mix(c.alb, V(0.15f, 0.148f, 0.141f) * (0.65f + 0.7f * rnd(mixh(id + 3))) * mix(1.0f, 0.5f, cave), 0.8f * stone);
		float m = step01(0.02f, 0.30f, gn(p * 3.3f, 173) + 0.3f * gn(p * 13.0f, 547)) * step01(0.0f, 0.5f, n.y);
		c.alb = mix(c.alb, V(0.080f, 0.102f, 0.050f) * (1.0f + 0.8f * gn(p * 75.0f, 335) + 0.5f * edge) * mix(1.0f, 0.35f, cave), 0.85f * m);
#ifdef OWN_SOIL
		if (k == 2) own_soil_paint(p, n, cave, edge, c);
#endif
	}
	// 建网格时填平的深空当（见 grid_limb）：烘的时候往里找不着面，停在半空，朝向是乱的。那儿本来就是黑窟窿，涂黑
	const float hollow = step01(0.008f, 0.016f, body(p));
	c.alb = c.alb * mix(1.0f, 0.08f, hollow); c.rough = mix(c.rough, 1.0f, hollow); c.damp *= 1.0f - hollow;
	return c;
}
#include "kernels.hpp"
#ifdef DRAFT
#include "ruin_black.hpp"
#endif
// 建网格照的形：石头之间窄于三厘米的缝先填平；再往里、离外皮四五厘米深的空当全填实。缝深处本来就看不见，烘贴图时照真的缝算黑；
// 省下的面都给外头的棱。清单里写 wet=True 就用它
static field SHUT;
static void close_up(field& f, float r) {                    // 先胖 r 再瘦 r：窄于 2r 的缝就合上了
	const int rounds = (int)std::ceil(r / f.h * 2.5f) + 4;
	redistance(f, rounds);
	for (float& a : f.a) a -= r;
	redistance(f, rounds);
	for (float& a : f.a) a += r;
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	if (SHUT.a.empty()) {
		SHUT = G;
		close_up(SHUT, 0.014f);
		field far = SHUT;
		close_up(far, 0.036f);
		redistance(far, 24);
		#pragma omp parallel for schedule(static)
		for (size_t i = 0; i < far.a.size(); i++) SHUT.a[i] = std::fmin(SHUT.a[i], far.a[i] + 0.048f);
	}
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) out[((size_t)k * ny + j) * nx + i] = SHUT.at(V(ox + i * h, oy + j * h, oz + k * h));
}
// 给 ruin_tuft.py 找地方长草：每个点出三个数——离做好的表面多远、离最近的石头多远、离土多远
extern "C" void what_near(int n, const float* p, float* out) {
	#pragma omp parallel for schedule(dynamic, 64)
	for (int i = 0; i < n; i++) {
		v3 q = V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]);
		touch t; pile_d(q, &t);
		out[i * 3] = body(q); out[i * 3 + 1] = t.i < 0 ? 9.0f : t.d; out[i * 3 + 2] = std::fmin(soil(q), t.mud);
	}
}
