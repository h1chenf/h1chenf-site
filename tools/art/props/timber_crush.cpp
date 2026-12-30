// 石头砸断的板：一块方墩墩的石头从坡上滚下来，正砸在一摞长板当中。板全断在石头底下，断茬压进泥里，两头翘起来：右边三块长的，翘得一块比一块高；左边只剩两截短的，一截劈成两股。
// 影子：靠左一块歪着的石头，右边扇子一样翘出去三根长短不齐的板。左右别翘得一样高（像翅膀），也别只翘一根（像跷跷板）。
#include "core.hpp"
static const box BOX = {{-1.36f, -0.14f, -0.74f}, {1.66f, 1.06f, 0.82f}};
#include "erode.hpp"

static const float PITH[2] = {0.0f, 0.0f};
static const float RINGW = 0.016f, RELIEF = 0.0050f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);
// 每块板的 t 从 4*i 数起，t = 0 是断在石头底下的那头
static const knot KNOT[] = {{0.70f, 88.0f, 0.024f}, {4.52f, 94.0f, 0.021f}, {8.86f, 84.0f, 0.026f}, {12.36f, 90.0f, 0.019f}, {16.30f, 92.0f, 0.018f}};
static const split SPLIT[] = {
	{ -20.0f, 0.10f, 0.92f, 0.0070f, 0.042f, 1}, {152.0f, 0.66f, 1.40f, 0.0060f, 0.040f, 2}, {24.0f, 3.96f, 4.80f, 0.0072f, 0.044f, 3}, {-150.0f, 4.40f, 5.10f, 0.0055f, 0.036f, 4},
	{ -34.0f, 7.95f, 8.80f, 0.0065f, 0.042f, 5}, {150.0f, 8.50f, 9.30f, 0.0060f, 0.038f, 6}, {-28.0f, 12.00f, 12.60f, 0.0065f, 0.040f, 7}, {146.0f, 16.00f, 16.50f, 0.0060f, 0.036f, 8},
};
#include "timber.hpp"

