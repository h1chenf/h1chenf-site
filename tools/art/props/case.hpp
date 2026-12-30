// 箱子的零件：一面几块板拼的墙、整只板箱、皮蒙的面、贴在缝上的封条、梯背椅子。每家的行李拿这些零件自己拼，尺寸、板缝、盖子、伤都另写。
// 包这一份之前先 #define OWNED。料号：OWN 里 id 50 到 59 是封条（粗布条，拿浆糊贴的），60 到 69 是蒙箱子的皮。
#pragma once
#include "goods.hpp"
#include "rods.hpp"
#include "wisp.hpp"

static const float Q = 1.5707963f;
struct seat { v3 c; float yaw, pitch, roll; };
static inline v3 in_(v3 p, const seat& s) { return into(p - s.c, s.yaw, s.pitch, s.roll); }
static v3 out_(v3 l, const seat& s) {                                    // 反过来：它自己坐标里的一点在世界里的哪儿
	float c = std::cos(s.roll), n = std::sin(s.roll); v3 a = V(c * l.x - n * l.y, n * l.x + c * l.y, l.z);
	c = std::cos(s.pitch); n = std::sin(s.pitch); a = V(a.x, c * a.y - n * a.z, n * a.y + c * a.z); return roty(a, -s.yaw) + s.c;
}

// 一面墙：n 块板，up = 板子竖着。m 是这一面自己的坐标：x 横、y 竖、z 朝外，板面在 0。宽窄各不一样，板缝错落
static void wall(hit& h, v3 m, float hw, float hh, int n, bool up, int id, float th, float deep = 0.5f, float tone = 1.0f, float round = 0.005f) {
	const float across = up ? hw : hh, along = up ? hh : hw; float sum = 0; for (int i = 0; i < n; i++) sum += 0.75f + 0.5f * rnd1(id + i, 851);
	float at = -across;
	for (int i = 0; i < n; i++) {
		const float w = across * (0.75f + 0.5f * rnd1(id + i, 851)) / sum, c = at + w; at += 2 * w;
		hit k = board(m, {V(up ? c : 0.0f, up ? 0.0f : c, -th - 0.0012f * rnd1(id + i, 852)), V(along - 0.0015f * rnd1(id + i, 853), w - 0.0007f, th), 0, 0, (up ? Q : 0.0f) + 0.004f * (rnd1(id + i, 854) - 0.5f), id + i, false, round});
		k.deep = deep; k.tone *= tone; put(h, k);
	}
}
struct crate { v3 r; float th; int nf, ns, nt; bool uf, us, ut; int id; float deep, tone; };          // 半长半高半厚、板厚的一半；前后、左右、上下各几块板、竖不竖
static void crated(hit& h, v3 l, const crate& k) {
	const float in = 2.0f * k.th - 0.001f;
	wall(h, l.z > 0 ? V(l.x, l.y, l.z - k.r.z) : V(-l.x, l.y, -l.z - k.r.z), k.r.x, k.r.y, k.nf, k.uf, k.id + (l.z > 0 ? 0 : 6), k.th, k.deep, k.tone);
	wall(h, l.x > 0 ? V(-l.z, l.y, l.x - k.r.x) : V(l.z, l.y, -l.x - k.r.x), k.r.z - in, k.r.y, k.ns, k.us, k.id + (l.x > 0 ? 12 : 18), k.th, k.deep, k.tone);
	wall(h, l.y > 0 ? V(l.x, -l.z, l.y - k.r.y) : V(l.x, l.z, -l.y - k.r.y), k.r.x - in, k.r.z - in, k.nt, k.ut, k.id + (l.y > 0 ? 24 : 30), k.th, k.deep, k.tone);
	hit c; c.id = k.id + 36; c.tone = 0.25f; c.d = brick(l, k.r - V(in, in, in), 0.002f); c.t = l.x; c.a = l.y; c.b = l.z; put(h, c);
}
static inline hit own(float d, float t, float a, float b, int id, float tone = 1.0f) { hit h; h.mat = OWN; h.d = d; h.t = t; h.a = a; h.b = b; h.id = id; h.tone = tone; return h; }

