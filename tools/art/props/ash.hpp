// 灰地：旧石板路上落了薄薄一层湿灰，雨打得结了壳。雨在沿口上咬出一道一道小沟，沟和沟当中的壳站不住，一块一块断下去；踩破的地方、水冲干净的地方，底下黑的旧路露出来。
// 四米一截，底子就是 ground.hpp 那条石板路。两头的断面有三种（JOIN_L、JOIN_R）：0 光的石板路，接 zc_road；1 埋上的坡，灰从沿口一路铺到坡脚；2 薄的，路面上一层壳，底下露着垒路基的石头，坡脚一溜灰。
// 同一种的对同一种就接得上，左右翻过来也接得上。多数是 2，埋上的只连着来一段：一截一个坡，远看就是一排一样的墩子。
// 别看成雪（主美定的）：雪是盖在上头的、断口是圆的；湿灰淤在低处，断口是立着的、一层一层，边上让雨咬得一豁一豁。所以石头顶上干净，灰只在缝里、背后、坡脚。不鼓包，不起浪。
// 也别看成水泥板：壳三到六厘米，厚薄不匀；沿口多半缩在石板边里头，石板的黑边露着，只有断了、悬着的地方才伸出去。
// 用它的 .cpp 先写好 ground.hpp 要的 VAR、S[]、N、FRONT、FALLEN[]，再写：
//   #define PLATES {…}   从壳上断下来的整块：原来在哪（x、z 几个角，从后头左角起往右、往跟前绕，不许凹），现在正中落在哪（x、z；高低自己落，lift 再抬高或者压进去多少），往哪边歪（yaw 转、pitch 朝镜头低头、roll 往右低头）
//                        原来那地方自己缺一块，断口对得上
//   #define GULLIES {…}  要写死的大沟：在沿口的哪儿、往里吃多长、口子半宽、往右歪多少（每米）。小的自己长
//   #define SPLITS {…}   还没掉、已经裂开的：一段一段的线
//   #define SPILLS {…}   一摊一摊的碎壳：在哪、摊多大、几块、多小到多大
// 包进来以后写：
//   float THIN(x, z)     这儿的灰还剩几成（1 平常，0 没有，露着旧路）
//   float LAP(x)         沿口比平常多伸出去多少（负的是缩进来），米
//   float BURY(x, z)      路沿底下的石头让灰埋了几成：0 只有坡脚一溜，1 从沿口一路埋到坡脚。两头都是埋上的（1），当中露出来的地方各截不一样。要埋就一整段埋满、边上陡陡地断下去，别埋成一个一个尖堆
//                        埋上的坡，雨自己会在上头冲出沟来，顺着沿口的小沟往下走
//   #define MORE(p) f(p) 自己这截多出来的（垂着的根……），也算灰里的，没有就不写；要先备好的写在 BEFORE_REST 里
//   #define SAG(x, z)    灰坡上哪儿高一点、矮一点（溜下去的一片……），米，没有就不写
#pragma once
#define GROUND_UNDER
#ifndef GROUND_BOX
#define GROUND_BOX {{-0.44f, -0.74f, -1.16f}, {4.04f, 0.16f, 3.52f}}
#endif
#define GROUND_HAND(x) (JOIN_L == JOIN_R ? hand(x) : 0.0f)
#include "core.hpp"
#define HAVE_HEWN
static float hewn(v3 e, v3 r, uint32_t h);
#include "ashen.hpp"
struct flake { int n; float at[7][2]; float x, z, lift, yaw, pitch, roll; };
struct split2 { float x0, z0, x1, z1, wide; };
static const flake PLATE[] = PLATES;
static const gully GULLY[] = GULLIES;
static const split2 SPLIT2[] = SPLITS;
static const spill SPILL[] = SPILLS;
static const int PLATE_N = sizeof(PLATE) / sizeof(PLATE[0]);
static float THIN(float x, float z);
static float LAP(float x);
static float BURY(float x, float z);
#ifndef MORE
#define MORE(p) 9.0f
#endif
#ifndef SAG
#define SAG(x, z) 0.0f
#endif
#ifndef JOIN_L
#define JOIN_L 2
#endif
#ifndef JOIN_R
#define JOIN_R 2
#endif
#ifndef BEFORE_REST
#define BEFORE_REST
#endif
#include "ground.hpp"
#undef FLOOR_Y
#define FLOOR_Y -0.705f