// 板：断头在哪、朝哪边去（水平转多少、翘多少、绕自己拧多少）、多长、半宽、半厚；外头那端什么样（0 锯平，1 撕成长茬，2 烂成月牙，3 劈成两股）；往下弯多少（自己的分量压的）
struct plank { v3 at; float yaw, up, roll, len, half, h; int end; float sag, cup, pa, pb; };
static const plank PL[] = {
	{{ 0.060f, 0.060f, -0.100f},  0.12f, 0.500f,  0.30f, 1.440f, 0.118f, 0.0220f, 0,  0.050f,  0.010f, -0.120f,  0.030f},
	{{-0.040f, 0.050f,  0.140f}, -0.10f, 0.260f, -0.16f, 1.520f, 0.132f, 0.0240f, 2,  0.070f, -0.012f,  0.090f, -0.050f},
	{{ 0.000f, 0.040f,  0.380f}, -0.34f, 0.075f,  0.10f, 1.180f, 0.104f, 0.0210f, 1,  0.020f,  0.010f, -0.070f,  0.060f},
	{{-0.300f, 0.055f,  0.260f},  2.86f, 0.190f,  0.26f, 1.000f, 0.120f, 0.0230f, 3,  0.010f, -0.010f,  0.110f,  0.020f},
	{{-0.300f, 0.060f, -0.200f},  3.36f, 0.440f, -0.30f, 0.900f, 0.110f, 0.0220f, 1,  0.000f,  0.008f, -0.100f, -0.030f},
};
static const int NP = 5;
static v3 T_[NP], N_[NP], S_[NP];                                                       // 顺着板、板面朝上、横着
static void setup() {
	for (int i = 0; i < NP; i++) {
		const plank& k = PL[i];
		v3 t = V(std::cos(k.up) * std::cos(k.yaw), std::sin(k.up), std::cos(k.up) * std::sin(k.yaw)), s = norm(cross(t, V(0, 1, 0))), n = cross(s, t);
		float c = std::cos(k.roll), r = std::sin(k.roll);
		T_[i] = t; N_[i] = n * c + s * r; S_[i] = s * c - n * r;
	}
}
static float plank_d(v3 p, int i, tim* at) {
	const plank& k = PL[i];
	v3 e = p - k.at;
	float t = dot(e, T_[i]), w = dot(e, N_[i]), v = dot(e, S_[i]), s = sat(t / k.len);
	w += k.sag * s * s + 0.010f * std::sin(t * 3.1f + i) * s - k.cup * (sqr(v / k.half) - 0.4f); v += 0.022f * std::sin(t * 1.4f + i * 2.0f) * s;
	*at = {t + 4.0f * i, w + k.pa, v + k.pb};
	float out = std::fmax(std::fmax(std::fabs(v) - k.half, std::fabs(w) - k.h), std::fmax(t - k.len, -t - 0.35f));
	if (out > 0.10f) return 0.07f + 0.6f * (out - 0.07f);
	float tt = t + 4.0f * i, h = k.h * (1.0f + 0.07f * gn(V(tt * 2.3f, v * 4.0f, 0.5f), 3)), wide = k.half * (1.0f + 0.03f * gn(V(tt * 2.2f, 0.5f, 0.5f), 1)) + 0.005f * gn(V(tt * 5.0f, v > 0 ? 3.5f : 7.5f, w * 9.0f), 2);
	float d = smax(std::fabs(v) - wide, std::fabs(w) - h, 0.006f);
	d += 0.0050f * chips(V(tt * 0.45f, v, w), 0.085f, 4) + 0.0060f * gullies({tt, w, v});
	d = cracks(d, {tt, w, v});
	float o = t - k.len;
	if (k.end == 0) o += -0.10f * v - 0.004f * gn(V(v * 14.0f, w * 14.0f, i + 0.5f), 5);
	else if (k.end == 1) o = (o + 0.14f + 0.7f * std::fabs(v) - spikes(w * 1.4f, v, 0.050f, 0.30f, 6 + i) - 0.4f * spikes(w * 1.4f, v, 0.018f, 0.12f, 16 + i)) * 0.34f;
	else if (k.end == 2) o = (o + 0.24f * std::sqrt(sat(1.0f - sqr((v + 0.02f) / 0.125f))) + 0.030f * gn(V(v * 16.0f, w * 10.0f, 0.5f), 8) + 0.020f * facets(V(t, w, v), 0.035f, 9)) * 0.55f;
	else {                                                                               // 劈成两股：里头一道口子往根上走，一股短一截
		float fork = (0.020f + 0.055f * s) * step01(0.30f, 0.45f, s) - std::fabs(v - 0.018f - 0.03f * gn(V(t * 5.0f, 0.5f, 0.5f), 10));
		d = smax(d, fork * 0.8f, 0.003f);
		o = (o + (v > 0.018f ? 0.05f : 0.21f) - spikes(w * 1.4f, v, 0.036f, 0.16f, 11)) * 0.40f;
	}
	d = smax(d, o, 0.003f);
	// 断在石头底下的那头：长茬，扎进泥里
	return smax(d, (-t - 0.02f - spikes(w * 1.4f, v, 0.034f, 0.22f, 21 + i) - 0.4f * spikes(w * 1.4f, v, 0.012f, 0.09f, 31 + i)) * 0.36f, 0.003f);
}
// 石头：从坡上翻下来，一头栽在板上，整块往右歪着，右下角扎进泥里，左边底下离了地，压断的板头就塞在那道缝里；左上角磕飞了一大块。
// 别让它四平八稳坐着：底平顶平、四角都在，就是一只箱子，看不出是砸下来的
static const v3 REST = {-0.150f, 0.335f, 0.050f};
static inline v3 stone(v3 p) { return into(p - REST, 0.42f, 0.12f, -0.470f); }
static const plane P[] = {
	side(0.10f, 1.0f, 0.06f, 0.300f), side(-0.06f, -1.0f, 0.10f, 0.330f), side(1.0f, 0.22f, 0.10f, 0.440f), side(-1.0f, 0.10f, 0.16f, 0.440f), side(0.10f, 0.16f, 1.0f, 0.330f), side(-0.12f, -0.06f, -1.0f, 0.330f),
	side(0.72f, 0.70f, 0.18f, 0.450f), side(0.60f, -0.62f, 0.50f, 0.520f), side(-0.40f, 0.62f, -0.66f, 0.460f), side(0.52f, 0.20f, 0.84f, 0.440f)};
