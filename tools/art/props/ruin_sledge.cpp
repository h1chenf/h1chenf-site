// 陷在半路的石头橇：拉石头用的木橇，两根天生弯头的粗木头并着，横着绑几根档；上头一块刚凿出毛坯的方石头。
// 橇头栽进泥里，屁股翘起来，石头往前滑，顶在横档上，再也拖不动了。人把绳子扯断，走了。
// 影子靠橇头认：前头两根弯木头翘在天光里，一前一后错开；石头又短又高，朝天的那个大角崩没了，不是一口长箱子。石头身上什么也不绑，断了的拖绳扔在前头地上。
// 屁股底下还垫着一根滚木。
#include "core.hpp"
static const box BOX = {{-1.86f, -0.14f, -1.10f}, {2.16f, 1.62f, 1.26f}};
#ifndef CELL
#define CELL 0.0062f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define EXTRA
#define WASH 0.12f
#define NICKS 40
enum { BLOCK = 9951 };
#include "rubble.hpp"

// 橇自己的位置（平着、朝右）换成陷下去以后的：绕着头往前栽 13 度，再朝镜头拧 14 度。数写死，摆石头那会儿还没得算
static v3 sunk(v3 p) {
	const float c = 0.97437f, s = 0.22495f, C = 0.97030f, S = 0.24192f, x = 0.9f + (p.x - 0.9f) * c + p.y * s, y = p.y * c - (p.x - 0.9f) * s;
	return V(x * C - p.z * S - 0.28f, y - 0.05f, x * S + p.z * C - 0.10f);
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != BLOCK) return d;
	// 毛坯：每面拿尖镐斜着剔过一遍，一道一道的沟，深浅不匀
	const float a = std::fabs(q.x) / s.r.x, b = std::fabs(q.y) / s.r.y, c = std::fabs(q.z) / s.r.z;
	const v3 f = c >= a && c >= b ? V(q.x, q.y, 1.3f) : (a >= b ? V(q.z, q.y, 5.1f) : V(q.x, q.z, 9.7f));
	const float w = (f.x * 0.50f + f.y * 0.87f) / 0.052f + 0.9f * gn(V(f.x * 3.0f, f.y * 3.0f, f.z), 701), k = w - std::floor(w);
	d += 0.0085f * std::pow(1.0f - std::fabs(2.0f * k - 1.0f), 1.5f) * step01(-0.45f, 0.20f, gn(V(std::floor(w) * 1.37f, (f.x * 0.87f - f.y * 0.50f) * 4.0f, f.z), 702)) + 0.010f * facets(u, 0.20f, 703);
	// 从石层上劈下来的那一排楔眼，留了半边：在前脸的上沿
	const float x = q.x - 0.10f, n = std::floor(x / 0.115f + 0.5f), e = x - n * 0.115f + 0.005f * gn(V(n * 3.1f, 0.5f, 0.5f), 551), deep = 0.095f + 0.040f * rnd1((int)n + 40, 8891);
	if (n > -4 && n < 4) d = smax(d, -std::fmax(std::hypot(e, q.z - s.r.z + 0.012f) - 0.027f, s.r.y - deep - q.y), 0.004f);
	return d;
}
static void lay() {
	{	// 石头：长一米零四、高八十六，长不到高的一又四分之一
		ash& s = crag(V(0.28f, 0.715f, 0.0f), V(0.54f, 0.44f, 0.42f), {{V(1, 0.05f, 0.06f), 0.515f}, {V(-1, 0.07f, -0.05f), 0.525f}, {V(0.05f, 1, 0.04f), 0.425f}, {V(-0.04f, -1, 0), 0.430f}, {V(0.04f, 0.06f, 1), 0.400f}, {V(0, 0.05f, -1), 0.400f},
			{V(-0.72f, 0.68f, 0.14f), 0.475f}, {V(0.60f, -0.42f, 0.66f), 0.600f}, {V(0.45f, 0.70f, -0.55f), 0.640f}}, BLOCK);
		s.wear = 0.006f; s.tone = 0.86f; s.grime = 0.5f;
		swing(s, V(0.9f, 0, 0), 0, 0, -13.0f, V(0, 0, 0)); swing(s, V(0, 0, 0), -14.0f, 0, 0, V(-0.28f, -0.05f, -0.10f)); }
	// 橇头前面拱起来的泥里翻出来的石头，垫过轮子似的塞在滚木底下的
	falling(V(1.62f, 0.45f, 0.78f), V(0.150f, 0.095f, 0.120f), 9961, 30.0f); falling(V(1.90f, 0.35f, 0.35f), V(0.110f, 0.075f, 0.095f), 9962, 80.0f); falling(V(1.28f, 0.55f, 0.98f), V(0.085f, 0.055f, 0.070f), 9963, 10.0f);
	falling(V(-1.22f, 0.25f, 0.42f), V(0.135f, 0.085f, 0.110f), 9964, 60.0f); falling(V(-1.52f, 0.30f, 0.16f), V(0.080f, 0.055f, 0.070f), 9965, 140.0f); falling(V(-0.48f, 0.25f, 0.86f), V(0.070f, 0.045f, 0.060f), 9966, 200.0f);
	for (int i = 0; i < 7; i++) { const float r = 0.030f + 0.035f * rnd1(i, 9971); falling(V(-0.10f + 1.15f * rnd1(i, 9972), 0.16f + 0.06f * i, 0.80f + 0.30f * rnd1(i, 9973)), V(r * 1.5f, r * 0.6f, r), 9980 + i, 360.0f * rnd1(i, 9974)); }      // 石头上磕下来的渣
	guard(V(-1.10f, -0.1f, -0.90f), V(-0.68f, 0.30f, 0.72f)); guard(V(0.2f, -0.1f, -0.60f), V(1.45f, 0.45f, 0.70f));
#ifndef UNSETTLED
	#include "settled/ruin_sledge.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.6f) return 9.0f;
	static const float M[][5] = {{1.36f, 0.24f, 0.66f, 0.80f, 0.170f}, {0.70f, 0.10f, 0.95f, 0.80f, 0.080f}, {-0.86f, -0.05f, 0.55f, 0.95f, 0.060f}};      // 橇头拱起来一堆泥
	return mound(p, M);
}

