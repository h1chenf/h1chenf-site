// 枯灰岗的坡（人身后，十六米宽、六米多高、九米深）：风堆起来的一道灰岗，两边都是往里凹的，凹到顶上夹成一道刀刃一样的脊。
// 那道脊从岗顶弯弯扭扭往人跟前走下来：脊左边背光，整片是暗的；脊右边一大片斜着往右缓下去，接着背光，是整面坡上唯一亮的一片。明和暗就在这道脊上分开。
// 亮的那片上只有一道雨水冲出来的深沟，从右脚往左上裂，分出两枝，沟壁是立着的，照不进光。坡上横着几道踩出来的矮坎，坡脚躺着两块半人高的土：看得出这坡有多高。
// 脊走到最前头叫水掏掉了一块，露出一道两米来高的断脸，看得见一层一层的灰。
// 岗子两边要往里凹、脊要尖：往外鼓、顶上圆，就成了坟包（头两版都是）。沟窄、壁陡、坡面素，才是人跟前的坡；满坡是沟就成了缩小的大山（那一版放大了，是 far_c）。
// 原点在底边正中，埋 30 厘米；坡脚在 z 0，往后往上爬。
#include "core.hpp"
#define FLOOR_Y -0.30f
static const box BOX = {{-8.45f, -0.34f, -9.60f}, {8.45f, 7.10f, 1.05f}};
#include "cliff.hpp"
#include "scan.hpp"