static const v3 OFF = norm(V(-0.72f, 0.60f, 0.34f));                                        // 左上角磕飞的那一大块：断面朝哪边（世界里的方向）
static inline float chop(v3 p) { return dot(OFF, p - REST) - 0.262f + 0.055f * facets(p, 0.24f, 48) + 0.014f * facets(p, 0.08f, 49); }
static float block(v3 p) {
	v3 q = stone(p);
	if (len(q) > 0.95f) return len(q) - 0.70f;
	v3 w = q + V(gn(q * 2.6f, 41), gn(q * 2.6f, 42), gn(q * 2.6f, 43)) * 0.030f;
	float d = hull(w, P, 10, 0.012f) + 0.026f * facets(q, 0.38f, 84) + 0.0025f * chips(q, 0.110f, 45);                     // 小的一层用接着的棱面。用一格一格的，满身都是拼起来的多边形，像龟壳
	d -= 0.012f * strata(q.y + 0.10f * q.x + 1.0f, q, 0.110f, 46, 0.42f) * step01(0.27f, 0.20f, q.y);
	d = smax(d, chop(p), 0.004f);
	// 砸下来磕掉的一个角：右前下方，新茬
	return smax(d, dot(q, norm(V(0.62f, -0.40f, 0.68f))) - 0.425f + 0.030f * facets(q, 0.16f, 47), 0.006f);
}
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{ 0.420f, 0.040f, 0.560f}, {0.105f, 0.070f, 0.080f},  0.50f,  0.15f,  0.20f},
	{{-0.820f, 0.030f, 0.560f}, {0.082f, 0.050f, 0.062f}, -0.35f,  0.10f, -0.25f},
	{{ 0.700f, 0.014f, 0.640f}, {0.050f, 0.034f, 0.042f},  0.90f,  0.10f,  0.15f},
	{{-0.100f, 0.012f, 0.660f}, {0.058f, 0.032f, 0.044f},  0.20f, -0.10f,  0.15f},
};
static float bits(v3 p) {
	float d = 9;
	for (int i = 0; i < 4; i++) {
		if (len(p - L[i].at) > 0.30f) { d = std::fmin(d, len(p - L[i].at) - 0.16f); continue; }
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.006f);
		if (h < 0.10f) h += 0.30f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 75 + i) + 0.06f * L[i].r.y * facets(g, L[i].r.x * 0.4f, 85 + i);
		d = std::fmin(d, h);
	}
	return d;
}
static inline float rocks(v3 p) { return std::fmin(block(p), bits(p)); }
struct place { v3 p; tim q; int k; float d; };
static const place& where(v3 p) {
	static thread_local place o{{1e9f, 0, 0}, {0, 0, 0}, 0, 0};
	if (o.p.x == p.x && o.p.y == p.y && o.p.z == p.z) return o;
	o.p = p; o.d = 9; tim q;
	for (int i = 0; i < NP; i++) { float d = plank_d(p, i, &q); if (d < o.d) { o.d = d; o.k = i; o.q = q; } }
	return o;
}
static tim frame(v3 p) { return where(p).q; }
// 泥：石头砸下来，四周挤起来一圈，朝镜头这边高些；板的断头都埋在里头
static float mud_y(v3 p) {
	auto hill = [&](float x, float z, float rx, float rz) { float a = (p.x - x) / rx, b = (p.z - z) / rz; return std::exp(-a * a - b * b); };
	float y = 0.125f * hill(-0.240f, 0.100f, 0.460f, 0.340f) + 0.050f * hill(0.250f, 0.260f, 0.300f, 0.220f) + 0.050f * hill(-0.640f, 0.240f, 0.260f, 0.200f);
	// 右前头拱起来的泥：裂成几块往外翻着，顶是平的、有棱。圆圆一个小包又裂着缝，看着像个蛋
	float k = hill(0.300f, 0.300f, 0.250f, 0.190f);
	if (k > 0.03f) { y += step01(0.10f, 0.45f, k) * (0.040f + 0.085f * facets(V(p.x + 0.4f * p.z, 0.3f, p.z), 0.170f, 196) + 0.022f * facets(V(p.x, 0.8f, p.z), 0.060f, 197)); }
	y *= 1.0f + 0.50f * gn(p * V(3.0f, 0, 3.0f), 191);
	float r = len(V((p.x + 0.06f) * 0.78f, 0, (p.z - 0.06f) * 1.22f)) + 0.12f * gn(p * V(2.2f, 0, 2.2f), 192);
	y += 0.014f * gn(p * V(7.0f, 0, 7.0f), 193) + 0.006f * gn(p * V(19.0f, 0, 19.0f), 194);
	return y - 0.012f - 0.11f * step01(0.52f, 0.80f, r);
}
static inline float mud_d(v3 p) { return (p.y - mud_y(p)) * 0.76f; }
static float ground_d(v3 p) { return smin(rocks(p), mud_d(p), 0.014f); }
static float base(v3 p) { return std::fmin(where(p).d, ground_d(p)); }
static bool is_wood(v3 p) { return where(p).d < ground_d(p); }
static bool is_mud(v3 p) { return p.y < 0.30f && mud_d(p) < rocks(p); }
static float damp_at(v3 p, const tim& q) {
	float low = step01(0.20f, 0.02f, p.y - std::fmax(mud_y(p), 0.0f) + 0.05f * gn(p * 5.0f, 81));
	return std::fmax(0.66f * low, where(p).k == 1 ? 0.85f * step01(5.12f, 5.34f, q.t) : 0.0f);
}
static float raw(v3 p, const tim& q) { int k = where(p).k; float t = q.t - 4.0f * k; return 0.45f * std::fmax(step01(0.10f, -0.02f, t), (k == 2 || k == 4) ? step01(PL[k].len - 0.30f, PL[k].len - 0.12f, t) : 0.0f); }
static v3 along(v3 p) { return T_[where(p).k]; }
extern "C" void ready() { setup(); }
static inline float hurt(v3 p) {                                                             // 新磕的那两面
	return std::fmax(step01(0.030f, 0.010f, std::fabs(dot(stone(p), norm(V(0.62f, -0.40f, 0.68f))) - 0.425f)), step01(0.030f, 0.012f, std::fabs(chop(p)))) * step01(0.05f, 0.02f, block(p));
}
// 雨沟：就四道，宽窄深浅都不一样，都在朝光的那面（右边、右上），顺着坡往右下走。十几道一样宽的就成了瓦
struct lane { float z, w, deep; };
static const lane LANE[] = {{0.190f, 0.034f, 0.55f}, {0.060f, 0.062f, 1.00f}, {-0.105f, 0.026f, 0.35f}, {-0.215f, 0.046f, 0.80f}};
static int NOW = 0;                                                                          // 正在冲哪一道
static float lanes(v3 p, v3 n) {
	if (block(p) > 0.030f) return 0.0f;
	const lane& k = LANE[NOW]; float z = p.z + 0.030f * gn(V(p.x * 3.0f, p.y * 3.0f, 0.5f + NOW), 35);
	return k.deep * step01(1.15f * k.w, 0.55f * k.w, std::fabs(z - k.z - 0.10f * (p.x + 0.1f))) * step01(0.05f, 0.35f, n.x + 0.45f * n.y) * (1.0f - hurt(p)) * step01(0.10f, 0.22f, p.y);
}
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0040f, base, 2.5f);
	knock(G, 200, 0.006f, 0.020f, 12, [](v3 p, v3 n) { return is_wood(p) ? step01(-0.06f, 0.05f, p.y) * (n.y > -0.4f ? 1.0f : 0.4f) : 0.0f; }, false, 1.0f, along);
	knock(G, 190, 0.010f, 0.050f, 13, [](v3 p, v3 n) { return !is_wood(p) && rocks(p) < 0.012f && p.y > 0.0f && n.y > -0.6f ? 1.0f : 0.0f; });
	for (int k = 0; k < 8; k++) {                                                             // 一道一道冲，一道就是一条沟；每道分两回，冲一回把死窝填平一回，不然顶上磨出一个黑窝，像只眼睛
		NOW = k % 4;
		erode(G, 24000, 240, 0.00022f, LANE[NOW].w * 0.85f, 0.50f, 0.60f, 33 + k * 7, [](v3 p, v3 n) { return is_wood(p) ? 0.0f : lanes(p, n); });
		no_pans(G, 0.003f, 0.30f, is_wood);
	}
	redistance(G, 4);
	erode(G, 60000, 160, 0.00002f, 0.012f, 0.14f, 0.45f, 31, [](v3 p, v3 n) { return !is_wood(p) && block(p) < 0.020f ? (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - hurt(p)) : 0.0f; });
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	keep_big(G, 0.008f);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { v3 q = stone(p); return bits(p) < block(p) ? 1.7f + p.y * 0.4f : 1.0f + q.y + 0.10f * q.x; }
static float fresh(v3 p) { return bits(p) < block(p) ? 0.35f : 0.80f * hurt(p); }
static const crack CRACK[] = {{norm(V(0.86f, 0.10f, 0.50f)), 0.020f, 0.060f, 0.45f, 141}};
static const seam SEAM[] = {{9.0f, 0.012f, 0.013f, 171}};                                 // 不要缝合线：横在正面像一排牙
static const float LOW = 0.100f;
#define FOOT(p) ((p).y - mud_y(p))
static const inkline INK[] = {{1, -0.360f, 0.026f, 0.700f, 0.300f, 1}, {1, -0.140f, 0.012f, 0.740f, 0.260f, 2}};
static float crown(v3 p) { return bits(p) < block(p) ? 0.2f : 0.55f * step01(0.10f, 0.24f, stone(p).y); }
static float sore(v3 p) { return 0.40f; }
static const float FILM = 0.6f;
static const float PITS = 0.60f;
#define DENT 0.25f
#define WETROUGH 0.55f
#define DRYCUT 0.8f
#define MUD_WET 0.22f
#define MUD_SLICK 0.62f
#define OWN_SKIN
#include "limestone.hpp"
#include "mud.hpp"
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	return is_wood(p) ? wood_skin(p, d) : is_mud(p) ? mud_skin(p, d) : rock_skin(p);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { return is_wood(p) ? wood_paint(p, n, flow, cave, edge) : is_mud(p) ? mud_paint(p, n, flow, cave, edge) : rock_paint(p, n, flow, ao, cave, edge); }
#include "kernels.hpp"
