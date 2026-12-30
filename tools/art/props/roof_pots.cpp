// 洞顶·天沟：老早以前水灌满过这儿，在洞顶上冲出一条倒着的小河：半米来深的一道沟，从右前头拐进来，绕两个弯，往左头钻出去；拐弯的地方水打着转，往上掏出一口口深浅不一的“锅”。
// 靠右头那口最大（跟它挨着拼的 roof_step 缺口在左头，两块错开），两米多宽，顶上黑得看不见底，靠后头的沿薄了，豁掉一块。沟的旁边还有两条细岔子，岔子和大沟当中留下一座“岛”，底面还是当初的平石头。
// 水没走过的地方是一层层往前探的方石头，水走过的地方圆、滑、沿口是利的——一眼看得出哪儿走过水。
// 八米多宽，y = 0 就是路面：后沿四米，前沿探到六米多，从后往前仰上去，镜头看得见整片底面；最低的地方三米八。顶上、后头、两头都插进黑里。
#include "core.hpp"
static const box BOX = {{-4.30f, 3.60f, -3.40f}, {4.30f, 7.86f, 1.90f}};
#include "erode.hpp"
#include "cave.hpp"
#define SQUASH 0.30f
#include "cave_scan.hpp"
#include <vector>

static float bed(v3 p) { return p.y + 0.090f * p.x - 0.060f * p.z + 0.050f * gn(p * 0.45f, 71) + 0.016f * gn(p * 1.9f, 72); }
// 从下往上一层层往前探：头一层、软、二层、软、三层、软、四层、顶
static const layer LAY[] = {{4.66f, false}, {4.73f, true}, {5.20f, false}, {5.30f, true}, {5.92f, false}, {5.99f, true}, {6.52f, false}, {40.0f, false}};
static const float FZ[] = {-1.62f, -1.92f, -0.62f, -0.94f, 0.42f, 0.12f, 1.12f, 1.36f};
static const float EL[] = {-3.96f, -3.76f, -4.08f, -3.82f, -3.78f, -3.60f, -4.02f, -3.90f}, ER[] = {4.02f, 3.84f, 3.80f, 3.64f, 4.04f, 3.82f, 3.74f, 3.96f};
static const float LOW_Y = 4.02f;                                                    // 最底下那层的底面
static inline v3 stir(v3 p) { return p + V(gn(p * 0.9f, 1), 0.4f * gn(p * 0.9f + V(31, 0, 0), 2), gn(p * 0.9f + V(0, 47, 0), 3)) * 0.09f; }
static inline v3 chip(v3 w, float b) { return V(w.x - 0.4f * w.y + 0.050f * gn(w * 2.7f, 273) + 0.018f * gn(w * 9.0f, 274), b + 0.045f * gn(w * 3.1f, 271) + 0.016f * gn(w * 9.0f, 272), w.z + 0.35f * w.x + 0.05f * gn(w * 3.0f, 275)); }
static float cutout(v3 w, int i, float run, float amp, int s) {
	float q = w.x / run + 3.7f * i + 0.12f * gn(V(w.x * 2.0f, w.y * 3.0f, 0.3f), s);
	auto edge = [&](int k) { return k + 0.70f * (rnd1(k, s + i) - 0.5f) + 0.8f * (w.y - 5.0f) * (rnd1(k, s + 10 + i) - 0.5f); };
	int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
	const float e0 = q - edge(k), e1 = edge(k + 1) - q;
	return amp * (rnd1(k, s + 20 + i) - 0.5f) + 0.36f * (rnd1(k, s + 30 + i) - 0.5f) * (e0 - e1) * 0.5f * run - 0.045f * bell(std::fmin(e0, e1) * run, 0.020f);
}
static float under(v3 w, float amp, float pit, int s) { const shard c = shards(w.x, w.z, -4.4f, -3.4f, 4.4f, 1.8f, 8, s, 0.25f, 0.1f, [](float, float, float a, float e) { return step01(1.2f, 0.5f, std::fmin(a, e)); }); return shard_out(c, w.x, w.z, amp, 0.30f, -pit, -0.025f); }
static float lost(v3 w, float run, int s) {                                          // 底边一截一截的：有的段底下掉了
	const float q = (w.x + 0.22f * w.z + 0.05f * gn(w * 2.9f, s)) / run;
	auto edge = [&](int k) { return k + 0.66f * (rnd1(k, s) - 0.5f); };
	int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
	const float a = sqr(rnd1(k, s + 7)), t = (q - edge(k)) / (edge(k + 1) - edge(k)) - 0.5f;
	return sat(a + 0.35f * a * t * (rnd1(k, s + 9) < 0.5f ? 1.0f : -1.0f));
}
// ---------------- 水走过的路 ----------------
// 沟和锅的数都写在翻过来的坐标里：翻过来的 x = 0.6 - 真的 x（当初大锅在左头，主美叫挪到右头）
static inline v3 back(v3 p) { return V(0.60f - p.x, p.y, p.z); }
static inline float lid(float z) { return smax(LOW_Y + 0.03f, 4.33f + 0.62f * (z + 1.55f), 0.35f); }              // 底面平均有多高：越往前越高
struct bend { float x, z, r, lift; };                                               // 拐到哪儿、半宽、轴心比底面高多少
static const float TALL = 0.80f;                                                    // 沟比宽还深一点：上下压成八成再量
struct river {
	std::vector<v3> at; std::vector<float> r, s;
	template <int N> river(const bend (&B)[N], int cut) {
		float run = 0;
		for (int i = 1; i < N - 2; i++) for (int k = 0; k < cut + (i == N - 3); k++) {
			const float t = k / (float)cut, t2 = t * t, t3 = t2 * t;
			auto c = [&](float a, float b, float d, float e) { return 0.5f * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t2 + (3 * b - a - 3 * d + e) * t3); };
			const float x = c(B[i - 1].x, B[i].x, B[i + 1].x, B[i + 2].x), z = c(B[i - 1].z, B[i].z, B[i + 1].z, B[i + 2].z), l = c(B[i - 1].lift, B[i].lift, B[i + 1].lift, B[i + 2].lift);
			const v3 p = V(x, (lid(z) + l) * TALL, z);
			if (!at.empty()) run += len(p - at.back());
			at.push_back(p); r.push_back(c(B[i - 1].r, B[i].r, B[i + 1].r, B[i + 2].r)); s.push_back(run);
		}
	}
	float to(v3 p, float* along = nullptr, float wide = 0.0f, float down = 0.0f) const {          // 离沟壁多远（沟里是负的）
		const v3 q = V(p.x, (p.y + down) * TALL, p.z); float d = 9.0f;
		for (size_t i = 0; i + 1 < at.size(); i++) {
			const v3 a = at[i], b = at[i + 1]; const float far = 1.4f + wide;
			if (q.x < std::fmin(a.x, b.x) - far || q.x > std::fmax(a.x, b.x) + far || q.z < std::fmin(a.z, b.z) - far || q.z > std::fmax(a.z, b.z) + far) continue;
			float t; const float e = seg(q, a, b, r[i] + wide, r[i + 1] + wide, &t);
			if (e < d) { d = e; if (along) *along = mix(s[i], s[i + 1], sat(t)); }
		}
		return d;
	}
};
static const bend BIG[] = {{-5.4f, 0.10f, 0.44f, 0.16f}, {-4.7f, 0.26f, 0.46f, 0.16f}, {-3.9f, 0.44f, 0.48f, 0.18f}, {-3.05f, 0.56f, 0.55f, 0.22f}, {-2.25f, 0.06f, 0.48f, 0.20f}, {-1.55f, -0.66f, 0.56f, 0.24f}, {-0.62f, -0.86f, 0.60f, 0.26f}, {0.28f, -0.40f, 0.48f, 0.18f},
	{1.02f, 0.30f, 0.43f, 0.16f}, {1.88f, 0.48f, 0.52f, 0.22f}, {2.62f, 0.04f, 0.42f, 0.16f}, {3.22f, -0.66f, 0.44f, 0.18f}, {4.05f, -0.98f, 0.40f, 0.14f}, {4.9f, -0.80f, 0.40f, 0.14f}, {5.8f, -0.8f, 0.40f, 0.14f}};