// ---------------- 木头：两根弯头的橇腿、四根横档、一根滚木 ----------------
static const float PITH[2] = {0.012f, -0.010f};
static const float RINGW = 0.016f, RELIEF = 0.0050f;
static const knot KNOT[] = {{0.70f, 80.0f, 0.026f}, {1.62f, 200.0f, 0.022f}, {10.90f, 100.0f, 0.024f}, {12.30f, 40.0f, 0.020f}, {31.10f, 60.0f, 0.022f}};
static const split SPLIT[] = {{85.0f, 0.00f, 1.10f, 0.0100f, 0.055f, 1}, {70.0f, 2.35f, 3.55f, 0.0085f, 0.045f, 2}, {95.0f, 10.2f, 11.6f, 0.0095f, 0.050f, 3}, {60.0f, 12.6f, 13.6f, 0.0080f, 0.040f, 4}, {80.0f, 29.9f, 31.6f, 0.0110f, 0.060f, 5}, {90.0f, 20.0f, 20.9f, 0.0060f, 0.030f, 6}};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o;
		static const float PT[7][3] = {{-1.30f, 0.120f, 0.086f}, {-0.35f, 0.112f, 0.094f}, {0.62f, 0.120f, 0.094f}, {1.06f, 0.205f, 0.090f}, {1.35f, 0.500f, 0.080f}, {1.47f, 0.960f, 0.066f}, {1.41f, 1.470f, 0.050f}};      // 一根天生弯头的树干：长、高、半径
		for (int leg = 0; leg < 2; leg++) {
			const float z = leg ? -0.42f : 0.42f; float t = 10.0f * leg;
			for (int i = 0; i < 6; i++) {
				const float lift = leg ? 1.045f : 1.0f, a0 = i > 3 ? 0.025f * (leg ? 1.0f : -1.0f) * (i - 3) : 0.0f, a1 = i > 2 ? 0.025f * (leg ? 1.0f : -1.0f) * (i - 2) : 0.0f;
				v3 a = V(PT[i][0], PT[i][1] * (i > 3 ? lift : 1.0f), z + a0), b = V(PT[i + 1][0] + (leg && i == 5 ? 0.05f : 0.0f), PT[i + 1][1] * (i > 2 ? lift : 1.0f), z + a1);
				a = sunk(a); b = sunk(b); const v3 w = norm(b - a); const float l = len(b - a);
				if (i > 0) a = a - w * 0.045f; if (i < 5) b = b + w * 0.045f;
				o.push_back({a, b, PT[i][2], PT[i + 1][2], 0.0f, t - (i > 0 ? 0.045f : 0.0f), i == 5 && leg ? 1 : 0, 91 + 7 * leg, true, V(0, 0, 0), i == 5 ? V(0.2f, 1.0f, 0.3f) : V(0, 0, 0), 0.0f, i ? 0.050f : 0.0f});
				t += l;
			}
		}
		auto bar = [&](float x, float y, float w, float h, float z0, float z1, float t0, int torn, int seed, bool round) { o.push_back({sunk(V(x, y, z0)), sunk(V(x, y + 0.01f * (rnd1(seed, 5) - 0.5f), z1)), w, h, 0.0f, t0, torn, seed, round, V(0, 0, 0), V(0, 0, 0), 0.006f}); };
		bar(0.905f, 0.262f, 0.050f, 0.046f, -0.62f, 0.64f, 20.0f, 0, 111, true);                      // 石头顶着的那根，圆的
		bar(0.500f, 0.236f, 0.078f, 0.034f, -0.57f, 0.585f, 22.0f, 0, 112, false);
		bar(-0.130f, 0.232f, 0.072f, 0.034f, -0.58f, 0.565f, 24.0f, 0, 113, false);
		bar(-0.960f, 0.232f, 0.080f, 0.034f, -0.56f, 0.600f, 26.0f, 0, 114, false);
		o.push_back({V(-0.655f, 0.140f, -0.93f), V(-1.035f, 0.135f, 0.66f), 0.158f, 0.148f, 0.0f, 30.0f, 0, 121, true, V(0, 0, 0), V(0, 0, 0), 0.010f});      // 垫着的滚木
		return o;
	}();
	return P;
}
// 断了的拖绳：一头还拴在前头的横档上，耷拉到地上，往前拖出去半人长，断头散开
static float rope(v3 p, tim* q) {
	static const std::vector<v3> C = []() {
		std::vector<v3> c = {sunk(V(0.905f, 0.330f, 0.52f)), sunk(V(0.965f, 0.262f, 0.535f)), sunk(V(1.02f, 0.16f, 0.60f))};
		static const float G[][2] = {{1.08f, 0.92f}, {1.24f, 1.03f}, {1.44f, 1.02f}, {1.62f, 0.93f}, {1.80f, 0.92f}, {1.95f, 1.00f}};
		for (const auto& g : G) { float y = 0.5f; for (int i = 0; i < 60; i++) { const float d = std::fmin(soil(V(g[0], y, g[1])), y); if (d < 0.001f) break; y -= d * 0.8f; } c.push_back(V(g[0], y + 0.012f, g[1])); }
		return c;
	}();
	float d = 9.0f, along = 0, t = 0; v3 o{}, w{};
	for (size_t i = 0; i + 1 < C.size(); i++) {
		const v3 ba = C[i + 1] - C[i]; const float l = len(ba), h = sat(dot(p - C[i], ba) / (l * l)); const v3 e = p - C[i] - ba * h; const float x = len(e);
		if (x < d) { d = x; t = along + h * l; o = e; w = ba * (1.0f / l); }
		along += l;
	}
	const v3 s = norm(cross(w, V(0.1f, 1, 0.2f))), v = cross(w, s); const float an = std::atan2(dot(o, v), dot(o, s)), loose = step01(along - 0.12f, along, t);
	d -= 0.0165f * (1.0f + 0.8f * loose); d += 0.0032f * std::fabs(std::sin(1.5f * an + t * 88.0f)) - 0.0010f + 0.010f * loose * std::fabs(gn(V(an * 1.6f, 0.5f, 3.0f), 583));
	if (q) *q = {40.0f + t, 0.012f * std::cos(an + t * 55.0f), 0.012f * std::sin(an + t * 55.0f)};
	return d;
}
static float extra(v3 p, float d, tim* q) {
	if (p.x < 0.35f || p.z < 0.2f) return d;
	tim t; const float r = rope(p, &t);
	if (r < d) { if (q) *q = t; return r; }
	return d;
}
static float damp_at(v3 p, const tim&) { return std::fmax(step01(0.40f, 0.02f, p.y + 0.06f * gn(p * 4.0f, 41)), 0.38f); }
#include "timber.hpp"
static float woodwork(v3 p) {
	tim q; float d; which(p, &q, &d);
	if (d > 0.05f || q.t > 39.0f) return d;
	return cracks(d + 0.0055f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 0.46f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.62f, 0.012f, 0.014f, 371}, {0.95f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
