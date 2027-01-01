// 路脚坡，叁：草皮。路肩塌出来一扇土，路上的草一年一年往外爬，爬过路沿，顺着土坡盖下去，一墩一墩的，叶子全让雨水往下坡梳。
// 谁做的：草。怎么坏的：坡吃透了水，草皮底下的土往外坐，从路沿跟前自己坠开一道口子：上头最宽，往右下越来越窄，到坡脚合上了；断边厚厚的、毛着，口子里是黄土、碎石，几条草根还扯着。左边坡沿上又塌下来两坨，带着草皮坐在半道上。
// 影子：一扇往两边落的坡，左边收得快、右边拖得长，左边那条边让两坨塌下来的土断成三截，不是一条直线；当中斜着一道往下收没的口子。爬上路面的那一截也毛着。
#define VERGE_TOP 0.16f
#define VERGE_LEN 4.8f
#define VERGE_BOX {{-0.05f, -1.04f, 0.60f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.85f}}
static const int VAR = 191;
#include "core.hpp"
#include "block.hpp"
#include "foot.hpp"
// 坠开的口子：从路沿跟前往右下斜；y 里带的是有多宽，上头宽，到下头收没
static const trail TEAR = {{1.16f, 0.150f, 1.00f}, {1.46f, 0.255f, 1.28f}, {1.78f, 0.225f, 1.62f}, {2.06f, 0.155f, 1.92f}, {2.34f, 0.085f, 2.14f}, {2.58f, 0.035f, 2.32f}, {2.74f, 0.000f, 2.48f}};
// 离塌口多远：塌口在路沿上，一米来宽，土从那儿往外散成一扇，左边短、右边长
static inline float from_lip(float x, float z) { const float dx = std::fmax(1.36f * (1.25f - x), 0.74f * (x - 2.30f)), dz = std::fmax(z - 1.0f, 0.0f); return std::hypot(smax(dx, 0.0f, 0.18f), dz); }
static inline float lay_(float x, float z) {                              // 草皮底下的土坡
	const float u = x + 0.17f * gn(V(x * 0.9f, 0.5f, z * 0.8f), 19101), d = from_lip(u, z + 0.14f * gn(V(x * 1.1f, 3.5f, z * 1.1f), 19100));
	return -0.030f - 0.100f * std::fmax(1.0f - z, 0.0f) - 0.300f * d - 0.14f * sqr(std::fmax(d - 2.0f, 0.0f)) - 0.8f * sqr(std::fmax(0.35f - x, 0.0f)) + 0.050f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 19102) * step01(0.0f, 0.5f, d) + 0.018f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 19103);
}
// 左边坡沿上塌下来的两坨：正中、转多少、半长、半厚、顶比底下的坡高多少、顶往右、往外各落几米；塌走的地方留一个凹口
struct slid { float x, z, yaw, rx, rz, h, a, b; };
static const slid CLOD[] = {{0.74f, 1.30f, 0.34f, 0.270f, 0.200f, 0.120f, -0.30f, -0.20f}, {0.21f, 1.58f, -0.40f, 0.190f, 0.160f, 0.105f, 0.06f, -0.26f}};
static const float GAP[][5] = {{1.10f, 1.14f, 0.19f, 0.36f, 0.160f}, {0.45f, 1.36f, 0.12f, 0.28f, 0.080f}};          // 凹口：正中、半宽、半深、低下去多少
static inline float gaps(float x, float z) { float g = 0; for (const auto& q : GAP) { const float u = (x - q[0] + 0.05f * gn(V(x * 4.0f, 0.5f, z * 4.0f), 19132)) / q[2], v = (z - q[1]) / q[3]; g = std::fmax(g, q[4] * step01(1.25f, 0.55f, std::hypot(u, v))); } return g; }
static inline float clods(float x, float z, float* top) {                 // 在坨子上有几成（边上一拃收到坡面）；top 坨子顶有多高
	float m = 0; *top = -9.0f; const float px = x + 0.050f * gn(V(x * 4.4f, 2.5f, z * 4.4f), 19133) + 0.022f * gn(V(x * 14.0f, 2.5f, z * 14.0f), 19134), pz = z + 0.050f * gn(V(x * 4.4f, 7.5f, z * 4.4f), 19135) + 0.022f * gn(V(x * 14.0f, 7.5f, z * 14.0f), 19136);
	for (const slid& q : CLOD) { const float ex = px - q.x, ez = pz - q.z, c = std::cos(q.yaw), n = std::sin(q.yaw), u = (ex * c + ez * n) / q.rx, v = (-ex * n + ez * c) / q.rz, d = std::pow(std::fabs(u), 2.4f) + std::pow(std::fabs(v), 2.4f), k = step01(1.0f, 0.62f, d); if (k > m) { m = k; *top = lay_(q.x, q.z) + q.h + q.a * (x - q.x) + q.b * (z - q.z); } }
	return m;
}
static inline float torn(float x, float z, float* s, float* w) { const float t = TEAR.at(x, z, s, w); return -t + 0.045f * gn(V(x * 2.8f, 0.5f, z * 2.8f), 19108) + 0.018f * gn(V(x * 10.0f, 0.5f, z * 10.0f), 19109); }          // 正的是口子往左下那一边
static inline float rod(float x, float z, float ax, float az, float bx, float bz, float r) { const float dx = bx - ax, dz = bz - az, t = sat(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)); return r - std::hypot(x - ax - t * dx, z - az - t * dz); }
// 草皮铺到哪儿：正的在草皮上，离边多远。整整一张，左边短、右边拖得长，边让水啃得豁豁牙牙
static inline float quilt(float x, float z) {
	const float up = 0.86f + 0.07f * gn(V(x * 2.4f, 0.5f, 0.5f), 19104) - 0.15f * bell(x - 1.56f, 0.17f) - 0.08f * bell(x - 2.20f, 0.14f) + 0.5f * step01(1.28f, 0.98f, x) + 0.5f * step01(2.45f, 2.90f, x);
	const float all = std::fmax(std::fmax(std::fmax(rod(x, z, 1.66f, 1.10f, 1.16f, 1.86f, 0.55f), rod(x, z, 1.26f, 1.90f, 1.66f, 2.58f, 0.46f)), rod(x, z, 1.90f, 1.30f, 2.86f, 2.10f, 0.76f)), std::fmax(std::fmax(rod(x, z, 2.70f, 1.20f, 3.94f, 1.78f, 0.42f), rod(x, z, 2.70f, 2.10f, 3.30f, 2.78f, 0.33f)), rod(x, z, 1.96f, 2.16f, 2.74f, 2.62f, 0.34f)));          // 最后一条：口子底下草皮是连着的
	return std::fmin(all + 0.13f * gn(V(x * 1.5f, 0.5f, z * 1.5f), 19105) + 0.075f * gn(V(x * 3.9f, 0.5f, z * 3.9f), 19106) + 0.030f * gn(V(x * 11.0f, 0.5f, z * 11.0f), 19116), z - up + 0.02f * gn(V(x * 11.0f, 0.5f, z * 11.0f), 19117));
}
// 墩子：草长成一墩一墩的，有大有小，大的先摆好，小的撒在旁边；往下坡那头鼓
static inline float z_of(float z) { return std::fmax(z - 0.55f, 0.1f); }
struct hump { float x, z, r, h, yaw; int s; };
static std::vector<hump> HUMPS;
static bool heap_up() {
	static const hump BIG[] = {{1.66f, 1.06f, 0.15f, 0.030f, 0, 0}, {2.40f, 1.16f, 0.27f, 0.050f, 0, 0}, {3.02f, 1.62f, 0.30f, 0.066f, 0, 0}, {1.20f, 1.66f, 0.24f, 0.046f, 0, 0}, {1.62f, 2.42f, 0.20f, 0.046f, 0, 0}, {3.18f, 2.34f, 0.20f, 0.050f, 0, 0}, {3.78f, 1.80f, 0.18f, 0.046f, 0, 0}};          // 墩子不高，让叶子盖着
	for (hump b : BIG) { b.yaw = std::atan2(z_of(b.z), b.x - 1.8f); b.s = (int)HUMPS.size(); HUMPS.push_back(b); }
	for (int i = 0; i < 160 && (int)HUMPS.size() < 26; i++) {
		const float x = 0.55f + 3.9f * rnd1(i, 19118), z = 0.98f + 2.3f * rnd1(i, 19119), r = 0.050f + 0.085f * std::pow(rnd1(i, 19124), 1.7f); float s, w; const float t = torn(x, z, &s, &w); if ((t > -r && t < w + r) || quilt(x, z) < 0.5f * r) continue; bool bad = false; for (const hump& b : HUMPS) bad |= std::hypot(x - b.x, z - b.z) < 0.75f * (r + b.r);
		if (bad) continue; HUMPS.push_back({x, z, r, r * (0.20f + 0.14f * rnd1(i, 19125)), std::atan2(z_of(z), x - 1.8f), (int)HUMPS.size()});
	}
	return true;
}
static const bool HEAPED = heap_up();
static inline float humps(float x, float z) {
	const float px = x + 0.040f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 19126) + 0.016f * gn(V(x * 13.0f, 0.5f, z * 13.0f), 19127), pz = z + 0.040f * gn(V(x * 5.0f, 5.5f, z * 5.0f), 19128) + 0.016f * gn(V(x * 13.0f, 5.5f, z * 13.0f), 19129); float m = 0;
	for (const hump& b : HUMPS) { const float ex = px - b.x, ez = pz - b.z, c = std::cos(b.yaw), s = std::sin(b.yaw), u = (ex * c + ez * s) / (b.r * 1.28f), v = (-ex * s + ez * c) / b.r, d = u * u + v * v; if (d < 1.0f) m = std::fmax(m, b.h * std::pow(1.0f - d, 0.60f) * (1.0f + 0.30f * u)); }
	return m;
}
// 叶子顺着坡往下梳，一道一道细的朝外散开，走得不直
static inline float hair(float x, float z) { const float bend = 0.30f * gn(V(x * 1.3f, 0.5f, z * 1.3f), 19130) + 0.10f * gn(V(x * 3.4f, 0.5f, z * 3.4f), 19131), a = (x - 1.80f + bend) / (z + 0.55f); return 0.020f * gn(V(x * 2.3f, 0.5f, z * 2.1f), 19110) + 0.008f * gn(V(x * 7.0f, 0.5f, z * 6.0f), 19111) + 0.008f * gn(V(a * 30.0f, 0.5f, z * 4.6f), 19112) + 0.006f * gn(V(a * 72.0f, 0.5f, z * 9.0f), 19107); }
static inline float sod_at(float x, float z, float* hole_) {             // 草皮盖了几成
	float s, w; const float t = torn(x, z, &s, &w), open = w * step01(0.0f, 0.25f, s); const float hole = step01(-0.012f, 0.016f, t) * step01(open + 0.030f, open - 0.030f, t) * step01(0.03f, 0.25f, s); *hole_ = hole;
	float top; const float lid = step01(0.55f, 0.85f, clods(x, z, &top)); return std::fmax(step01(-0.005f, 0.030f, quilt(x, z)) * (1.0f - hole) * step01(0.060f, 0.015f, gaps(x, z)), lid);
}
static float LAND(float x, float z, float y) {
	float s, w, hole; const float soil = lay_(x, z), on = sod_at(x, z, &hole), t = torn(x, z, &s, &w);
	const float brow = step01(-0.30f, -0.03f, t) * step01(0.02f, -0.01f, t) * step01(0.1f, 0.5f, s) * step01(TEAR.end(), TEAR.end() - 0.6f, s);          // 口子上沿：草皮的断边，厚厚一道
	const float curb = step01(1.34f, 0.94f, z) * step01(1.02f, 1.24f, x) * step01(2.72f, 2.44f, x), bed = mix(soil, std::fmax(soil, -0.030f), curb * on);          // 路沿上那一截，底下是石板
	float top; const float lump = clods(x, z, &top);
	const float in = quilt(x, z); float h = bed - gaps(x, z) + on * (0.036f + 0.030f * step01(0.02f, 0.24f, in) + 0.014f * bell(in - 0.06f, 0.05f) + humps(x, z) * step01(0.0f, 0.10f, in) + hair(x, z) + 0.030f * brow);
	h = mix(h, soil - 0.045f + 0.020f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 19114) + 0.25f * std::fmax(t - 0.5f * w, 0.0f), hole);
	if (lump > 0) h = std::fmax(h, mix(soil - 0.03f, top + hair(x, z) + 0.022f * gn(V(x * 5.0f, 9.5f, z * 5.0f), 19137), lump));          // 塌下来的坨子：顶上还是那层草皮
	return std::fmax(y, h) + 0.006f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 19115) * (1.0f - on);
}
static const float STONE_LIT = 0.64f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { float s, w; const float t = torn(x, z, &s, &w); return mix(1.08f, 1.24f, step01(0.26f, 0.05f, std::fabs(t - w - 0.06f)) * step01(0.3f, 0.9f, s)); }          // 亮的是口子下沿那一条
static float SPARED(float x, float z) { float h; return sod_at(x, z, &h) > 0.3f ? 0.03f : 0.16f * step01(0.55f, 0.95f, x) + 0.01f; }          // 左头落得陡，别让雨冲成一道一道的梳子
static mixes TILT(float x, float z) { float hole; const float on = sod_at(x, z, &hole); mixes m{0, 0, 0}; m.sod = 0.95f * on - 0.30f * (1.0f - on); m.grit = -0.30f * on + 0.14f * (1.0f - on); m.litter = -0.06f + 0.12f * on; return m; }
static void STONES(std::vector<block>& q) {
	drop_stone(q, 4.20f, 2.44f, V(0.150f, 0.085f, 0.110f), 0.6f, 0.18f, -0.16f, 19120, 0.50f, 0.82f, 1.0f, 3, 0.012f);
	drop_stone(q, 0.66f, 1.98f, V(0.170f, 0.100f, 0.120f), -0.4f, 0.20f, -0.26f, 19121, 0.48f, 0.78f, 1.0f, 3, 0.012f);
	drop_stone(q, 0.42f, 2.26f, V(0.105f, 0.065f, 0.080f), 0.5f, -0.10f, -0.20f, 19124, 0.44f, 0.76f, 1.0f, 2, 0.0f);
	drop_stone(q, 1.06f, 1.44f, V(0.075f, 0.050f, 0.062f), 1.1f, 0.16f, 0.12f, 19125, 0.46f, 0.74f, 1.0f, 2, 0.0f);
	drop_stone(q, 2.42f, 2.42f, V(0.105f, 0.060f, 0.080f), 0.5f, 0.16f, 0.20f, 19122, 0.45f, 0.80f, 1.0f, 2, 0.0f);
	drop_stone(q, 2.66f, 2.92f, V(0.140f, 0.075f, 0.100f), -0.3f, -0.12f, 0.22f, 19123, 0.45f, 0.78f, 1.0f, 3, 0.010f);
	for (int i = 0; i < 90; i++) { const float x = 0.3f + 4.3f * rnd1(i, 19130), z = 1.1f + 2.3f * rnd1(i, 19131), r = 0.014f + 0.036f * std::pow(rnd1(i, 19132), 2.2f); float hole; if (sod_at(x, z, &hole) > 0.05f || lay_(x, z) < -0.90f) continue; drop_stone(q, x, z, V(r * 1.3f, r * 0.7f, r), 6.28f * rnd1(i, 19133), 0.4f * (rnd1(i, 19134) - 0.5f), 0.4f * (rnd1(i, 19135) - 0.5f), 19140 + i, 0.30f, 0.62f + 0.3f * rnd1(i, 19136), 1.0f, 1, 0); }
}
static std::vector<tuft> plant() {                                        // 路沿上一丛一丛立着的，亮的路面衬着看得出是草；坡上的长，都往下坡倒
	std::vector<tuft> q; float hole;
	static const float LIP[][5] = {{1.44f, 0.90f, 0.036f, 0.150f, 0.34f}, {1.58f, 0.84f, 0.030f, 0.215f, 0.28f}, {1.68f, 0.96f, 0.034f, 0.120f, 0.60f}, {1.98f, 0.98f, 0.030f, 0.105f, 0.70f}, {2.16f, 0.86f, 0.038f, 0.240f, 0.30f}, {2.27f, 0.93f, 0.032f, 0.160f, 0.52f}, {2.46f, 1.02f, 0.036f, 0.190f, 0.46f}, {2.74f, 1.12f, 0.030f, 0.150f, 0.55f}, {1.24f, 1.12f, 0.034f, 0.170f, 0.50f}};
	for (size_t i = 0; i < sizeof(LIP) / sizeof(LIP[0]); i++) { const float* b = LIP[i]; if (sod_at(b[0], b[1], &hole) > 0.5f) tuft_at(q, b[0], b[1], b[2], b[3], b[4], 0.7f + 1.7f * rnd1((int)i, 19150), 19200 + (int)i); }
	static const float ON[][5] = {{0.62f, 1.26f, 0.034f, 0.190f, 0.40f}, {0.78f, 1.36f, 0.036f, 0.150f, 0.62f}, {0.88f, 1.24f, 0.030f, 0.210f, 0.34f}, {0.70f, 1.40f, 0.030f, 0.120f, 0.75f}, {0.16f, 1.54f, 0.032f, 0.160f, 0.50f}, {0.28f, 1.60f, 0.030f, 0.120f, 0.66f}};          // 两坨土顶上的
	for (size_t i = 0; i < sizeof(ON) / sizeof(ON[0]); i++) { const float* b = ON[i]; tuft_at(q, b[0], b[1], b[2], b[3], b[4], 1.2f + 2.4f * rnd1((int)i, 19158), 19210 + (int)i); }
	for (int i = 0; i < 400 && (int)q.size() < 56; i++) {
		const float x = 0.70f + 3.6f * rnd1(i, 19151), z = 1.12f + 1.9f * rnd1(i, 19152); if (sod_at(x, z, &hole) < 0.7f || quilt(x, z) < 0.03f || gn(V(x * 1.9f, 8.5f, z * 1.9f), 19157) < -0.02f) continue; bool close = false; for (const tuft& b : q) close |= std::hypot(b.at.x - x, b.at.z - z) < 0.085f; if (close) continue;
		tuft_at(q, x, z, 0.030f + 0.018f * rnd1(i, 19153), 0.160f + 0.150f * rnd1(i, 19154), 0.52f + 0.38f * rnd1(i, 19155), std::atan2(z_of(z), x - 1.8f) + 0.9f * (rnd1(i, 19156) - 0.5f), 19220 + i);
	}
	return q;
}
extern "C" int stubs(float* out, int cap) { static const std::vector<tuft> T = plant(); return hand_over(T, out, cap); }
// 口子里扯着没断的草根
#include "strand.hpp"
static std::vector<std::vector<v3>> ROOT_AT; static std::vector<strand> ROOT;
static bool hang() {
	for (int i = 0; i < 6; i++) {
		const float s = 0.55f + (TEAR.end() - 1.30f) * (i + 0.8f * rnd1(i, 19180)) / 6.0f, a = TEAR.yaw(s); const v3 c = TEAR.pos(s); float s2, w; TEAR.at(c.x, c.z, &s2, &w); const float nx = -std::sin(a), nz = std::cos(a), L = w * (0.50f + 0.8f * rnd1(i, 19181)), y0 = set_on(c.x - 0.04f * nx, c.z - 0.04f * nz);
		std::vector<v3> q; for (int k = 0; k < 4; k++) { const float f = k / 3.0f, o = -0.05f + L * f; const float x = c.x + o * nx + 0.05f * (rnd1(i * 5 + k, 19182) - 0.5f), z = c.z + o * nz + 0.05f * f; q.push_back(V(x, k == 0 ? y0 - 0.012f : mix(y0 - 0.02f, set_on(x, z) + 0.010f, f) - 0.020f * std::sin(3.14159f * f), z)); }
		ROOT_AT.push_back(q);
	}
	for (size_t i = 0; i < ROOT_AT.size(); i++) ROOT.push_back({ROOT_AT[i].data(), 4, 0.0075f + 0.005f * rnd1((int)i, 19183), 0.0050f, 10, (int)i + 1});
	string_up(ROOT.data(), (int)ROOT.size(), 0.45f); return true;
}
static const bool HUNG = hang();
static float extra(v3 p, int* k) { *k = 10; return cords(p).d; }
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.06f, 0.055f, 0.05f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "verge_skin.hpp"