#include "gully.hpp"
// ---- 三道脊：从岗顶往跟前弯下来的一道、往右缓下去的一道、往左陡下去的一道。每个点：横、往里、多高 ----
struct rib { int n; float p[11][3]; };
static const rib RIB[] = {
	{7, {{-2.90f, 7.70f, 6.20f}, {-3.40f, 6.55f, 5.70f}, {-2.80f, 5.40f, 5.12f}, {-1.40f, 4.35f, 4.55f}, {-0.95f, 3.15f, 3.95f}, {-1.95f, 2.10f, 3.40f}, {-2.55f, 0.95f, 2.66f}}},
	{11, {{-2.90f, 7.70f, 6.20f}, {-2.10f, 7.95f, 5.70f}, {-1.15f, 8.05f, 5.42f}, {0.00f, 7.90f, 4.68f}, {1.05f, 7.75f, 4.34f}, {2.10f, 7.60f, 4.52f}, {3.05f, 7.30f, 4.00f}, {4.10f, 6.80f, 2.72f}, {5.20f, 6.25f, 1.66f}, {6.60f, 5.45f, 0.72f}, {8.10f, 4.80f, -0.04f}}},
	{9, {{-2.90f, 7.70f, 6.20f}, {-3.40f, 7.65f, 5.30f}, {-4.00f, 7.45f, 4.35f}, {-4.70f, 7.15f, 3.66f}, {-5.35f, 6.80f, 3.24f}, {-6.05f, 6.35f, 2.05f}, {-6.85f, 5.85f, 1.06f}, {-7.65f, 5.30f, 0.44f}, {-8.50f, 4.75f, 0.05f}}},
};
static std::vector<v3> spine() {                                // 把每道脊抽成一串点，顺溜地弯
	std::vector<v3> o;
	for (const rib& r : RIB) for (int i = 0; i + 1 < r.n; i++) for (int k = 0; k < 10; k++) {
		const float f = k / 10.0f, *a = r.p[i ? i - 1 : 0], *b = r.p[i], *c = r.p[i + 1], *d = r.p[i + 2 < r.n ? i + 2 : r.n - 1]; float q[3];
		for (int j = 0; j < 3; j++) q[j] = b[j] + 0.5f * f * (c[j] - a[j] + f * (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j] + f * (3 * (b[j] - c[j]) + d[j] - a[j])));
		o.push_back(V(q[0], q[2] + 0.05f * gn(V(q[0] * 2.3f, 0, q[1] * 2.3f), 31), q[1]));
	}
	return o;
}
static float drift(float x, float t) {                          // 离脊越远越缓，两边都凹；几道脊夹着的地方自己成了一个洼
	static const std::vector<v3> S = spine(); const float wx = x + 0.22f * gn(V(x * 0.45f, 0, t * 0.45f), 33), wt = t + 0.22f * gn(V(x * 0.45f, 6, t * 0.45f), 34); float y = -9;
	for (const v3& s : S) {
		const float dx = wx - s.x, dt = wt - s.z, r = std::sqrt(dx * dx + dt * dt + 0.0016f), c = dx / r, e = dt / r, l = std::fmax(-c, 0.0f), g = step01(1.6f, 3.0f, s.x) * std::fmax(c, 0.0f), k = 0.93f - 0.12f * std::fmax(c, 0.0f) + 0.19f * g + 0.92f * l - 0.05f * e, b = 0.036f - 0.007f * std::fmax(c, 0.0f) + 0.006f * g + 0.075f * l, u = std::fmin(r, 5.5f); const float far = 0.24f * step01(0.4f, 1.6f, s.x) * std::fmax(c, 0.0f) * std::fmax(r - 2.5f, 0.0f); y = std::fmax(y, s.y - k * u + b * u * u - (k - 11.0f * b) * (r - u) - far);      // far：右脚那头远了再压低一点，坡脚才是慢慢摊到地上的，不是一刀切的头
	}
	return y;
}
struct ways { float l, r; };                                    // 归哪道脊上的哪一点（沿脊走了多远）、离它多远
static ways fall(float x, float t) {
	static const std::vector<v3> S = spine(); ways w{0, 9}; float y = -99;
	for (size_t i = 0; i < S.size(); i++) { const float r = std::hypot(x - S[i].x, t - S[i].z), h = S[i].y - 0.93f * r + 0.036f * r * r; if (h > y && r < 6) { y = h; w = {0.1f * i, r}; } }
	return w;
}
static float whole_(float x, float t) {
	const float y = drift(x, t) + 0.045f * gn(V(x * 0.8f, 0, t * 0.8f), 35); return smax(mix(-0.30f, y, step01(8.55f, 7.9f, x + 0.04f * t) * step01(-8.55f, -7.9f, x) * step01(-0.75f, 1.1f, t + 0.55f * std::fmax(3.0f - std::fabs(x + 2.0f), 0.0f))), -0.14f, 0.25f) - 0.55f * std::fmax(t - 8.6f, 0.0f) - 0.35f * std::fmax(-0.3f - t, 0.0f);
}
static float whole(float x, float t) {                          // 算一回存下来，后头要问几百万回
	static const ground W = [] { ground g; g.x0 = -8.8f; g.t0 = -1.5f; g.d = 0.04f; g.nx = 441; g.nt = 286; g.h.resize((size_t)g.nx * g.nt);
		#pragma omp parallel for
		for (int j = 0; j < g.nt; j++) for (int i = 0; i < g.nx; i++) g.h[(size_t)j * g.nx + i] = whole_(g.x0 + g.d * i, g.t0 + g.d * j);
		return g; }();
	return W.at(x, t);
}
// ---- 脊走到最前头，叫水掏掉的那一块：外头往里弯进去的一道断脸，脚下堆着塌下来的灰 ----
static float bank(float x, float t) {                           // 离断脸的边多远：正的在坡里头
	const float wx = x + 0.20f * gn(V(x * 0.9f, 1, t * 0.9f), 36) + 0.07f * gn(V(x * 2.9f, 1, t * 2.9f), 37), wt = t + 0.16f * gn(V(x * 0.9f, 4, t * 0.9f), 38) + 0.05f * gn(V(x * 2.9f, 4, t * 2.9f), 39);
	return (std::hypot((wx + 3.05f) / 2.70f, (wt + 0.75f) / 2.30f) - 1.0f) * 2.4f;
}
static float cutbank(float x, float t) {
	const float y = whole(x, t), s = bank(x, t); if (s > 2.0f) return y; const float foot = -0.14f + 0.62f * step01(-1.35f, 0.10f, s + 0.35f * gn(V(x * 0.8f, 2, t * 0.8f), 40)) + 0.10f * gn(V(x * 1.3f, 2, t * 1.3f), 46) * step01(-1.2f, -0.3f, s);
	return std::fmin(y, foot + 3.4f * std::fmax(s, 0.0f));
}
// ---- 沟：就三道，深的。主干从右脚往左上，一枝往后、一枝往跟前，壁是立着的。多了、细了、匀了，人站在跟前就像巨人站在小雪山边上。每个点：横、往里、多深、半宽 ----
struct vein { int n; float p[8][4]; };
static const vein V_[] = {
	{8, {{6.35f, -0.60f, 0.02f, 0.46f}, {5.70f, 0.55f, 0.42f, 0.34f}, {5.15f, 1.55f, 0.82f, 0.27f}, {4.05f, 2.35f, 1.08f, 0.23f}, {3.30f, 3.45f, 1.08f, 0.19f}, {2.15f, 4.15f, 0.90f, 0.14f}, {1.50f, 5.25f, 0.52f, 0.08f}, {0.55f, 6.05f, 0.08f, 0.02f}}},
	{5, {{3.30f, 3.45f, 1.02f, 0.13f}, {3.70f, 4.55f, 0.78f, 0.11f}, {3.35f, 5.45f, 0.52f, 0.08f}, {3.65f, 6.25f, 0.26f, 0.05f}, {3.45f, 6.95f, 0.05f, 0.02f}}},
	{4, {{5.15f, 1.55f, 0.74f, 0.15f}, {4.05f, 1.15f, 0.54f, 0.11f}, {3.05f, 1.45f, 0.30f, 0.07f}, {2.20f, 1.10f, 0.05f, 0.02f}}},
};
static float cutdown(float x, float t, float top, float* in) {  // 沟底那一溜和两边立着的壁；in = 离沟多近
	const float wx = x + 0.17f * gn(V(x * 1.0f, 0, t * 1.0f), 41) + 0.085f * gn(V(x * 2.7f, 0, t * 2.7f), 42) + 0.03f * gn(V(x * 7.0f, 0, t * 7.0f), 47), wt = t + 0.17f * gn(V(x * 1.0f, 7, t * 1.0f), 43) + 0.085f * gn(V(x * 2.7f, 7, t * 2.7f), 44) + 0.03f * gn(V(x * 7.0f, 7, t * 7.0f), 48); float y = top; *in = 0;
	for (int j = 0; j < 3; j++) {
		const vein& v = V_[j];
		for (int i = 0; i + 1 < v.n; i++) {
			const float *a = v.p[i], *b = v.p[i + 1], dx = b[0] - a[0], dt = b[1] - a[1], q = sat(((wx - a[0]) * dx + (wt - a[1]) * dt) / (dx * dx + dt * dt)), r = std::hypot(wx - a[0] - q * dx, wt - a[1] - q * dt); if (r > 1.6f) continue;
			const float w = mix(a[3], b[3], q) * (1.0f + 0.5f * gn(V((i + q) * 3.1f, j * 5.0f, wx > a[0] ? 3.0f : 0.0f), 45)), side = std::fmax(r - w, 0.0f), deep = mix(a[2], b[2], q);
			y = std::fmin(y, whole(a[0] + q * dx, a[1] + q * dt) - deep + 5.0f * side); *in = std::fmax(*in, step01(0.9f, 0.30f, r - w));
		}
	}
	return y;
}
static float env(const char* n, float d) { const char* e = getenv(n); return e ? (float)atof(e) : d; }
static const ground& LAND() {
	static const ground g = gullied(-8.60f, 8.60f, -1.20f, 9.60f, 0.045f, (int)env("GS", 40), env("GC", 0.006f),
		[](float x, float t) { float in; return cutdown(x, t, cutbank(x, t), &in) + 0.02f * fbm(V(x * 1.4f, 0, t * 1.4f), 4, 61); },
		[](float x, float y, float t) { float in; cutdown(x, t, 9, &in); in = std::fmax(in, step01(0.05f, 0.40f, whole(x, t) - cutbank(x, t))); return soilkind{1.0f + 0.4f * gn(V(x * 0.7f, 3, t * 0.7f), 63), env("GT", 4.2f) * (1.0f + 0.35f * gn(V(x * 1.1f, y * 1.1f, t * 1.1f), 69)), mix(env("GR", 0.10f), 0.03f, in), mix(env("GN", 1.8f) + 1.6f * step01(-1.0f, -3.0f, x), env("GI", 0.45f), in)}; },
		[](float x, float t) { return t < -0.55f; });
	return g;
}
// 坡上横着踩出来的三道矮坎：一脚来宽，走几步就断，高低、长短、隔多远都不一样。每道：在多高、从哪儿到哪儿、多深
static const float STEP[3][4] = {{2.62f, 0.35f, 2.30f, 0.12f}, {1.20f, 1.90f, 3.60f, 0.14f}, {1.92f, 4.70f, 6.00f, 0.10f}};
static float tread(float x, float t) {
	static const ground W = [] { ground g; g.x0 = -0.4f; g.t0 = -0.8f; g.d = 0.035f; g.nx = 240; g.nt = 250; g.h.resize((size_t)g.nx * g.nt);
		#pragma omp parallel for schedule(dynamic, 4)
		for (int j = 0; j < g.nt; j++) for (int i = 0; i < g.nx; i++) {
			const float a = g.x0 + g.d * i, b = g.t0 + g.d * j, y = whole(a, b); float in, o = 0; cutdown(a, b, 9, &in);
			for (const auto& q : STEP) {
				const float u = y + 0.20f * gn(V(a * 0.55f, 1, b * 0.55f), 82) + 0.05f * gn(V(a * 1.9f, 1, b * 1.9f), 83) + 0.10f * (a - q[1]) - q[0]; if (u < -0.46f || u > 0.05f) continue;
				o -= q[3] * (1 - in) * step01(q[1], q[1] + 0.55f, a) * step01(q[2] + 0.2f, q[2] - 0.5f, a) * (sat((u + 0.46f) / 0.42f) - step01(-0.045f, 0.0f, u));
			}
			g.h[(size_t)j * g.nx + i] = o;
		}
		return g; }();
	return x < -0.2f || x > 7.8f || t < -0.6f || t > 7.8f ? 0 : W.at(x, t);
}
struct clod_ { float x, t, w, l, yaw, up, back, side; };       // 沟口的土块：从沟壁上掉下来，顺着沟滚出来的；断脸脚下的：从脸上掉下来的
static std::vector<clod_> strew() {
	std::vector<clod_> o;
	for (int i = 0; i < 26; i++) {
		auto R = [&](int q) { return rnd(hsh(i, q, 9, 61)); }; const float q = R(0) * R(1), x = mix(5.35f, 5.15f, q) + mix(0.80f, 0.16f, sat(q * 2.5f)) * (2 * R(2) - 1), t = mix(-0.55f, 1.2f, q), size = 0.05f + 0.15f * R(3) * R(4);
		o.push_back({x, t, size, size * (0.6f + 0.35f * R(5)), 6.28f * R(6), size * (0.5f + 0.6f * R(7)), 0.8f * (R(8) - 0.4f), 0.9f * (R(10) - 0.5f)});
	}
	for (int i = 0; i < 60 && o.size() < 58; i++) {
		auto R = [&](int q) { return rnd(hsh(i, q, 12, 61)); }; const float x = mix(-5.3f, -0.4f, R(0)), t = mix(-0.75f, 1.5f, R(1)), s = bank(x, t); if (s > -0.05f || R(2) > step01(-1.7f, -0.2f, s)) continue;
		const float size = 0.06f + 0.34f * R(3) * R(4) * R(5); o.push_back({x, t, size, size * (0.6f + 0.35f * R(6)), 6.28f * R(7), size * (0.5f + 0.6f * R(8)), 0.8f * (R(9) - 0.4f), 0.9f * (R(10) - 0.5f)});
	}
	return o;
}
static const std::vector<clod_>& CLODS() { static const std::vector<clod_> c = strew(); return c; }
static float land(float x, float t) {
	auto fan = [&](float cx, float w, float h) { const float r = std::hypot((x - cx) / w, (t + 0.30f) / 0.95f) + 0.12f * gn(V(x * 1.5f, 5, t * 1.5f), 71); return h * step01(1.0f, 0.0f, r); };     // 沟里冲出来的灰，在沟口摊成一片
	const float y = smax(LAND().at(x, t) + tread(x, t), -0.13f + fan(5.25f, 1.7f, 0.34f), 0.09f); float o = y;
	for (const clod_& c : CLODS()) {
		const float dx = x - c.x, dt = t - c.t; if (dx * dx + dt * dt > sqr(c.w + c.l)) continue; const float k = std::cos(c.yaw), s = std::sin(c.yaw), u = dx * k + dt * s, v = -dx * s + dt * k;
		const float cut = 0.86f * std::fabs(u) / c.w + 0.55f * std::fabs(v) / c.l, e = std::fmin(std::fmin(1 - std::fabs(u) / c.w, 1 - std::fabs(v) / c.l), 1.12f - cut) * std::fmin(c.w, c.l); if (e > 0) o = std::fmax(o, std::fmin(y + c.up - c.back * v + c.side * u, y - 0.03f + 3.0f * e));
	}
	return o;
}
// 坡脚两块半人高的土，从上头整块滚下来的，摔裂了：人站在旁边，坡有多高一眼就知道
static const lumpq BIG[] = { knock({{1.55f, 0.21f, 0.30f}, {0.58f, 0.50f, 0.44f}, 0.45f, 0.22f, -0.30f, 641}), knock({{2.72f, 0.02f, 0.12f}, {0.36f, 0.30f, 0.30f}, -0.70f, -0.15f, 0.26f, 643}), knock({{2.18f, -0.04f, 0.58f}, {0.17f, 0.13f, 0.15f}, 0.9f, 0.2f, 0.1f, 647}), knock({{0.92f, -0.06f, 0.52f}, {0.13f, 0.10f, 0.11f}, 0.2f, 0.1f, 0.3f, 653}) };
// 切开的脸上一层一层的灰：高低一样的地方是同一层，往右微微抬。硬的一层凸出来两三厘米，软的凹进去
static float layer(v3 p) { const float h = p.y - 0.085f * p.x + 0.05f * gn(V(p.x * 0.5f, 0, p.z * 0.5f), 421); return 0.9f * gn(V(3, h * 4.6f, 1), 423) + 0.55f * gn(V(5, h * 12.0f, 2), 424); }
static float cutface(v3 p) { return step01(0.08f, 0.30f, whole(p.x, -p.z) - p.y); }
static float base(v3 p) {
	const float t = -p.z, y = land(p.x, t); float d = (p.y - y) * 0.50f; if (std::fabs(d) < 0.30f) d -= 0.045f * cutface(p) * layer(p);
	d += 0.010f * fbm(p * 1.9f, 3, 77);
	for (const lumpq& b : BIG) if (len(p - b.at) < b.far + 0.30f) d = smin(d, lump_d(p, b) + 0.035f * chips(p, 0.30f, 43) + 0.012f * chips(p, 0.11f, 44), 0.035f);
	return smax(smax(d, std::fabs(p.x) - 8.38f, 0.05f), -9.40f - p.z, 0.05f);
}
static float fresh(v3 p) { return 0.0f; }
static const earth& MAIN() { static const earth c{coat("excavated_soil_wall", 0.42f, 1.0f, 15.0f, 0.2f, 0.5f, 1.0f, 0.5f), coat("dry_riverbed_rock", 0.40f, 1.0f, 55.0f, 0.3f, 0.1f, 0.9f, 0.5f), 0.55f, 0.88f}; return c; }
#include "dress.hpp"
extern "C" void prepare() {
	EDGE = 0.10f; SHUT = 0.06f; SLIM = 0.12f;
	quarry(BOX, {0.045f, 0.0175f, 2.4f, 420, 0.0020f, 0.080f, 2.2f}, base, [](v3 p, v3 n) { float in; cutdown(p.x, -p.z, 9, &in); return (n.y > -0.25f ? 1.0f : 0.0f) * step01(0.10f, 0.70f, p.y) * mix(mix(0.02f, 0.004f, step01(-1.4f, -0.4f, p.x)) + mix(0.07f, 0.012f, step01(-1.4f, -0.4f, p.x)) * step01(0.05f, 0.35f, gn(V(p.x * 0.45f, 0, p.z * 0.35f), 73)), 0.14f, in); });      // 坡面上不让雨啃：满坡细沟远看像毛
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("dry_riverbed_rock", 0.10f, 0.7f, 70.0f, 0.4f, 0.9f, 0.6f, 0.4f); return c; }
static const float TONE = 1.6f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
static float under(v3 p) { return 0.30f; }
static float wet_at(v3 p) { return 0.0f; }
#define OWN_SKIN
#define OWN_SOIL
#include "soil.hpp"
static float skin(v3 p) { return hide_skin(p); }
// 从脊上流下来的灰：一条一条的舌头，越往下越宽，到头是圆的。没淋着雨的干灰浅，底下潮的深。脊左边整片背光，全靠它看出坡往哪儿斜
static float tongues(v3 p) {
	const ways w = fall(p.x + 0.10f * gn(p * 1.1f, 431), -p.z + 0.10f * gn(p * 1.1f + V(7, 0, 3), 432)); float o = 0;
	for (int k = 0; k < 3; k++) {
		const float wide = k == 0 ? 0.62f : k == 1 ? 0.34f : 0.17f, a = w.l / wide + 0.35f * k + 0.18f * gn(V(w.l * 0.8f, w.r * 0.9f, k * 5.0f), 433), id = std::floor(a), x = std::fabs(a - id - 0.5f) * 2;
		auto R = [&](int q) { return rnd(hsh((int)id, k, q, 435)); }; const float from = 2.6f * R(0) * R(1), len = (1.1f + 2.9f * R(2)) * (k == 2 ? 0.7f : 1.0f), q = (w.r - from) / len; if (q < 0 || q > 1.1f || R(3) < 0.38f) continue;
		o += (R(4) < 0.30f ? -0.8f : 1.0f) * mix(0.5f, 1.0f, R(5)) * step01(0.0f, 0.18f, q) * step01(0.0f, 0.10f, 1.0f - q - 0.10f * x * x) * step01(1.0f, 0.72f, x / mix(0.55f, 1.0f, q)) * (k == 2 ? 0.6f : 1.0f);
	}
	return o;
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = soil_paint(p, n, flow, ao, cave, edge); const float f = cutface(p), l = layer(p), away = 1.0f - f, dark = step01(0.55f, -0.05f, dot(n, V(0.45f, 0.55f, -0.70f)));
	c.alb = c.alb * mix(1.0f, 0.80f, f) * (1.0f + f * clampf(1.7f * l, -0.74f, 0.85f)) * (1.0f + away * mix(0.12f, 0.42f, dark) * clampf(tongues(p), -1.0f, 1.3f)); c.damp = sat(c.damp + 0.25f * f * step01(0.0f, -0.4f, l)); return c;      // 潮的那几层深
}
#include "kernels.hpp"
#include "peek.hpp"