// 封条：贴在面上的一条粗布，m 的 z 朝外、面在 0。c 正中、ang 怎么斜、half 半长、w 半宽；peel = 那一头翘起来多少（正的是右头）
static hit seal(v3 m, float cx, float cy, float ang, float half, float w, int id, float peel = 0.0f) {
	const float x = m.x - cx, y = m.y - cy, c = std::cos(ang), s = std::sin(ang), u = c * x + s * y, v = -s * x + c * y;
	float lift = peel == 0 ? 0.0f : 0.030f * std::fabs(peel) * sqr(step01(half * 0.62f, half * 1.05f, peel > 0 ? u : -u));
	float ragged = 0.0040f * gn(V(v * 120.0f, id, 0.5f), 861) + 0.0015f * gn(V(v * 400.0f, id, 0.5f), 862), e = std::fmax(std::fabs(v) - w - 0.0009f * gn(V(u * 70.0f, id, v > 0), 863), std::fabs(u) - half - ragged);
	return own(smax(std::fabs(m.z - 0.0006f - lift) - 0.0011f, e, 0.0008f), u, v, e, id);
}
// 剪出来的铁片：两头尖、当中鼓，像针眼
static outline eye(float w, float top, float bot, int n = 12) {
	outline o;
	for (int i = 0; i <= n; i++) { const float a = 3.14159265f * i / n; o.q.push_back(V(w * std::cos(a), top - w + w * std::sin(a), 0)); }
	for (int i = 1; i < n; i++) { float t = i / (float)n; o.q.push_back(V(-w * std::pow(1 - t, 0.70f), mix(top - w, bot, t), 0)); }
	o.q.push_back(V(0, bot, 0));
	for (int i = n - 1; i > 0; i--) { float t = i / (float)n; o.q.push_back(V(w * std::pow(1 - t, 0.70f), mix(top - w, bot, t), 0)); }
	return o;
}