static const bend TWIG[] = {{-0.9f, -1.0f, 0.20f, 0.05f}, {-0.35f, -1.15f, 0.19f, 0.04f}, {0.42f, -1.62f, 0.17f, 0.03f}, {1.10f, -1.48f, 0.21f, 0.05f}, {1.72f, -0.92f, 0.15f, 0.02f}, {2.30f, -1.10f, 0.18f, 0.03f}, {2.92f, -0.86f, 0.17f, 0.04f}, {3.4f, -0.6f, 0.18f, 0.04f}};          // 细岔子：从大锅里出来，绕过那座岛，又回到沟里
static const bend FEED[] = {{-5.2f, -1.5f, 0.15f, 0.02f}, {-4.4f, -1.36f, 0.16f, 0.03f}, {-3.5f, -1.02f, 0.13f, 0.02f}, {-2.85f, -1.40f, 0.20f, 0.05f}, {-2.15f, -1.34f, 0.15f, 0.03f}, {-1.45f, -1.02f, 0.18f, 0.05f}, {-0.9f, -0.9f, 0.18f, 0.05f}};
static const river& R0() { static const river a(BIG, 16); return a; }
static const river& R1() { static const river a(TWIG, 9); return a; }
static const river& R2() { static const river a(FEED, 9); return a; }
struct pot { v3 at, r; float yaw, pitch, roll; };                                   // 往上掏的锅：在哪、多大、怎么歪
static const pot POT[] = {
	{{-1.06f, 5.58f, -0.70f}, {1.18f, 1.46f, 1.24f},  0.35f,  0.18f, -0.20f},          // 当中那口大的
	{{-0.16f, 5.72f, -0.36f}, {0.62f, 0.90f, 0.78f}, -0.30f,  0.10f,  0.30f},          // 大的里头右边又套一口
	{{-1.70f, 5.12f, -0.98f}, {0.52f, 0.58f, 0.50f},  0.20f,  0.00f, -0.30f},          // 左下一口浅的
	{{-1.02f, 6.00f,  0.72f}, {0.98f, 0.38f, 0.82f},  0.20f,  0.00f, -0.30f},          // 大锅前头的沿：把上头那层石头的檐也咬进去一口，不留一条直线
	{{-3.02f, 6.05f,  0.62f}, {0.58f, 0.66f, 0.50f},  0.60f,  0.10f,  0.20f},          // 头一个弯上的
	{{ 2.06f, 5.86f,  0.52f}, {0.62f, 0.60f, 0.88f}, -0.30f,  0.05f,  0.36f},          // 第二个弯上的
	{{ 1.05f, 4.86f, -1.46f}, {0.42f, 0.50f, 0.38f},  0.40f,  0.00f,  0.10f},          // 岛后头、细岔子上的
	{{-2.84f, 4.84f, -1.38f}, {0.44f, 0.36f, 0.34f}, -0.20f,  0.00f, -0.20f},
	{{ 3.62f, 5.22f, -0.42f}, {0.34f, 0.36f, 0.30f},  0.20f,  0.00f,  0.20f},          // 单独一口小的，水没走通就停了
};
static const pot GAP[] = {                                                          // 掏到后沿上的：底边那条线就是它们咬出来的，一口大、一口中、两口小浅，当中隔着厚薄不一的利棱
	{{-1.74f, 4.30f, -2.60f}, {0.74f, 1.06f, 1.60f},  0.12f,  0.00f, -0.34f},          // 大锅后头的沿薄了，豁掉一块，右边高、往左一路矮下去
	{{-0.72f, 4.22f, -2.60f}, {0.96f, 0.70f, 1.60f}, -0.10f,  0.00f,  0.34f},
	{{ 2.62f, 3.98f, -2.60f}, {0.66f, 0.50f, 1.50f},  0.10f,  0.00f,  0.46f},
	{{ 3.52f, 3.94f, -2.60f}, {0.36f, 0.42f, 1.50f}, -0.10f,  0.00f, -0.20f},
	{{-3.20f, 3.72f, -2.60f}, {0.96f, 0.52f, 1.50f},  0.10f,  0.00f, -0.10f},          // 豁口右边那一坨不许垂得太低（顶上至少三米八）
};
static inline float egg(v3 p, const pot& k) {
	const v3 q = into(p - k.at, k.yaw, k.pitch, k.roll), u = V(q.x / k.r.x, q.y / k.r.y, q.z / k.r.z); const float a = len(u);
	if (a < 0.2f) return -0.8f * std::fmin(k.r.x, std::fmin(k.r.y, k.r.z));
	return a * (a - 1.0f) / std::fmax(len(V(u.x / k.r.x, u.y / k.r.y, u.z / k.r.z)), 1e-4f);
}
static float hollow(v3 p) {                                                          // 离沟和锅的壁多远（里头是负的）
	const v3 w = p + V(gn(p * 1.3f, 21), 0.5f * gn(p * 1.3f, 22), gn(p * 1.3f, 23)) * 0.10f + V(gn(p * 3.7f, 24), 0.5f * gn(p * 3.7f, 25), gn(p * 3.7f, 26)) * 0.030f;
	float d = std::fmin(R0().to(w), std::fmin(R1().to(w), R2().to(w)));
	for (const pot& k : POT) d = std::fmin(d, egg(w, k));
	for (const pot& k : GAP) d = std::fmin(d, egg(w, k));
	return d;
}
static std::vector<pot> BOWL;                                                       // 壁上一窝挨一窝的浅碗：先撒大的，缝里再填小的，碗和碗当中自己留下一道利棱
static void bowls();
static float water(v3 r, float* wash = nullptr) {                                   // 离水掏空的地方多远；wash：水从旁边漫过的地方，几成
	const v3 p = back(r); float d = hollow(p);
	if (d < 0.6f && d > -1.2f) {
		const v3 w = p + V(gn(p * 2.3f, 121), gn(p * 2.3f, 122), gn(p * 2.3f, 123)) * 0.055f;
		for (const pot& k : BOWL) { const v3 q = w - k.at; if (dot(q, q) < sqr(1.35f * k.r.x + 0.15f)) d = std::fmin(d, egg(w, k)); }
	}
	if (wash) *wash = step01(0.42f, 0.02f, d);
	return d;
}
static float solid(v3 p) {                                                           // 水没来之前的石头：一层层往前探
	const v3 w = stir(p); const float b = bed(w), jag = 0.095f * strata(b, w, 0.36f, 33, 1.3f) + 0.020f * strata(b, w, 0.12f, 34, 0.8f), lump = 0.085f * facets(w * V(1, 0.8f, 1), 0.62f, 35) + 0.026f * facets(w, 0.20f, 36);          // 少些横线，多些斜着崩开的面，不然像砌的砖
	float d = pile(b, LAY, [&](int i) {
		const float front = (w.z - FZ[i] - cutout(w, i, i == 4 ? 1.45f : 1.10f, 0.46f, 100)) * 0.92f + 0.8f * jag + lump;
		const float ends = 0.92f * std::fmax(EL[i] - w.x, w.x - ER[i]) + 0.10f * w.z + jag + 1.3f * lump;
		return std::fmax(front, ends);
	});
	if (b < LAY[0].hi - 0.12f) d = smax(d, (LOW_Y + 0.12f - 0.05f * w.x + under(w, 0.07f, 0.10f, 57) + 0.20f * lost(w, 1.15f, 401) - 0.24f * bell(w.x + 1.02f, 0.34f) * step01(-1.9f, -2.3f, w.z) - p.y) * 0.90f, 0.015f);
	return d;
}
static void bowls() {
	uint32_t h = 9137u; auto r01 = [&]() { h = mixh(h + 0x9e37u); return rnd(h); };
	std::vector<v3> at; std::vector<float> big;
	const float R[] = {0.78f, 0.60f, 0.46f, 0.34f, 0.25f};
	for (int k = 0; k < 5; k++) for (int i = 0; i < 1500; i++) {
		v3 p = V(mix(-4.3f, 4.3f, r01()), mix(4.0f, 6.9f, r01()), mix(-3.1f, 1.5f, r01())); const float r = R[k] * mix(0.85f, 1.12f, r01()), t = mix(0.24f, 0.40f, r01()), yaw = 6.28f * r01(), roll = 0.9f * (r01() - 0.5f), long_ = mix(1.0f, 1.32f, r01()), flat = mix(0.78f, 1.0f, r01());
		float d = hollow(p); if (std::fabs(d) > 0.6f) continue;
		v3 n{};
		for (int j = 0; j < 3; j++) { const float e = 0.03f; n = norm(V(hollow(p + V(e, 0, 0)) - hollow(p - V(e, 0, 0)), hollow(p + V(0, e, 0)) - hollow(p - V(0, e, 0)), hollow(p + V(0, 0, e)) - hollow(p - V(0, 0, e)))); p = p - n * d; d = hollow(p); }
		if (std::fabs(d) > 0.03f || solid(back(p)) > -0.05f) continue;                     // 只磨真有石头的地方
		bool near = false; for (size_t q = 0; q < at.size() && !near; q++) near = len(p - at[q]) < 0.66f * (r + big[q]);
		if (near) continue;
		at.push_back(p); big.push_back(r);
		BOWL.push_back({p - n * (r * (1.0f - t)), V(r * long_, r * flat, r), yaw, 0.0f, roll});
	}
	std::printf("    磨了 %d 口浅碗\n", (int)BOWL.size());
}
static float rocks(v3 p) {
	const v3 w = stir(p); const float b = bed(w); float d = solid(p), wash = 0; const float cave = water(p, &wash);
	// 水漫过的地方：方棱先磨圆，再贴上一窝窝的贝壳纹；掏空的地方沿口是利的
	const v3 m = back(p); const float broad = R0().to(m + V(gn(m * 1.1f, 27), 0, gn(m * 1.1f, 28)) * 0.12f, nullptr, 0.20f, -0.20f);          // 沟两边各宽出去四拃，浅浅地漫过
	d = smax(d, -broad, 0.12f);
	const float shell = 0.024f * scoop(p.x + 0.25f * p.y, 0.62f * p.z + 0.78f * p.y, 0.19f, 44);
	const float ring = 0.018f * strata(b, w, 0.20f, 47, 0.5f, 0.35f) - 0.105f * (bell(b - 4.695f, 0.042f) + bell(b - 5.250f, 0.052f) + 0.8f * bell(b - 5.955f, 0.042f)) * (0.55f + 0.9f * gn(p * 1.2f, 48));          // 软的那几层化得多：外头那几道黑缝接着往锅里绕一圈
	const float cut = smax(d, -cave, 0.020f) - step01(-0.10f, 0.03f, -cave + 0.02f) * ring * step01(0.16f, 0.0f, std::fabs(cave));
	const float all = std::fmax(wash, step01(0.16f, 0.02f, std::fabs(broad)));           // 磨过的地方：掏空的里头，和两边漫过的浅滩
	d = cut + all * shell * step01(0.35f, 0.0f, std::fabs(cut));
	d += shed(chip(w, b), std::fabs(d + cave) + 0.04f, V(0.30f, 0.20f, 0.26f), 231, 0.16f, 0.34f, 0.07f) * step01(-0.12f, 0.02f, d);          // 利的沿口磕掉几块
	d = smax(d, -3.22f - p.z, 0.03f);
	d = smax(d, bed(p) - 7.52f + 0.09f * facets(p * V(1, 0.3f, 1), 0.7f, 74), 0.03f);
	return std::fmax(d, std::fabs(p.x) - 4.18f);
}
static float shape(v3 p) { return rocks(p); }
static field WET, DEEP;                                                              // 水走过几成、往里掏了多深：先算好放进粗格子，上色时要问几百万回
static float worn_(v3 p) {
	float k = 0; water(p, &k);
	const v3 m = back(p); const float broad = R0().to(m + V(gn(m * 1.1f, 27), 0, gn(m * 1.1f, 28)) * 0.12f, nullptr, 0.20f, -0.20f);
	return std::fmax(step01(0.35f, 0.85f, k), step01(0.14f, 0.03f, broad));
}
static float worn(v3 p) { return WET.nx ? sat(WET.at(p)) : worn_(p); }          // 水走过的（0 到 1）
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.80f, 0.70f, -4.0f, 14.6f, 3.1f, 1.1f, 0.5f); return c; }          // 跟洞壁、洞口同一张，取另一处
static const coat& FINE() { static const coat c("rock_2", 0.22f, 0.95f, 5.0f, 1.2f, 0.9f, 0.9f, 0.5f); return c; }
static const coat& STAIN() { static const coat c("rock_06", 1.5f, 2.1f, 9.0f, 1.7f, 0.3f, 0.0f, 0.9f); return c; }          // 只取深浅：水泡黑的一片一片
static float grit(v3 p) { return mix(1.0f, 0.34f, worn(p)); }                       // 水磨过的地方石纹只剩一点
extern "C" void prepare() {
	R0(); R1(); R2(); bowls();
	const float c = DRY ? 0.032f : QUICK ? 0.026f : 0.019f;
	fill(G, BOX.lo, BOX.hi, c, rocks, 2.4f);
	redistance(G, 4);
	if (DRY) { keep_big(G, 0.004f, 60); return; }
	fill(WET, BOX.lo - V(0.3f, 0.3f, 0.3f), BOX.hi + V(0.3f, 0.3f, 0.3f), 0.045f, worn_, 99.0f);
	fill(DEEP, BOX.lo - V(0.3f, 0.3f, 0.3f), BOX.hi + V(0.3f, 0.3f, 0.3f), 0.045f, solid, 99.0f);
	knock(G, QUICK ? 380 : 580, 0.030f, 0.13f, 5, [&](v3 p, v3 n) { return n.y < 0.5f ? 1.0f - 0.8f * worn(p) : 0.0f; });
	field big = G;
	const float f = QUICK ? 0.0155f : 0.0105f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	knock(G, QUICK ? 420 : 760, 0.017f, 0.075f, 7, [&](v3 p, v3 n) { return n.y < 0.5f ? 0.6f * (1.0f - 0.8f * worn(p)) : 0.0f; }, true);
	keep_big(G, 0.004f, 60);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float fresh(v3 p) { return 0.55f * step01(-0.05f, 0.3f, gn(p * 0.9f + V(3, 0, 0), 91)) * step01(4.80f, 4.60f, bed(p)) * (1.0f - worn(p)); }
static const crack CRACK[] = {{norm(V(0.88f, 0.10f, 0.42f)), 1.46f, 0.07f, 0.9f, 141}, {norm(V(0.93f, 0.20f, -0.2f)), -0.85f, 0.05f, 0.7f, 151}, {norm(V(0.95f, -0.10f, 0.3f)), -3.35f, 0.05f, 0.7f, 161}};          // 头一道就是水当初顺着找路的那条缝，从大锅顶上穿过去
static const seam SEAM[] = {{4.36f, 0.020f, 0.020f, 171}, {5.58f, 0.022f, 0.020f, 177}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, 2.26f, 0.07f, 5.6f, 4.0f, 1}, {1, 0.98f, 0.035f, 5.4f, 4.0f, 2}, {1, -2.12f, 0.06f, 5.4f, 4.0f, 3}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.62f * worn(p) + (0.55f * step01(0.02f, 0.32f, gn(p * V(1.1f, 0.5f, 1.1f), 221)) + 0.30f * gn(p * V(4.0f, 1.0f, 4.0f), 222)) * (1.0f - 0.7f * fresh(p))); }
static float polish(v3 p) { return 0.55f * worn(p); }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { const float k = worn(p); return k < 0.02f ? 0.0f : k * (0.26f + 0.66f * step01(0.08f, 0.62f, DEEP.nx ? -DEEP.at(p) : -solid(p))); }          // 水泡黑了的：掏进去越深越黑，沟是一条黑带子，大锅黑得看不见底
static const float FILM = 0.9f;
static const float PITS = 0.2f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#define MAIN_TONE(p) mix(1.0f, 0.20f, worn(p))
#define OWN_COAT
#include "cave_rock.hpp"
static float skin(v3 p) { return rock_face(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_coat(p, n, flow, ao, cave, edge);
	v3 m = G.up(p, 0.045f), q = turned(p, m); const float k = worn(p), black = std::pow(clampf(STAIN().tone(q, m, 1.0f), 0.15f, 1.8f), 0.65f);
	c.alb = c.alb * mix(1.0f, black, 0.75f * k) * (1.0f + 0.55f * k * edge);          // 碗和碗当中的利棱磨得发白
	return c;
}
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
