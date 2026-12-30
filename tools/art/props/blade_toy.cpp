// 小木刀：照着大人那把环首刀削的，一尺来长。刃口削到一半停了手，前半截还是厚坯子，留着一刀一刀的削痕。把上缠了布条，环里穿一圈细绳，挂在腰上磨得发亮。
#include "core.hpp"
static const box BOX{V(-0.232f, -0.010f, -0.052f), V(0.205f, 0.040f, 0.052f)};
static const float CELL = 0.0015f, LOW = 0.0005f;
#include "goods.hpp"

static const float YC = 0.0095f, STOP = 0.052f;                         // 躺着的时候刀身正中多高；刃削到哪儿停的
static float bowed(float x) { return 0.0022f * sqr(x / 0.18f); }        // 木头干了翘了一点
// 一刀一刀削出来的面：每刀是一片往里兜的长瓦，削在棱上。返回最深那刀外头多远（正的就削掉）
static float whittle(float x, float y, float z, float th, float half, float x0, float x1, int n, float deep, float scoop, int seed) {
	float m = -1e9f;
	for (int i = 0; i < n; i++) {
		int k = seed + i * 7; float at = mix(x0, x1, (i + 0.15f + 0.7f * rnd1(k, 751)) / n), side = i & 1 ? 1.0f : -1.0f, back = rnd1(k, 752) < 0.42f ? -1.0f : 1.0f, th_ = (0.30f + 0.75f * rnd1(k, 753)) * (rnd1(k, 754) < 0.22f ? 1.45f : 1.0f);
		float ny = side * std::sin(th_), nz = back * std::cos(th_), cutin = deep * (0.35f + 0.95f * rnd1(k, 755)), u = x - at;
		m = std::fmax(m, ny * y + nz * z - (th * std::fabs(ny) + half * std::fabs(nz) - cutin + scoop * u * u * (u > 0 ? 1.7f : 0.7f)));      // 进刀缓，收刀陡
	}
	return m;
}
static hit blade(v3 p) {
	hit h; h.id = 5; h.t = p.x; h.a = p.z; h.b = p.y - YC; h.L = 0.19f; h.W = 0.50f; h.tone = 1.30f; h.deep = 0.20f;      // W 写大：裂口、节子都落到料外头去，细木料挑的是没毛病的
	float x = p.x, y = p.y - YC - bowed(x), z = p.z;                     // z 朝前是刃
	float done = step01(STOP + 0.009f, STOP - 0.012f, x + 0.30f * z), half = mix(0.0190f, 0.0150f, done);
	float v = sat((z + half) / (2.0f * half)), th = mix(0.0074f, mix(0.0064f, 0.0015f, std::pow(v, 1.25f)), done);                                        // 削好的那截：背厚刃薄
	float tip = (x - 0.182f + 0.62f * std::fmax(0.0f, z + 0.013f)) * 0.85f, d = smax(smax(std::fabs(y) - th, std::fabs(z) - half, 0.0010f), tip, 0.0010f);
	if (done < 0.99f) d = smax(d, std::fmax(whittle(x, y, z, th, half, STOP + 0.010f, 0.185f, 16, 0.0050f, 2.0f, 300), whittle(x, y, z, th, half, STOP + 0.004f, 0.184f, 30, 0.0040f, 6.5f, 1300)) - 0.02f * done, 0.0002f);
	if (done > 0.01f) d = smax(d, (whittle(x, y, z, th, half, -0.030f, STOP - 0.004f, 11, 0.0011f, 0.22f, 700) - 0.02f * (1.0f - done)) * 0.95f, 0.0005f);
	h.d = d * 0.90f; h.worn = 0.70f * done; return h;
}
static hit grip(v3 p) {
	hit h; h.id = 5; h.t = p.x; h.a = p.z; h.b = p.y - YC; h.L = 0.19f; h.W = 0.50f; h.tone = 1.30f; h.deep = 0.20f; h.worn = 0.8f;
	float x = p.x, y = p.y - YC - bowed(x), z = p.z; h.d = smax(std::sqrt(sqr(y / 0.0076f) + sqr(z / 0.0118f)) * 0.0076f - 0.0076f, std::fabs(x + 0.090f) - 0.058f, 0.002f);
	float g = std::fabs(x + 0.0330f) - 0.0065f; h.d = smin(h.d, smax(std::sqrt(sqr(y / 0.0088f) + sqr(z / 0.0205f)) * 0.0088f - 0.0088f, g, 0.0022f), 0.0015f);       // 护手：就一圈凸起
	float r = std::sqrt(sqr(x + 0.1660f) + sqr(z * 0.92f)); h.d = smin(h.d, std::sqrt(sqr(r - 0.0170f) + sqr(y * 1.05f)) - 0.0060f - 0.0006f * gn(V(x * 60.0f, 0.5f, z * 60.0f), 734), 0.004f);      // 环
	return h;
}
// 把上缠的布条：斜着一道压一道，末了塞进去，留个头
static hit rag(v3 p) {
	hit h; h.mat = CLOTH; h.id = 11; h.tone = 0.72f; float x = p.x, y = p.y - YC - bowed(x), z = p.z, al = std::atan2(y / 0.0076f, z / 0.0118f), r = std::sqrt(sqr(y / 0.0076f) + sqr(z / 0.0118f)) * 0.0092f;
	float k = (x + 0.146f) / 0.0170f + al / 6.2831853f, f = k - std::floor(k), lift = 0.0092f + 0.0012f + 0.0017f * f + 0.0004f * gn(V(al * 2.0f, k, 0.5f), 735); h.t = k * 0.05f + 0.01f * al; h.a = f * 0.017f; h.b = r;
	h.d = smax((r - lift) * 0.80f, std::fabs(x + 0.0920f) - 0.0480f - 0.0010f * gn(V(al * 3.0f, x > -0.09f ? 1.5f : 4.5f, 0), 736), 0.0010f); return h;
}
// 布条的头：没塞紧，扁扁一截搭下来，边上抽了丝
static const strand TAIL = lay({V(-0.0620f, YC + 0.0030f, 0.0010f), V(-0.0560f, YC + 0.0082f, 0.0065f), V(-0.0500f, YC + 0.0070f, 0.0150f), V(-0.0460f, YC - 0.0010f, 0.0215f), V(-0.0425f, 0.0036f, 0.0275f), V(-0.0350f, 0.0024f, 0.0370f)}, 0.0030f, 12);
static hit tail(v3 p) {
	hit h; h.mat = CLOTH; h.id = 12; h.tone = 0.72f; h.deep = 0.35f; float far = std::sqrt(off_box(p, TAIL.lo, TAIL.hi)); if (far > 0.03f) { h.d = far - 0.012f; return h; }
	float best = 1e9f, tt = 0; size_t at = 0; for (size_t i = 0; i + 1 < TAIL.q.size(); i++) { v3 ba = TAIL.q[i + 1] - TAIL.q[i], pa = p - TAIL.q[i]; float t = sat(dot(pa, ba) / dot(ba, ba)); v3 g = pa - ba * t; float d = dot(g, g); if (d < best) { best = d; at = i; tt = t; } }
	v3 dir = norm(TAIL.q[at + 1] - TAIL.q[at]), e = p - mix(TAIL.q[at], TAIL.q[at + 1], tt); float s = mix(TAIL.s[at], TAIL.s[at + 1], tt), u = s / TAIL.s.back(); v3 wide = norm(V(1.0f, 0.12f, -0.30f) - dir * dot(V(1.0f, 0.12f, -0.30f), dir)), up = cross(dir, wide);
	h.t = s; h.a = dot(e, wide); h.b = dot(e, up); float w = 0.0078f - 0.0012f * u + 0.0009f * gn(V(s * 120.0f, h.a > 0 ? 1.5f : 5.5f, 0), 757), th = 0.0018f, end = std::fmax(dot(e, dir), 0.0f);
	h.d = smax(smax(std::fabs(h.b - 0.10f * h.a * u) - th, std::fabs(h.a) - w, 0.0007f), end - 0.0012f * gn(V(h.a * 600.0f, 0.5f, 0), 758), 0.0007f) * 0.9f; return h;
}
static const strand CORD = lay({V(-0.1830f, 0.0020f, -0.004f), V(-0.1900f, 0.0060f, 0.001f), V(-0.1840f, 0.0170f, 0.004f), V(-0.1760f, 0.0185f, 0.002f), V(-0.1700f, 0.0100f, -0.001f), V(-0.1740f, 0.0022f, -0.003f)}, 0.0024f, 21, 0.75f, 0, true);
static const strand HANG = lay({V(-0.1880f, 0.0070f, 0.002f), V(-0.1990f, 0.0060f, 0.014f), V(-0.2160f, 0.0032f, 0.018f), V(-0.2210f, 0.0030f, -0.002f), V(-0.2080f, 0.0030f, -0.020f), V(-0.1920f, 0.0040f, -0.012f)}, 0.0024f, 22, 0.75f, 0, true);
static void build(v3 p, hit& h) {
	if (p.x > -0.045f) { hit b = blade(p); cut(b, p.x + 0.0330f, 0.001f); put(h, b); } put(h, grip(p)); put(h, rag(p));
	put(h, tail(p)); put(h, rope(p, CORD)); put(h, rope(p, HANG));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat == CLOTH) { c.alb = c.alb * mix(1.0f, 0.62f, step01(-0.1f, 0.4f, gn(p * 70.0f, 741))); return; }
	if (q.mat != WOOD) return;
	float done = step01(STOP + 0.010f, STOP - 0.014f, p.x); c.alb = c.alb * mix(1.25f, 0.92f, done); c.rough = mix(0.86f, 0.56f, done * 0.8f);            // 没削完的那截是白茬；削好的让手摸黄了
	float line = std::fabs(p.z + 0.0090f - 0.0030f * std::sin(p.x * 14.0f)); c.alb = c.alb * mix(1.0f, 0.45f, step01(0.0010f, 0.0004f, line) * (1.0f - done) * step01(0.2f, 0.6f, n.y) * step01(-0.3f, 0.1f, gn(V(p.x * 60.0f, 0.5f, 0), 742)));      // 画好的线，还没削到
}
#include "goods_end.hpp"