// ---- 灯挂椅：两根后腿一直通上去，当中一块窄靠板，顶上一根横木两头挑出去；绳编的座。坐标：座面在 0，y 朝上，z 朝坐着的人前头 ----
// 椅子细，另开一件用密格子建（见 pile_tall_chairs.cpp），棍子和榫头才是整的
struct chair {
	seat at; float s, fat; int id; std::vector<limb> post; struct bar { v3 a, b; float r; int id; }; std::vector<bar> rung; v3 lo, hi;
	static float hz(float y) { return y > 0 ? -0.178f - 0.115f * y - 0.10f * y * y : -0.178f + 0.05f * y; }                    // 后腿在多高往后让多少
	chair(seat at_, float s_, float fat_, int id_) : at(at_), s(s_), fat(fat_), id(id_) {
		int n = id;
		for (float g : {-1.0f, 1.0f}) post.push_back(grow({V(g * 0.196f, 0.004f, 0.174f), V(g * 0.198f, -0.030f, 0.176f), V(g * 0.201f, -0.20f, 0.183f), V(g * 0.206f, -0.436f, 0.192f)}, {0.0160f * fat, 0.0178f * fat, 0.0172f * fat, 0.0140f * fat}, n++, 0.86f, 4));
		for (float g : {-1.0f, 1.0f}) post.push_back(grow({V(g * 0.178f, -0.436f, -0.202f), V(g * 0.173f, -0.20f, -0.187f), V(g * 0.169f, 0.0f, hz(0)), V(g * 0.164f, 0.26f, hz(0.26f)), V(g * 0.156f, 0.500f, hz(0.50f))}, {0.0140f * fat, 0.0174f * fat, 0.0178f * fat, 0.0158f * fat, 0.0132f * fat}, n++, 0.84f, 4));
		{ float z = hz(0.51f); post.push_back(grow({V(-0.258f, 0.524f, z - 0.015f), V(-0.215f, 0.514f, z - 0.007f), V(-0.150f, 0.509f, z), V(0.0f, 0.517f, z - 0.010f), V(0.150f, 0.509f, z), V(0.215f, 0.515f, z - 0.007f), V(0.260f, 0.526f, z - 0.015f)}, {0.0120f * fat, 0.0138f * fat, 0.0156f * fat, 0.0186f * fat, 0.0156f * fat, 0.0138f * fat, 0.0118f * fat}, n++, 0.92f, 5)); }      // 顶上那根横木
		rung.push_back({V(-0.203f, -0.345f, 0.188f), V(0.203f, -0.341f, 0.188f), 0.0112f * fat, n++});                                             // 脚踏的那根最低，两边高一点，后头最高
		for (float g : {-1.0f, 1.0f}) rung.push_back({V(g * 0.203f, -0.268f, 0.185f), V(g * 0.175f, -0.262f, -0.190f), 0.0100f * fat, n++});
		rung.push_back({V(-0.173f, -0.190f, -0.187f), V(0.173f, -0.186f, -0.187f), 0.0098f * fat, n++});
		lo = V(-0.29f, -0.46f, -0.33f) * s; hi = V(0.29f, 0.56f, 0.22f) * s;
	}
	v3 world(v3 q) const { return out_(q * s, at); }
	void put_in(v3 p, hit& h) const {
		v3 l = in_(p, at) * (1.0f / s), a = lo * (1.0f / s), b = hi * (1.0f / s); if (off_box(l, a, b) > sqr(0.10f)) { h.d = std::fmin(h.d, (std::sqrt(off_box(l, a, b)) - 0.02f) * s); return; }
		for (const limb& m : post) { hit t = branch(l, m, 0.0f); t.d = m.k.id == id + 4 ? smax(t.d, std::fabs(l.x) - 0.262f, 0.0030f) : smax(t.d, -0.434f - l.y, 0.0025f); t.d *= s;      // 脚是锯平的，横木两头也是
		 t.deep = 0.35f; t.L = 0.6f; t.worn = m.k.id < id + 2 ? 0.15f : m.k.id == id + 4 ? 0.25f + 0.6f * bell(l.x, 0.10f) : 0.55f * step01(0.10f, 0.35f, l.y); put(h, t); }
		for (const bar& c : rung) { hit t = stick(l, c.a, c.b, c.r, c.r, c.id, 0.88f); t.d *= s; t.deep = 0.30f; t.worn = c.id == id + 5 ? 0.85f * bell(t.t, 0.13f) : 0.1f; put(h, t); }       // 脚踏的那根，蹬光了
		if (l.y > -0.03f) {                                                // 靠板：窄窄一条，中间让背靠得往后弯
			float t = sat(l.y / 0.507f), zc = hz(l.y) - 0.016f * std::sin(3.14159f * t), w = mix(0.058f, 0.050f, t) - 0.005f * std::sin(3.14159f * t); hit k; k.id = id + 9; k.t = l.y - 0.25f; k.a = l.x; k.b = l.z - zc; k.L = 0.26f; k.W = w; k.deep = 0.35f; k.tone = 0.95f; k.worn = 0.75f * bell(l.y - 0.36f, 0.10f);
			k.d = smax(smax(std::fabs(k.b) - 0.0058f * std::sqrt(fat), std::fabs(l.x) - w, 0.0030f), std::fmax(l.y - 0.510f, -0.012f - l.y), 0.003f) * 0.93f * s; put(h, k);
		}
		// 绳编的座：四边往当中收，正反两面都看得见一道道绳
		float hx = mix(0.176f, 0.198f, sat((l.z + 0.178f) / 0.354f)) + 0.004f, zz = l.z + 0.001f; const float HZ = 0.182f; float u = std::fabs(l.x) / hx, v = std::fabs(zz) / HZ; bool side = u > v; float r = std::fmax(u, v), sag = 0.014f * (1.0f - r * r), half = 0.0100f + 0.0050f * step01(0.70f, 0.96f, r) - 0.004f * step01(0.97f, 1.0f, r);
		float d = smax(std::fabs(l.y + 0.004f + (l.y > -0.004f ? sag : sag * 0.6f)) - half, std::fmax(std::fabs(l.x) - hx, std::fabs(zz) - HZ), 0.012f); if (d * s > 0.03f) { h.d = std::fmin(h.d, d * s * 0.9f); return; }
		const float W = 0.0088f; float a_ = side ? zz : l.x, k = a_ / W, f = (k - std::floor(k + 0.5f)); hit t; t.mat = ROPE; t.id = id + 30; t.W = W * 0.5f * s; t.t = (side ? l.x : zz) * s; t.a = std::asin(clampf(f * 2.0f, -1.0f, 1.0f)) + std::floor(k + 0.5f) * 1.7f; t.L = 9; t.tone = 1.05f;
		t.d = (d - 0.0022f * std::sqrt(std::fmax(1.0f - 4.0f * f * f, 0.0f)) + 0.0011f + 0.0016f * step01(0.045f, 0.0f, std::fabs(u - v))) * s * 0.85f; put(h, t);
	}
};