static inline float free_(float x) { return step01(0.02f, 0.60f, x) * step01(LEN - 0.02f, LEN - 0.60f, x); }          // 离接缝远了才许晃
static sheet2 TOP, EDGE, MAIN, WX, WZ;                                                        // 灰面多高；原来的壳铺到哪（负的在里头）；断掉几块以后还剩的；裂纹歪多少
// ---- 踩过的那条：石板从里头透出来。不是一道沟，是一窝一窝踩破了连起来的，边上是断的
static inline float path_z(float x) { return 0.05f + free_(x) * 0.19f * gn(V(x * 0.60f, VAR * 3.1f, 0.5f), 881); }
static float trodden(float x, float z) {
	const v3 q = V(x, 0.5f, z); const float w = mix(0.215f, -0.050f + 0.440f * step01(-0.34f, 0.42f, gn(V(x * 0.95f, VAR * 1.3f, 0.5f), 882)), free_(x)); float e = std::fabs(z - path_z(x)) - w;
	for (int i = 0; i < 7; i++) { const float cx = 0.42f + 0.53f * i + 0.12f * (rnd1(i, 883 + VAR) - 0.5f), cz = path_z(cx) + ((i + VAR) % 2 ? 0.215f : -0.200f) + 0.09f * (rnd1(i, 884 + VAR) - 0.5f), a = 0.7f * (rnd1(i, 885 + VAR) - 0.5f), ex = (x - cx) * std::cos(a) + (z - cz) * std::sin(a), ez = -(x - cx) * std::sin(a) + (z - cz) * std::cos(a); e = std::fmin(e, 0.075f * (std::sqrt(sqr(ex / 0.150f) + sqr(ez / 0.068f)) - 1.0f)); }
	e += 0.034f * loop(q, [](v3 u, int o) { return chips(u, 0.150f, 886 + o) + 0.40f * chips(u, 0.055f, 887 + o); }) + 0.004f * gnl(q, 34.0f, 888);
	return step01(0.012f, -0.008f, e);
}
static float top_of(float x, float z) {
	const v3 q = V(x, 0, z); float over, y = 0.041f + 0.018f * step01(-0.45f, -1.05f, z) + 0.012f * gnl(q, 1.3f, 885) + 0.0050f * gnl(q, 4.6f, 886);
	const float s = slabs(V(x, -0.012f, z), nullptr, &over); y -= 0.015f * step01(-0.045f, 0.012f, s) * step01(0.95f, 0.80f, z);          // 底下是石板缝，壳坐下去一道
	const float peel = loop(q, [](v3 u, int o) { return flaked(u, 891 + o); });           // 面上那层皮揭掉了几片，一道一厘米的坎
	y -= 0.012f * step01(0.050f, 0.072f, peel);
	y = mix(y, -0.010f + 0.013f * gnl(q, 3.1f, 893) + 0.007f * gnl(q, 9.0f, 894), trodden(x, z));
	return y;
}
static inline float lip_z(float x) { return 0.945f + 0.050f * gnl(V(x, 0, 0), 1.15f, 889) + 0.020f * gnl(V(x, 0, 0), 4.3f, 890) + LAP(x); }
static std::vector<gully> NICK;
static float gully_d(float x, float z, const gully& g, int s) {                                // 正的在沟里
	const float in = lip_z(g.x) + 0.05f - z, t = in / g.run; if (t > 1.0f || std::fabs(x - g.x) > 0.6f) return -0.5f;
	const float xc = g.x + g.lean * std::fmax(in, 0.0f) + 0.10f * g.run * gn(V(z * 5.0f / std::sqrt(g.run + 0.05f) * 0.35f, 0.5f, (float)s), 895) + 0.008f * gn(V(z * 26.0f, 0.5f, (float)s), 896), w = g.wide * (0.30f + 0.70f * std::pow(1.0f - std::fmax(t, 0.0f), 0.8f)) * (1.0f + 0.35f * gn(V(z * 17.0f, 3.5f, (float)s), 897));
	return std::fmin(w - std::fabs(x - xc), (1.0f - t) * g.run);
}
static float edge_of(float x, float z) {
	const v3 q = V(x, 0.5f, z);
	float d = z - lip_z(x) + 0.046f * loop(q, [](v3 u, int o) { return chips(u, 0.230f, 901 + o); }) + 0.020f * loop(q, [](v3 u, int o) { return chips(u, 0.080f, 902 + o); }) + 0.004f * gnl(q, 32.0f, 903);
	int s = 0; for (const gully& g : NICK) d = std::fmax(d, 0.9f * gully_d(x, z, g, ++s));
	return clampf(d, -0.6f, 0.6f);
}
static float outline(const flake& k, float x, float z) {                                      // 离这块的边多远，里头是负的。先把坐标扭一下再量：断口就不直了，挨着的两块、缺口和掉下来的都对得上
	const float wx = x + WX.at(x, z), wz = z + WZ.at(x, z); float d = -9.0f;
	for (int i = 0; i < k.n; i++) { const float *a = k.at[i], *b = k.at[(i + 1) % k.n], ex = b[0] - a[0], ez = b[1] - a[1], l = std::sqrt(ex * ex + ez * ez); d = std::fmax(d, ((wx - a[0]) * ez - (wz - a[1]) * ex) / l); }
	return d;
}
static inline v3 mid_of(const flake& k) { float x = 0, z = 0; for (int i = 0; i < k.n; i++) { x += k.at[i][0]; z += k.at[i][1]; } return V(x / k.n, 0, z / k.n); }
static float main_of(float x, float z) {
	const float thin = sat(THIN(x, z)); float d = std::fmax(EDGE.at(x, z), thin > 0.999f ? -0.6f : (0.5f - thin) * 0.024f); for (const flake& k : PLATE) if (k.n) d = std::fmax(d, 0.005f - outline(k, x, z));
	const float wx = x + WX.at(x, z), wz = z + WZ.at(x, z);
	for (const split2& c : SPLIT2) if (c.wide > 0) { const float ex = c.x1 - c.x0, ez = c.z1 - c.z0, u = sat(((wx - c.x0) * ex + (wz - c.z0) * ez) / (ex * ex + ez * ez)), q = std::hypot(wx - c.x0 - ex * u, wz - c.z0 - ez * u); d = std::fmax(d, c.wide * (1.0f - 0.7f * u) - q); }
	return d;
}
static float ash_at(float x, float z) { return TOP.at(x, z) - 0.022f * sqr(step01(-0.24f, 0.0f, EDGE.at(x, z))); }                        // 灰面，近沿口往下沉一点
static inline float thick_of(float x, float z) { return 0.044f * (1.0f + 0.36f * gnl(V(x, 0, z), 2.6f, 897)); }
static float crust(v3 p) {
	if (p.y > 0.13f || p.z > 1.70f || p.y < -0.17f) return std::fmax(std::fmax(p.y - 0.09f, p.z - 1.60f), -0.13f - p.y);
	const float t = ash_at(p.x, p.z), in = step01(0.92f, 0.76f, p.z), under = std::fmax(t - p.y, 0.0f);
	const float d = smax((p.y - t) * 0.9f, 0.9f * (mix(t - thick_of(p.x, p.z), -0.085f, in) - p.y), 0.004f);
	return smax(d, 0.75f * (MAIN.at(p.x, p.z) + 0.38f * under + flutes(p)), 0.008f);                                                       // 断口往里斜：上沿探得最远，让雨磨圆了一点
}
static inline v3 outof(v3 p, float yaw, float pitch, float roll) {                            // into() 倒过来
	float c = std::cos(roll), s = std::sin(roll); p = V(c * p.x - s * p.y, s * p.x + c * p.y, p.z);
	c = std::cos(pitch); s = std::sin(pitch); p = V(p.x, c * p.y - s * p.z, s * p.y + c * p.z); return roty(p, -yaw);
}
static float LIES[PLATE_N + 1];                                                               // 每块落在多高，ready() 里自己落下去
static float one_flake(v3 p, int i) {
	const flake& k = PLATE[i]; const v3 m = mid_of(k), e = p - V(k.x, LIES[i], k.z); const float far = len(e); if (far > 0.95f) return far - 0.80f;
	const v3 q = into(e, k.yaw, k.pitch, k.roll) + m; const float o = std::fmax(outline(k, q.x, q.z), EDGE.at(q.x, q.z)), t = ash_at(q.x, q.z) - ash_at(m.x, m.z), th = thick_of(q.x, q.z);
	return smax(0.72f * (o + 0.004f + 0.30f * std::fmax(t - q.y, 0.0f) + flutes(q)), 0.88f * (std::fabs(q.y - t + 0.5f * th) - 0.5f * th), 0.008f);
}
static float fallen_crust(v3 p, int upto = PLATE_N) { float d = 9.0f; for (int i = 0; i < upto; i++) if (PLATE[i].n) d = std::fmin(d, one_flake(p, i)); return d; }
// 坡上：灰从沿口滑下来，靠着路沿的石头堆成一道缓坡（二十七度往下，逆光还擦得着）；雨在上头冲沟，冲到石头就停。石头的尖、嵌着的小石子一露头就给洗干净了
static float hard(v3 p) { return std::fmin(base(p), boxes(PEB, p)); }                          // 雨冲不动的
static sheet2 ROCK, SLOPE;
static inline float ground_y(float z) { return z < 1.5f ? -0.590f - 0.0543f * (z - 0.8f) : -0.628f - 0.0689f * (z - 1.5f); }                  // 前头那片地（路和桥、灰地的大片）的面，两样在这儿接上
static float ramp_(float x, float z, float b, float bare) {                                     // b 埋了几成；bare 连坡脚那层薄灰也没有
	const float toe = 3.30f + 0.14f * gnl(V(x, 0, 0), 1.05f, 905), g = ground_y(z) + 0.020f - 0.075f * step01(toe - 0.55f, toe + 0.10f, z) - 0.16f * bare, u = sat((z - 0.90f) / (toe - 0.90f));
	return g + b * (0.022f + 0.5954f) * std::pow(1.0f - u, 1.65f) + (0.020f * gnl(V(x, 0, z), 1.3f, 906) + 0.007f * gnl(V(x, 0, z), 5.0f, 907)) * mix(0.6f, 1.0f, b);
}
static inline float seam_b(int join) { return join == 1 ? 1.0f : 0.17f; }
static float ramp(float x, float z) {
	const float l = step01(0.02f, 0.60f, x), r = step01(LEN - 0.02f, LEN - 0.60f, x); float b = sat(BURY(x, z)), bare = 0;
	if (JOIN_L) b = mix(seam_b(JOIN_L), b, l); else bare = step01(1.10f, 0.35f, x + 0.12f * gn(V(x, 0.5f, z) * 3.0f, 940));
	return ramp_(x, z, mix(seam_b(JOIN_R), b, r), bare) + (JOIN_L ? l : 1.0f) * r * SAG(x, z);
}
// 坡上的壳也一片一片地揭了：低下去三厘米，边是断的，底下是湿的。一眼就看得出壳有多厚，人有多大
static float peeled(float x, float z) { const v3 q = V(x, 0.5f, z); return gn(q * V(1.3f, 1, 1.7f), 961 + VAR) + 0.60f * chips(q, 0.250f, 962 + VAR) + 0.22f * chips(q, 0.085f, 963 + VAR); }
static float PEEL_AT = 9.0f;                                                                  // 揭到这个数往上：ready() 里挑，让揭掉的占两成
static float slope_ash(v3 p) {
	if (p.z < 0.52f || p.y > 0.08f) return std::fmax(0.02f, std::fmax(0.60f - p.z, p.y - 0.05f));
	if (p.z < 0.80f && p.y > -0.05f) return 0.02f;
	return std::fmax((p.y - SLOPE.at(p.x, p.z)) * 0.62f, 0.86f - p.z);
}
static float sheets_(v3 p) { return std::fmin(std::fmin(std::fmin(crust(p), fallen_crust(p)), slope_ash(p)), MORE(p)); }
static float lumps(v3 p) { return boxes(LUMP, p); }
static float under_all(v3 p) { return std::fmin(hard(p), sheets_(p)); }
extern "C" void ready() {
	NICK.clear(); for (const gully& g : GULLY) if (g.run > 0) NICK.push_back(g);
	for (float x = 0.24f; x < LEN - 0.24f;) { const uint32_t h = hsh((int)(x * 1000), 1, VAR, 911); bool busy = false; for (const flake& k : PLATE) for (int i = 0; i < k.n; i++) for (int j = 0; j < i; j++) if (k.at[i][1] > 1.0f && k.at[j][1] > 1.0f && (x - k.at[i][0]) * (x - k.at[j][0]) < 0.0f) busy = true; if (busy) { x += 0.05f; continue; } const float big = rnd(h), run = big > 0.86f ? 0.20f + 0.16f * rnd(mixh(h + 1)) : 0.035f + 0.110f * sqr(rnd(mixh(h + 1))); NICK.push_back({x, run, 0.006f + 0.060f * run + 0.012f * rnd(mixh(h + 2)), 0.9f * (rnd(mixh(h + 3)) - 0.5f)}); x += 0.07f + 0.30f * sqr(rnd(mixh(h + 4))); }
	const size_t main_n = NICK.size(); for (size_t i = 0; i < main_n; i++) if (NICK[i].run > 0.17f) for (int j = 0; j < 2; j++) { const gully g = NICK[i]; const uint32_t h = hsh((int)i, j, VAR, 912); const float at = (0.25f + 0.45f * rnd(h)) * g.run; NICK.push_back({g.x + g.lean * at, at + 0.05f + (0.25f + 0.30f * rnd(mixh(h + 1))) * g.run, 0.45f * g.wide, g.lean + (j ? 1.1f : -1.1f) * (0.7f + 0.6f * rnd(mixh(h + 2)))}); }
	for (sheet2* s : {&TOP, &EDGE, &MAIN, &WX, &WZ}) s->size(-0.50f, -1.22f, 4.12f, 1.60f, 0.005f);
	WX.draw([](float x, float z) { const v3 q = V(x, 0.5f, z); return free_(x) * (0.034f * chips(q, 0.190f, 921) + 0.014f * chips(q, 0.065f, 922) + 0.004f * gn(q * 34.0f, 923)); });
	WZ.draw([](float x, float z) { const v3 q = V(x, 7.5f, z); return free_(x) * (0.034f * chips(q, 0.190f, 924) + 0.014f * chips(q, 0.065f, 925) + 0.004f * gn(q * 34.0f, 926)); });
	TOP.draw(top_of); EDGE.draw(edge_of); MAIN.draw(main_of);
	auto runs = [](float x, float z) { return step01(0.90f, 0.95f, z); };
	auto alone = [&](float x, float z) { return step01(0.0f, 0.22f, x) * step01(LEN, LEN - 0.22f, x) * runs(x, z); };
	std::vector<inflow> in; for (const gully& g : GULLY) if (g.run > 0.21f) in.push_back({g.x, lip_z(g.x) + 0.02f, 2600.0f * g.run * g.run / 0.09f});          // 只有大沟才淌得下去：一截两三道深的就够，密了远看是一座小山
	ROCK.size(-0.50f, 0.50f, 4.12f, 3.54f, 0.012f); ROCK.draw([](float x, float z) { float y = 0.05f; for (int t = 0; t < 60 && y > -0.76f; t++) { const float d = base(V(x, y, z)); if (d < 0.002f) break; y -= std::fmax(0.8f * d, 0.004f); } return y; });
	SLOPE.size(-0.50f, 0.50f, 4.12f, 3.54f, 0.007f); sheet2 rock = SLOPE; rock.draw([](float x, float z) { return ROCK.at(x, z); }); {
		std::vector<float> all; for (float z = 1.00f; z < 2.90f; z += 0.02f) for (float x = 0.3f; x < LEN - 0.3f; x += 0.02f) all.push_back(peeled(x, z)); std::nth_element(all.begin(), all.begin() + all.size() * 4 / 5, all.end()); PEEL_AT = all[all.size() * 4 / 5];
	}
	SLOPE.draw([](float x, float z) { return ramp(x, z) - 0.030f * step01(PEEL_AT - 0.012f, PEEL_AT + 0.012f, peeled(x, z)) * free_(x) * step01(0.98f, 1.06f, z) * step01(3.20f, 3.00f, z); }); PEB.clear(); sow(SLOPE, 22, VAR, 0.12f, 3.88f, 1.00f, 3.10f, 0.055f);
	wash(SLOPE, rock, 50, 0.00022f, 30.0f, 0.110f, VAR, in, alone, 5200.0f);
	for (int side = 0; side < 2; side++) {                                                     // 接缝两边的坡：同一种接头都用同一小片，算一回盖上去，接起来就看不出缝
		const int join = side ? JOIN_R : JOIN_L; if (!join) continue;
		sheet2 seam_; seam_.size(-0.70f, 0.50f, 0.70f, 3.54f, 0.007f); sheet2 r2 = seam_; r2.draw([](float x, float z) { return ROCK.at(x, z) - (x > 0.05f ? 1.0f : 0.0f); }); seam_.draw([&](float x, float z) { return ramp_(std::fmin(x, 0.04f), z, seam_b(join), 0); });
		std::vector<inflow> one; if (join == 1) one.push_back({-0.16f, 0.99f, 1500.0f}); wash(seam_, r2, 50, 0.00022f, 30.0f, 0.100f, -join, one, runs, 5200.0f);
		for (int j = 0; j < SLOPE.nz; j++) for (int i = 0; i < SLOPE.nx; i++) {
			const float x = SLOPE.x0 + i * SLOPE.h, z = SLOPE.z0 + j * SLOPE.h, w = 0.05f * gn(V(0.5f, 0.5f, z * 4.0f), 939); float& v = SLOPE.y[(size_t)j * SLOPE.nx + i];
			if (!side && x < 0.42f) v = mix(seam_.at(x, z), v, step01(0.12f, 0.40f, x + w)); else if (side && x > LEN - 0.42f) v = mix(seam_.at(x - LEN, z), v, step01(-0.12f, -0.40f, x - LEN - w));
		}
	}
	pedestals(SLOPE);
	BEFORE_REST
	auto under = [](v3 p, int i) { return std::fmin(std::fmin(hard(p), slope_ash(p)), std::fmin(crust(p), fallen_crust(p, i))); };
	for (int i = 0; i < PLATE_N; i++) {
		const flake& k = PLATE[i]; LIES[i] = 0; if (!k.n) continue; const v3 m = mid_of(k); std::vector<v3> pts;
		for (float x = m.x - 0.8f; x < m.x + 0.8f; x += 0.045f) for (float z = m.z - 0.7f; z < m.z + 0.7f; z += 0.045f) if (std::fmax(outline(k, x, z), EDGE.at(x, z)) < -0.012f) pts.push_back(outof(V(x, ash_at(x, z) - ash_at(m.x, m.z) - thick_of(x, z), z) - m, k.yaw, k.pitch, k.roll));
		auto hits = [&](float y) { for (const v3& q : pts) if (under(q + V(k.x, y, k.z), i) < 0) return true; return false; };
		float hi = 0.40f, lo = -0.75f; for (float y = hi; y > lo; y -= 0.02f) { if (hits(y)) { lo = y; break; } hi = y; } for (int t = 0; t < 6; t++) { const float y = 0.5f * (lo + hi); (hits(y) ? lo : hi) = y; }
		LIES[i] = lo + k.lift;
	}
	LUMP.clear(); strew(SPILL, sizeof(SPILL) / sizeof(SPILL[0]), VAR, 0.16f, -0.70f, under_all, V(0.10f, 0, -1.10f), V(LEN - 0.10f, 0, BOX.hi.z - 0.40f));
}
static float ash_d(v3 p) { return std::fmin(sheets_(p), lumps(p)); }
static bool is_ash(v3 p) { return ash_d(p) < hard(p) + 0.0015f; }
static float whole_d(v3 p) { return std::fmin(hard(p), ash_d(p)); }
extern "C" void prepare() {
	if (form_only(whole_d)) return;
	fill(G, BOX.lo, BOX.hi, 0.0055f, whole_d, 3.0f);
	auto where = [](v3 p, v3 n) { return step01(-0.06f, -0.12f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * step01(0.95f, 0.6f, n.y) * step01(0.6f, 0.8f, p.z) * (is_ash(p) ? 0.15f : 1.0f); };
	erode(G, 60000, 200, 0.00010f, 0.016f, 0.30f, 0.45f, 2, where);
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	keep_big(G); redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float skin(v3 p) {
	const float d = body(p); if (d > 0.04f || d < -0.04f) return d;
	const float r = is_ash(p) ? ash_skin(p, d, body) : JOIN_L == JOIN_R ? loop(p, one_skin) : one_skin(p, VAR * 1000);
	return std::fmin(r, std::fmax(pond(p), -0.004f));                                          // 踩破的地方、石板缝里汪着水，跟石板路一样
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	const v3 q = V(p.x, 0.5f, p.z);
	if (is_ash(p)) {
		const bool down = p.z > 0.86f && p.y < -0.075f; float wet, tone;
		if (down) {                                                                          // 坡上：斜一点，吃光少，本色提一截；揭了皮的地方、沟里头是湿的；快到沿口影子里的也湿
			const float low = SLOPE.at(p.x, p.z) - p.y; wet = 0.62f * step01(PEEL_AT - 0.03f, PEEL_AT + 0.03f, peeled(p.x, p.z)) * free_(p.x) * step01(0.98f, 1.06f, p.z) + 0.25f * step01(0.02f, 0.35f, gn(q * 1.7f, 941)) + step01(0.004f, 0.02f, low) * 0.2f; tone = mix(0.172f, 0.205f, step01(0.97f, 0.86f, n.y));      // 脚前头平的那一片压到四成灰以下，教学提示的字写在那儿
		} else { const float e = EDGE.at(p.x, p.z); wet = 0.55f * step01(0.55f, 0.95f, trodden(p.x, p.z)) + 0.30f * step01(0.10f, 0.45f, gn(q * 1.5f, 942)) + 0.18f * step01(-0.10f, 0.0f, e); tone = 0.142f; }
		return watered(ash_paint(p, n, cave, edge, tone, wet), p, n);
	}
	Paint c = ground_paint(p, n, ao, cave, edge); const bool top = p.y > -0.045f && n.y > 0.55f; c.alb = c.alb * mix(JOIN_L ? 0.55f : mix(1.0f, 0.55f, step01(0.2f, 2.2f, p.x)), 1.0f, top ? 0.4f : 0.0f);          // 旧路压暗：灰是灰的，石头是黑的，两样才分得开
	// 灰浆：灰壳压着的沿口往下淌，石头脸上一道一道灰白的印子；缝里、坑里也淤着
	const float over = 1.0f - step01(-0.02f, 0.10f, EDGE.at(p.x, std::fmin(p.z, 0.90f))), run = step01(0.10f, 0.42f, gn(V(p.x * 17.0f, p.y * 1.3f, p.z * 17.0f), 943) + 0.35f * gn(V(p.x * 5.0f, 0.5f, 0.5f), 944)) * step01(-0.52f, -0.10f, p.y) * step01(0.55f, 0.75f, p.z) * over, silt = step01(0.25f, 0.62f, cave + 0.18f * gn(p * 21.0f, 945)) * step01(0.0f, 0.5f, n.y);
	const float k = sat(0.55f * run + 0.60f * silt) * (JOIN_L ? 1.0f : step01(0.6f, 2.2f, p.x)); Paint s = ash_paint(p, n, 0.3f * cave, 0, 0.13f, 0.35f); return watered(blend(c, s, k), p, n);
}