// ---- 封条、皮的细处和颜色：各件的 own_in / own_tone 里叫这两个 ----
static float case_in(v3 p, const hit& q) {
	v3 g = V(q.t, q.a, q.b);
	if (q.id < 60) return 0.00035f * gn(V(q.t * 60.0f, q.a * 700.0f, q.id), 871) + 0.00035f * gn(V(q.t * 700.0f, q.a * 60.0f, q.id), 872) + 0.0012f * std::fmax(gn(V(q.t * 26.0f, q.a * 60.0f, q.id), 873), 0.0f);      // 粗布，贴得起了皱
	cell w = worley(g * 150.0f + V(q.id, 0, 0), 803); float d = 0.00035f * step01(0.16f, 0.02f, w.f2 - w.f1), crease = std::fabs(gn(V(g.x * 11.0f + 0.9f * gn(g * 9.0f, 804), g.y * 11.0f, g.z * 11.0f + q.id), 805));
	d += 0.0016f * step01(0.09f, 0.0f, crease) * step01(-0.05f, 0.25f, gn(g * 7.0f + V(q.id, 3, 0), 806)) + 0.0011f * gn(g * 26.0f + V(0, 0, q.id), 809); return d;
}
static void case_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	v3 g = V(q.t, q.a, q.b); float up = step01(0.25f, 0.85f, n.y);
	if (q.id < 60) {
		float yarn = gn(V(q.t * 60.0f, q.a * 700.0f, q.id), 871) + gn(V(q.t * 700.0f, q.a * 60.0f, q.id), 872), t = 0.640f * q.tone * (1.0f + 0.18f * yarn + 0.30f * fbm(g * 14.0f + V(q.id, 0, 0), 3, 874)) * mix(1.0f, 0.4f, cave);
		t *= mix(1.0f, 0.62f, step01(0.05f, 0.45f, gn(V(q.t * 9.0f, q.a * 22.0f, q.id + 0.5f), 875))) * mix(1.0f, 0.55f, step01(0.0016f, -0.0004f, -q.b - 0.0012f)) * mix(1.0f, 0.60f, sat(flow + wet));                             // 潮斑，边上发黑
		a = V(1.04f, 1.0f, 0.90f) * t; rough = 0.93f; damp = 0.25f + 0.4f * wet; return;
	}
	float sc = step01(0.14f, 0.44f, gn(p * V(13, 9, 13) + V(q.id, 0, 0), 801) + 0.5f * gn(p * V(60, 30, 60), 802) - 0.10f), t = 0.105f * q.tone * (1.0f + 0.34f * fbm(g * 6.0f + V(q.id, 0, 0), 3, 811) + 0.16f * gn(g * 60.0f, 812)) * mix(1.0f, 0.35f, cave);
	t *= 1.0f + 1.4f * edge + 0.9f * sc * (0.35f + 0.65f * step01(0.0f, 0.4f, edge)); a = V(1.10f, 1.0f, 0.86f) * t * mix(1.0f, 0.60f, std::fmax(up, 0.8f * sat(flow)));
	rough = mix(0.54f + 0.10f * gn(g * 30.0f, 813), 0.82f, sc); rough = mix(rough, 0.42f + 0.14f * gn(p * 24.0f, 814), up); damp = 0.10f + 0.45f * up + 0.4f * sat(flow) + 0.4f * wet;
}
// ---- 三堆行李共用的脏：路上溅的泥点、铁底下淌的锈水 ----
static void splash(v3 p, v3 n, Paint& c, float top, float much) {     // 底下密，往上稀，都是干了的
	float most = step01(top, 0.0f, p.y); if (most <= 0.0f || p.y > top * 1.6f) return;
	cell w = worley(p * V(58, 46, 58) + V(0.8f * gn(p * 30.0f, 821), 0, 0), 822); float dot_ = step01(0.36f, 0.26f, w.f1 * (1.0f + 1.6f * rnd(w.id))) * step01(1.0f - 0.72f * most, 1.02f - 0.72f * most, rnd(w.id + 17) + 0.25f * gn(p * 8.0f, 823)), film = 0.55f * step01(top * 0.42f, 0.0f, p.y + 0.05f * gn(p * 9.0f, 824));
	float m = much * std::fmax(dot_ * 0.80f, film) * step01(-0.6f, 0.0f, n.y + 0.3f); c.alb = mix(c.alb, mud_tone(p, 0.2f, 0.0f) * 1.3f, m); c.rough = mix(c.rough, 0.92f, m); c.damp = mix(c.damp, 0.18f, m);
}
static void rust(Paint& c, float dx, float dy, float len_, float wide, float much, v3 k) {      // dx 离正中多远，dy 往下多远
	if (dy < 0.0f || dy > len_ || std::fabs(dx) > wide * 3.0f) return;
	float s = much * bell(dx + 0.0025f * gn(V(k.x * 9.0f, k.y * 45.0f, k.z * 9.0f), 834), wide * (1.0f - 0.4f * dy / len_)) * step01(len_, 0.0f, dy) * sat(0.65f + gn(V(k.x * 95.0f, k.y * 4.0f, k.z * 95.0f), 826)); c.alb = mix(c.alb, V(0.105f, 0.062f, 0.038f), s); c.damp = std::fmax(c.damp, 0.3f * s);
}
