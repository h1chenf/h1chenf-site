// 箱子山的配方：几百口出门带的箱子，后来的压在先来的上头，越往下压得越扁，最后成了一层一层斜着的地层。上头落灰，灰是湿的。
// 哪口在哪儿、多大、压成多扁写在 heap_某某.hpp 里（heap_lay.py 排的）；这一份管一口箱子怎么拼、怎么坏，灰落在哪儿，料子什么样。
// 用它的 .cpp：先包 core.hpp 和自己那份单子，写 BOX、CELL，再包这一份，最后写 more()：这一截另外要添的（垂下来的绳、滚出来的东西），没有就写空的。
//
// 一口箱子坏成三种：
//   整的    木板拼的箱身，盖子带一圈围板；四种样子：铁条箍的、蒙皮钉泡钉的、绳捆的、钉木档的。提环、绳提手、搭扣、包角至少露一样
//   折起来的  前脸的板从当中折断，往外拱；铁条跟着弯成弓，有的崩开
//   压扁的   只剩盖子和底板两道硬边，当中是压烂的板头、布，缩在暗里
#pragma once
#include "core.hpp"
#include "erode.hpp"

#include "heap_pre.hpp"

enum { WOOD, IRON, ROPE, CLOTH, HIDE, STUFF, ASH };
enum { BOARD, PLATE, ROD, WAD, SHEET, PACK, STUD, CAP };

struct hit { float d = 9.0f; int mat = STUFF, id = 0; float t = 0, a = 0, b = 0, L = 1, W = 1, worn = 0, tone = 1, deep = 1, ash = 0; };
static inline void put(hit& h, const hit& q) { if (q.d < h.d) h = q; }

struct part {
	uint8_t kind = BOARD, mat = WOOD; int id = 0; bool walk = false, loose = false;      // loose 悬在外头的细东西，另外扫
	v3 c{}, X{}, Y{}, Z{}, r{};                      // 正中；三个轴：X 顺着长，Y 横宽，Z 朝外；半长半宽半厚
	float round = 0.005f, tone = 1, deep = 0.6f, worn = 0, bow = 0, cup = 0, jl = 0, jr = 0, s0 = 0, L = 0, amp = 0;      // jl、jr：左头、右头断茬有多长
};
static std::vector<part> BITS;
static int ID_ = 1;
// 悬在外头的细东西（绳提手、铁环、崩开翘着的铁条）：格子照不准，会碎成渣，另外一圈一圈扫出来（lib.py 的 sweep）。一串点，n 是宽的那一向，w 半宽，t 半厚
struct wisp { std::vector<v3> p, n; std::vector<float> s; float w, t; bool torn; };
static std::vector<wisp> LOOSE;
static void hang_(const std::vector<v3>& p, v3 n, float w, float t, bool torn) {
	wisp q; q.w = w; q.t = t; q.torn = torn; float s = 0;
	for (size_t i = 0; i < p.size(); i++) { v3 k = norm(p[std::min(i + 1, p.size() - 1)] - p[i ? i - 1 : 0]); n = norm(n - k * dot(n, k)); if (i) s += len(p[i] - p[i - 1]); q.p.push_back(p[i]); q.n.push_back(n); q.s.push_back(s); }
	LOOSE.push_back(q);
}

struct frame { v3 c, X, Y, Z; };
static inline v3 at(const frame& f, v3 l) { return f.c + f.X * l.x + f.Y * l.y + f.Z * l.z; }
static inline v3 way(const frame& f, v3 l) { return f.X * l.x + f.Y * l.y + f.Z * l.z; }
static inline v3 spin(v3 v, v3 k, float a) { const float c = std::cos(a), s = std::sin(a); return v * c + cross(k, v) * s + k * (dot(k, v) * (1 - c)); }       // 绕 k 转 a
static frame turned(v3 c, float yaw, float pitch, float roll) {          // 跟 heap_lay.py 的 rot() 一样：先左右歪，再前后倒，再左右转
	const float cy = std::cos(yaw), sy = std::sin(yaw), cp = std::cos(pitch), sp = std::sin(pitch), cr = std::cos(roll), sr = std::sin(roll);
	auto go = [&](v3 v) { v = V(cr * v.x - sr * v.y, sr * v.x + cr * v.y, v.z); v = V(v.x, cp * v.y - sp * v.z, sp * v.y + cp * v.z); return V(cy * v.x + sy * v.z, v.y, -sy * v.x + cy * v.z); };
	return {c, go(V(1, 0, 0)), go(V(0, 1, 0)), go(V(0, 0, 1))};
}

// ---------------- 往里添零件 ----------------

// 一块板：正中在哪，纹朝哪边走（g），宽朝哪边（w），半长半宽半厚；都是箱子自己的坐标
static part& board(const frame& f, v3 c, v3 g, v3 w, v3 r, float tone, float deep = 0.6f) {
	part k; k.kind = BOARD; k.mat = WOOD; k.id = ID_++; k.c = at(f, c); g = norm(g); w = norm(w - g * dot(w, g)); k.X = way(f, g); k.Y = way(f, w); k.Z = cross(k.X, k.Y); k.r = r; k.tone = tone; k.deep = deep; BITS.push_back(k); return BITS.back();
}
static part& plate(const frame& f, v3 c, v3 g, v3 w, v3 r, float round = 0.0015f) { part& k = board(f, c, g, w, r, 1.0f); k.kind = PLATE; k.mat = IRON; k.round = round; return k; }
static void stud(const frame& f, v3 c, v3 n, float r, int mat = IRON) { part k; k.kind = STUD; k.mat = mat; k.id = ID_++; k.c = at(f, c); k.Z = norm(way(f, n)); k.X = norm(std::fabs(k.Z.y) < 0.8f ? cross(V(0, 1, 0), k.Z) : cross(V(1, 0, 0), k.Z)); k.Y = cross(k.Z, k.X); k.r = V(r, r, r * 0.45f); BITS.push_back(k); }
// 一条线（绳、铁环）：一串点，弯着走；点是箱子自己的坐标
static void line(const frame& f, const std::vector<v3>& q, float r, int mat, float tone = 1.0f, int sub = 5, bool taut = false, bool loose = false) {
	std::vector<v3> p; const int n = (int)q.size();
	if (taut) p = q; else {                                                  // 点隔得有远有近，按远近配弯，不然拐角上会冲过头、陷进箱子里
		std::vector<float> h(n, 1.0f); for (int i = 0; i + 1 < n; i++) h[i] = std::fmax(len(q[i + 1] - q[i]), 1e-4f);
		auto way_ = [&](int i) { return i == 0 ? (q[1] - q[0]) * (1.0f / h[0]) : i == n - 1 ? (q[n - 1] - q[n - 2]) * (1.0f / h[n - 2]) : ((q[i + 1] - q[i]) * (h[i - 1] / h[i]) + (q[i] - q[i - 1]) * (h[i] / h[i - 1])) * (1.0f / (h[i] + h[i - 1])); };
		for (int i = 0; i < n - 1; i++) { const v3 a = way_(i) * h[i], b = way_(i + 1) * h[i]; for (int j = 0; j < sub; j++) { const float t = j / (float)sub, u = t * t, w = u * t; p.push_back(q[i] * (2 * w - 3 * u + 1) + a * (w - 2 * u + t) + q[i + 1] * (3 * u - 2 * w) + b * (w - u)); } } p.push_back(q[n - 1]);
	}
	const int id = ID_++; float s = 0, L = 0; for (size_t i = 0; i + 1 < p.size(); i++) L += len(p[i + 1] - p[i]);
	if (loose) { std::vector<v3> w; for (v3 a : p) w.push_back(at(f, a)); v3 k = norm(w[1] - w[0]); hang_(w, std::fabs(k.z) < 0.7f ? V(0, 0, 1) : V(1, 0, 0), r, r, false); }
	for (size_t i = 0; i + 1 < p.size(); i++) {
		v3 a = at(f, p[i]), b = at(f, p[i + 1]); const float l = len(b - a); if (l < 1e-5f) continue;
		part k; k.kind = ROD; k.mat = mat; k.id = id; k.loose = loose; k.c = (a + b) * 0.5f; k.X = (b - a) * (1.0f / l); k.Y = norm(std::fabs(k.X.y) < 0.8f ? cross(V(0, 1, 0), k.X) : cross(V(1, 0, 0), k.X)); k.Z = cross(k.X, k.Y); k.r = V(l * 0.5f, r, r); k.tone = tone; k.s0 = s; k.L = L; s += l; BITS.push_back(k);
	}
}
// 一条带子（铁条、皮带）：在箱子的一个竖切面里走，x 固定，q 是 (z, y) 一串点；hw 半宽，th 半厚
static void band(const frame& f, float x, const std::vector<v3>& q, float hw, float th, int mat, float tone = 1.0f, float worn = 0.0f, bool walk = false, int off = 99) {      // off 从第几点往后悬着
	const int id = ID_++; float s = 0; if (off < (int)q.size()) { std::vector<v3> w; for (int i = std::max(off - 1, 0); i < (int)q.size(); i++) w.push_back(at(f, V(x, q[i].y, q[i].x))); hang_(w, f.X, hw, th, true); }
	for (size_t i = 0; i + 1 < q.size(); i++) {
		v3 a = V(x, q[i].y, q[i].x), b = V(x, q[i + 1].y, q[i + 1].x); const float l = len(b - a); if (l < 1e-5f) continue;
		part& k = plate(f, (a + b) * 0.5f, V(1, 0, 0), b - a, V(hw, l * 0.5f + th * 0.9f, th)); k.mat = mat; k.id = id; k.tone = tone; k.worn = worn; k.walk = walk; k.loose = (int)i >= off; k.s0 = s; s += l; if (dot(k.Z, k.Z) < 0.5f) BITS.pop_back();
	}
}
static void pack(const frame& f, v3 c, v3 r) { part k; k.kind = PACK; k.mat = STUFF; k.id = ID_++; k.c = at(f, c); k.X = f.X; k.Y = f.Y; k.Z = f.Z; k.r = r; BITS.push_back(k); }
// 挤出来的布：叠着压在一起的一沓，r 半宽、半厚、半深；amp 前沿拱出来多少
static void wad(const frame& f, v3 c, v3 r, float amp, float tone, float roll = 0.0f) { part k; k.kind = WAD; k.mat = CLOTH; k.id = ID_++; k.c = at(f, c); k.X = way(f, V(std::cos(roll), std::sin(roll), 0)); k.Y = way(f, V(-std::sin(roll), std::cos(roll), 0)); k.Z = f.Z; k.r = r; k.amp = amp; k.tone = tone; BITS.push_back(k); }
// 一片（皮、耷拉下来的布）：X 横，Y 往上，Z 朝外；amp 皱多深
static part& sheet(const frame& f, v3 c, v3 g, v3 w, v3 r, float amp, int mat, float tone) { part& k = board(f, c, g, w, r, tone); k.kind = SHEET; k.mat = mat; k.amp = amp; k.round = 0.004f; return k; }

// ---------------- 一口箱子怎么拼 ----------------

struct dice { int s, n = 0; float operator()() { return rnd(hsh(s, n++, 77, 901)); } float in(float a, float b) { return mix(a, b, (*this)()); } bool chance(float p) { return (*this)() < p; } };
static const v3 EX = {1, 0, 0}, EY = {0, 1, 0}, EZ = {0, 0, 1};

// 盖子朝天那面：n 块板从左到右铺（顺着 x），前头 near_ 块要不要都行；y 是顶面多高（左、右）
static void deck(const frame& f, const chest& b, dice& R, float T, float g, float reach, bool cross_, float tone) {
	const float w = b.w * 0.5f + g, d = b.d * 0.5f + g, a = std::atan2(b.h1 - b.h0, b.w); const bool walk = b.top == 1; const float worn = walk ? 0.80f : 0.0f;
	auto Y = [&](float x) { return mix(b.h0, b.h1, x / b.w + 0.5f) + b.bow * (1.0f - sqr(x / w)); };
	if (cross_) {                                                           // 板子前后铺：看得见一道一道短缝
		const int n = std::max(3, (int)std::lround(2 * w / 0.17f)); float x = -w, sum = 0; std::vector<float> u(n); for (float& v : u) sum += v = R.in(0.75f, 1.25f);
		for (int i = 0; i < n; i++) { const float q = 2 * w * u[i] / sum, xc = x + q * 0.5f; x += q; const float up = R.in(-0.004f, 0.002f); part& k = board(f, V(xc, Y(xc) - T + up, 0.5f * (d - reach) * 1.0f), EZ, V(std::cos(a), std::sin(a), 0), V(0.5f * (d + reach), q * 0.5f - 0.0012f, T), tone * R.in(0.82f, 1.15f), 0.75f); k.walk = walk; k.worn = worn; k.cup = R.in(-0.003f, 0.003f); if (!walk && R.chance(0.12f)) k.jr = R.in(0.03f, 0.10f); }
		return;
	}
	float z = d; int i = 0;
	while (z > -reach + 0.04f) {
		float q = std::min(R.in(0.13f, 0.23f), z + reach); if (z - q < -reach + 0.05f) q = z + reach;
		const float up = R.in(-0.004f, 0.002f), zc = z - q * 0.5f; z -= q;
		const bool snap = !walk && R.chance(0.16f); const float cut = R.in(-0.4f, 0.4f) * w;
		for (int s = 0; s < (snap ? 2 : 1); s++) {                                // 有的板断成两截，一截翘起来
			const float x0 = snap && s ? cut + 0.01f : -w, x1 = snap && !s ? cut - 0.01f : w, xc = 0.5f * (x0 + x1), lift = snap ? R.in(-0.03f, 0.03f) : 0.0f;
			part& k = board(f, V(xc, Y(xc) - T + up + (snap ? R.in(-0.010f, 0.004f) : 0.0f), zc), V(std::cos(a + lift), std::sin(a + lift), 0), EZ, V(0.5f * (x1 - x0), q * 0.5f - 0.0012f, T), tone * R.in(0.82f, 1.15f), 0.75f);
			k.walk = walk; k.worn = worn; k.bow = -b.bow * sqr((x1 - x0) / (2 * w)); k.cup = R.in(-0.004f, 0.002f); if (snap) (s ? k.jl : k.jr) = R.in(0.03f, 0.09f); if (dot(k.Z, f.Y) < 0) { k.bow = -k.bow; k.cup = -k.cup; }
		}
		i++;
	}
}
// 一块横板，a 到 b 两点当中（前脸上的板，点是 (y, z)）：折断了的前脸拿它一节一节接
static part& leaf(const frame& f, float x0, float x1, v3 lo, v3 hi, float T, float tone, float deep) {
	const float yl = lo.x, zl = lo.y, yh = hi.x, zh = hi.y; v3 up = V(0, yh - yl, zh - zl); const float l = len(up); v3 n = norm(cross(EX, up));      // 朝外
	return board(f, V(0.5f * (x0 + x1), 0.5f * (yl + yh), 0.5f * (zl + zh)) - n * T, EX, up, V(0.5f * (x1 - x0), 0.5f * l - 0.0010f, T), tone, deep);
}
static void nails(const frame& f, float x, float y, float z, float hw, dice& R, float r = 0.0068f) { stud(f, V(x + R.in(-0.3f, 0.3f) * hw, y, z), V(0, 0, 1), r * R.in(0.85f, 1.15f)); }
static void ring_(const frame& f, float side, float x, float y, float z, float s, bool rope, dice& R) {      // 两头的提手：一片铁垫，挂一只环；或者一截绳穿过去打两个疙瘩
	const float g = side;
	if (rope) { line(f, {V(x + g * 0.004f, y + 0.02f, z - 0.075f * s), V(x + g * 0.030f, y + 0.005f, z - 0.070f * s), V(x + g * 0.052f, y - 0.040f * s, z - 0.035f * s), V(x + g * 0.056f, y - 0.052f * s, z), V(x + g * 0.050f, y - 0.038f * s, z + 0.036f * s), V(x + g * 0.028f, y + 0.006f, z + 0.072f * s), V(x + g * 0.004f, y + 0.02f, z + 0.076f * s)}, 0.0125f, ROPE, 0.95f, 3, false, true); return; }
	for (float e : {-1.0f, 1.0f}) { plate(f, V(x + g * 0.004f, y, z + e * 0.062f * s), EY, EZ, V(0.030f * s, 0.018f * s, 0.004f), 0.003f); stud(f, V(x + g * 0.009f, y + 0.014f * s, z + e * 0.062f * s), V(g, 0, 0), 0.006f); }
	const float out = R.in(0.018f, 0.040f), drop = R.in(0.055f, 0.075f) * s; line(f, {V(x + g * 0.008f, y - 0.004f, z - 0.062f * s), V(x + g * (0.012f + 0.5f * out), y - 0.55f * drop, z - 0.060f * s), V(x + g * (0.012f + out), y - drop, z - 0.034f * s), V(x + g * (0.012f + out), y - drop, z + 0.034f * s), V(x + g * (0.012f + 0.5f * out), y - 0.55f * drop, z + 0.060f * s), V(x + g * 0.008f, y - 0.004f, z + 0.062f * s)}, 0.0078f, IRON, 1.0f, 3, false, true);
}
static void hasp(const frame& f, float x, float y, float z, float s, float lean, dice& R) {                 // 搭扣：盖子上垂下来一片铁舌头，箱身上一只扣环
	v3 dn = norm(V(0.05f * (R() - 0.5f), -std::cos(lean), std::sin(lean))); v3 c = V(x, y, z) + dn * 0.045f * s;
	plate(f, c + V(0, 0, 0.004f), dn, EX, V(0.060f * s, 0.021f * s, 0.0042f), 0.0035f); stud(f, V(x - 0.010f, y - 0.008f, z + 0.008f), EZ, 0.0062f); stud(f, V(x + 0.010f, y - 0.008f, z + 0.008f), EZ, 0.0062f);
	v3 e = V(x, y, z) + dn * 0.078f * s; line(f, {e + V(-0.012f, 0.006f, 0.0f), e + V(-0.012f, 0.004f, 0.016f), e + V(0, 0, 0.022f), e + V(0.012f, 0.004f, 0.016f), e + V(0.012f, 0.006f, 0.0f)}, 0.0055f, IRON, 1.0f, 3);
}
static void corner(const frame& f, float sx, v3 r, v3 c, float reach) {                                      // 包角：三面折过来的一片铁。r、c 是盖子（或箱身）的半长和正中，sx 左还是右
	part k; k.kind = CAP; k.mat = IRON; k.id = ID_++; k.c = at(f, c); k.X = f.X * sx; k.Y = f.Y; k.Z = f.Z; k.r = r; k.amp = reach; BITS.push_back(k);
}
// 皮带：扁的，带一只扣
static void buckle(const frame& f, float x, float y, float z, float hw) { line(f, {V(x - hw - 0.007f, y - 0.020f, z), V(x - hw - 0.007f, y + 0.020f, z), V(x + hw + 0.007f, y + 0.020f, z), V(x + hw + 0.007f, y - 0.020f, z), V(x - hw - 0.007f, y - 0.020f, z)}, 0.0048f, IRON, 1.2f, 1, true); line(f, {V(x, y - 0.018f, z + 0.003f), V(x, y + 0.022f, z + 0.005f)}, 0.0036f, IRON, 1.2f, 1, true); }

static void whole(const chest& b) {
	const frame f = turned(b.c, b.yaw, b.pitch, b.roll); dice R{b.seed}; const float w = b.w * 0.5f, d = b.d * 0.5f, h = b.h0, s = clampf(h / 0.62f, 0.75f, 1.2f), T = 0.0115f * std::sqrt(s), L = clampf(0.20f * h, 0.075f, 0.13f), hb = h - L - 0.004f, g = 0.009f;
	const float tone = R.in(0.72f, 1.12f); const bool skin_ = b.style == 1, batten = b.style == 3, roped = b.style == 2, walk = b.top == 1; const float side = batten ? 0.016f : 0.0f;
	pack(f, V(0, hb * 0.5f, 0), V(w - 1.6f * T, hb * 0.5f - 0.004f, d - 1.6f * T)); pack(f, V(0, h - L * 0.5f - T, 0), V(w - 1.6f * T, L * 0.5f, d - 1.6f * T));
	const int n = skin_ ? 1 : hb > 0.46f ? 4 : hb > 0.33f ? 3 : 2;
	if (skin_) {                                                            // 蒙皮的：前脸、两头各一整张
		sheet(f, V(0, hb * 0.5f, d - T), EX, EY, V(w, hb * 0.5f, T), 0.004f, HIDE, tone).L = 1; for (float e : {-1.0f, 1.0f}) sheet(f, V(e * (w - T), hb * 0.5f, 0), V(0, 0, -e), EY, V(d - T, hb * 0.5f, T), 0.004f, HIDE, tone).L = 1;
	} else for (int q = 0; q < 3; q++) {
		float y = 0, sum = 0; std::vector<float> u(n); for (float& v : u) sum += v = R.in(0.8f, 1.2f);
		for (int i = 0; i < n; i++) {
			const float t = hb * u[i] / sum, yc = y + t * 0.5f; y += t;
			if (q == 0) { const bool snap = R.chance(0.22f); const float cut = R.in(-0.45f, 0.45f) * w; for (int e = 0; e < (snap ? 2 : 1); e++) { const float x0 = snap && e ? cut + 0.004f : -w, x1 = snap && !e ? cut - 0.004f : w; part& k = board(f, V(0.5f * (x0 + x1), yc, d - T - (snap ? R.in(0.0f, 0.012f) : R.in(0.0f, 0.0025f))), EX, spin(EY, EX, snap ? R.in(-0.04f, 0.04f) : 0.0f), V(0.5f * (x1 - x0), t * 0.5f - 0.0010f, T), tone * R.in(0.80f, 1.16f), 0.42f); if (snap) (e ? k.jl : k.jr) = R.in(0.012f, 0.028f); } }
			else { const float e = q == 1 ? -1.0f : 1.0f; board(f, V(e * (w - T - R.in(0.0f, 0.002f)), yc, 0), EZ, EY, V(d - 2 * T, t * 0.5f - 0.0010f, T), tone * R.in(0.78f, 1.10f), 0.42f); }
		}
	}
	// 盖子
	chest lid = b; lid.h1 = b.h0; if (!skin_) deck(f, lid, R, T, g, d + g, batten ? false : R.chance(0.35f), tone * 1.05f); else { part& k = sheet(f, V(0, h - T, 0), EX, V(0, 0, -1), V(w + g, d + g, T), 0.005f, HIDE, tone); k.L = 1; k.walk = walk; }
	const float yl = h - L * 0.5f - T * 0.5f, hl = L * 0.5f - T * 0.5f;
	if (skin_) { sheet(f, V(0, yl, d + g - T), EX, EY, V(w + g, hl + T * 0.6f, T), 0.003f, HIDE, tone).L = 1; for (float e : {-1.0f, 1.0f}) sheet(f, V(e * (w + g - T), yl, 0), V(0, 0, -e), EY, V(d + g - T, hl + T * 0.6f, T), 0.003f, HIDE, tone).L = 1; }
	else { board(f, V(0, yl, d + g - T), EX, EY, V(w + g, hl, T), tone * R.in(0.88f, 1.12f), 0.65f); for (float e : {-1.0f, 1.0f}) board(f, V(e * (w + g - T), yl, 0), EZ, EY, V(d + g - 2 * T, hl, T), tone * R.in(0.85f, 1.05f), 0.65f); }
	const float zf = d + side, zl = d + g + side;
	if (batten) {                                                           // 木档：两边各一根、大的当中再来一根；盖子上横两根
		std::vector<float> xs = {-(w - 0.040f), w - 0.040f}; if (b.w > 0.78f) xs.push_back(R.in(-0.03f, 0.03f));
		for (float x : xs) { part& k = board(f, V(x, hb * 0.5f, d + 0.009f), EY, EX, V(hb * 0.5f - 0.002f, 0.034f * s, 0.010f), tone * R.in(0.85f, 1.15f), 0.7f); k.round = 0.004f; for (int i = 0; i < n; i++) nails(f, x, hb * (i + 0.5f) / n, d + 0.020f, 0.016f, R); }
		for (float e : {-1.0f, 1.0f}) { part& k = board(f, V(0, e > 0 ? hb - 0.036f * s : 0.036f * s, d + 0.0085f), EX, EY, V(w - 0.078f, 0.030f * s, 0.0095f), tone * R.in(0.9f, 1.15f), 0.7f); k.round = 0.004f; }
		for (float e : {-0.62f, 0.62f}) { part& k = board(f, V(e * w, h + 0.008f, 0), EZ, EX, V(d + g, 0.036f * s, 0.010f), tone * R.in(0.9f, 1.15f), 0.7f); k.walk = walk; k.worn = walk ? 0.8f : 0; for (float z : {d - 0.05f, d * 0.35f, -d * 0.3f}) stud(f, V(e * w + R.in(-0.01f, 0.01f), h + 0.019f, z), EY, 0.0068f); }
	}
	if (b.style == 0) for (float e : {-0.62f, 0.62f}) {                         // 铁条：盖子上一截、箱身上一截，接口留着缝
		const float x = e * w + R.in(-0.02f, 0.02f), hw = 0.021f * s, t = 0.0032f;
		band(f, x, {V(-d * 0.9f, h + t, 0), V(zl + t, h + t, 0), V(zl + t, h - L + 0.006f, 0)}, hw, t, IRON, 1.0f, walk ? 0.7f : 0.0f, walk); band(f, x, {V(zf + t, hb - 0.004f, 0), V(zf + t, 0.002f, 0), V(d * 0.5f, -t, 0)}, hw, t, IRON);
		nails(f, x, h - L * 0.5f, zl + 2 * t, hw, R); for (float y : {hb - 0.030f, hb * 0.55f, 0.040f}) nails(f, x, y, zf + 2 * t, hw, R); for (float z : {d - 0.04f, d * 0.3f, -d * 0.4f}) stud(f, V(x + R.in(-0.006f, 0.006f), h + 2 * t, z), EY, 0.0068f);
	}
	if (skin_) for (float e : {-0.56f, 0.56f}) {                                 // 皮带带扣
		const float x = e * w + R.in(-0.015f, 0.015f), hw = 0.018f * s, t = 0.0036f; band(f, x, {V(-d * 0.9f, h + t + 0.002f, 0), V(zl + t + 0.002f, h + t + 0.001f, 0), V(zl + t + 0.004f, h - L * 0.9f, 0), V(zf + t + 0.004f, hb - 0.09f * s, 0), V(zf + t + 0.002f, 0.004f, 0), V(d * 0.5f, -t, 0)}, hw, t, HIDE, 0.75f, 0, walk); buckle(f, x, hb - 0.055f * s, zl + 0.010f, hw);
	}
	if (roped) {                                                            // 绳：竖着两道、横着一道，交叉的地方打结
		const float r = 0.0120f, z0 = zf + r * 0.8f, z1 = zl + r * 0.8f, ym = hb * 0.46f;
		for (float e : {-0.50f, 0.54f}) { const float x = e * w + R.in(-0.02f, 0.02f); line(f, {V(x + 0.01f, h + r * 0.8f, -d * 0.9f), V(x, h + r * 0.8f, d - 0.03f), V(x, h + r * 0.6f, z1 - 0.004f), V(x, h - 0.012f, z1), V(x + 0.003f, h - L, z1 - 0.002f), V(x + 0.004f, hb - 0.03f, z0), V(x + 0.002f, ym, z0 + 0.006f), V(x - 0.004f, 0.02f, z0), V(x - 0.004f, -r * 0.6f, z0 - 0.012f), V(x, -r * 0.7f, d * 0.6f)}, r, ROPE, 1.0f, 3);
			for (int k = 0; k < 2; k++) line(f, {V(x - 0.024f, ym + (k ? 0.018f : -0.016f), z0 + 0.002f), V(x - 0.004f, ym + (k ? 0.006f : -0.004f), z0 + 0.020f), V(x + 0.022f, ym + (k ? -0.016f : 0.018f), z0 + 0.004f)}, r * 0.92f, ROPE, 0.95f, 3); }
		line(f, {V(-w - r * 0.8f, ym + 0.004f, -d * 0.6f), V(-w - r * 0.8f, ym + 0.002f, d - 0.03f), V(-w - r * 0.5f, ym + 0.001f, zf + r * 0.5f), V(-w + 0.03f, ym, z0), V(-w * 0.2f, ym - 0.006f, z0 + 0.001f), V(w * 0.3f, ym - 0.004f, z0 + 0.001f), V(w - 0.03f, ym + 0.002f, z0), V(w + r * 0.5f, ym + 0.003f, zf + r * 0.5f), V(w + r * 0.8f, ym + 0.004f, d - 0.03f), V(w + r * 0.8f, ym + 0.006f, -d * 0.6f)}, r, ROPE, 0.97f, 3);
	}
	if (b.hand & 1) for (float e : {-1.0f, 1.0f}) ring_(f, e, e * w, hb * 0.66f, 0.0f, s, roped || batten, R);
	if (b.hand & 2) {                                                        // 提手：绳的没人拎就塌下来，搭过盖沿、垂在朝镜头那面，成一道往下的弯（主美定的：别一根根拱着，像礼品篮）；皮的硬一点，拱着，不过一巴掌高，往一边歪
		const int m = skin_ ? HIDE : ROPE; const float a = (skin_ ? 0.24f : 0.165f) * b.w, r = skin_ ? 0.0130f : 0.0140f, top = h + r * 0.8f;
		if (skin_) {
			const float up = R.in(0.046f, 0.058f), tip = (R.chance(0.5f) ? 1.0f : -1.0f) * R.in(0.052f, 0.075f), z = 0.02f;
			line(f, {V(-a, h - 0.004f, z), V(-a * 0.97f, h + up * 0.50f, z + tip * 0.42f), V(-a * 0.62f, h + up * 0.94f, z + tip * 0.88f), V(0, h + up, z + tip), V(a * 0.60f, h + up * 0.92f, z + tip * 0.86f), V(a * 0.97f, h + up * 0.46f, z + tip * 0.38f), V(a, h - 0.004f, z)}, r, m, 0.7f, 3, false, true);
			for (float e : {-1.0f, 1.0f}) line(f, {V(e * a - 0.020f, h + 0.008f, z), V(e * a, h + 0.020f, z + 0.012f), V(e * a + 0.020f, h + 0.008f, z)}, 0.0125f, m, 0.8f, 3);
		} else {
			const float z = d + g - 0.085f, zo = zl + r * 0.9f, sag = R.in(0.115f, 0.165f), A = a * R.in(0.80f, 1.20f), B = a * R.in(0.80f, 1.20f), to = -f.X.y / std::max(f.Y.y, 0.5f) * sag + (R.chance(0.5f) ? 1.0f : -1.0f) * R.in(0.030f, 0.055f);      // 两头不一样宽，坠着的地方偏到一边：两边对称就成了纸袋子
			line(f, {V(-A, h - 0.004f, z), V(-A * 1.01f, top + 0.004f, z + 0.034f), V(-A, top, zl - 0.010f), V(-A * 0.97f + 0.05f * to, h - 0.012f, zo + 0.003f), V(-A * 0.84f + 0.36f * to, h - 0.52f * sag, zo + 0.002f), V(-A * 0.44f + 0.88f * to, h - 0.92f * sag, zo), V(B * 0.10f + to, h - sag, zo),
				V(B * 0.62f + 0.72f * to, h - 0.74f * sag, zo + 0.002f), V(B * 0.92f + 0.16f * to, h - 0.10f * sag - 0.012f, zo + 0.003f), V(B, top, zl - 0.012f), V(B * 1.02f, top + 0.003f, z + 0.028f), V(B, h - 0.004f, z - 0.006f)}, r, m, 1.05f, 3, false, true);
			for (float x : {-A, B}) line(f, {V(x - 0.018f, top, z - 0.004f), V(x, top + 0.010f, z - 0.014f), V(x + 0.018f, top, z - 0.002f)}, 0.0130f, m, 0.8f, 3);
		}
	}
	if (b.hand & 4) hasp(f, 0.0f, h - L * 0.55f, zl, s, 0.0f, R);
	if (b.hand & 8 || b.style == 0) for (float e : {-1.0f, 1.0f}) corner(f, e, V(w + g, (L + 0.002f) * 0.5f, d + g), V(0, h - L * 0.5f, 0), 0.052f * s);
}

// 压塌的：前脸一节一节折着
static void crushed(const chest& b) {
	const frame f = turned(b.c, b.yaw, b.pitch, b.roll); dice R{b.seed}; const float w = b.w * 0.5f, d = b.d * 0.5f, hm = 0.5f * (b.h0 + b.h1), g = 0.008f; const bool folded = b.k == 1, hid = b.top == 2, walk = b.top == 1, skin_ = b.style == 1; const float T = std::min(folded ? 0.0112f : 0.0100f, 0.17f * std::min(b.h0, b.h1) + 0.001f), tone = R.in(0.66f, 1.14f);
	auto Y = [&](float x) { return mix(b.h0, b.h1, x / b.w + 0.5f) + b.bow * (1.0f - sqr(x / w)); };
	const float reach = hid ? std::min(d + g, 0.42f - d) : d + g;               // 压在底下的：盖子只拼前头四十来公分
	pack(f, V(0, hm * 0.5f, -0.040f - 0.5f * T), V(w + 0.006f, hm * 0.5f - 0.004f, d - 0.040f));
	deck(f, b, R, T, g, reach, !hid && R.chance(0.35f), tone * 1.05f);
	const float a = std::atan2(b.h1 - b.h0, b.w), L = folded ? clampf(0.34f * hm, 0.055f, 0.095f) : clampf(0.56f * hm, 0.030f, 0.075f);
	// 盖子的前围板：压得往外撇，有的断成两截
	std::vector<float> cut = {-w - g, w + g}; if (R.chance(0.42f)) cut.insert(cut.begin() + 1, R.in(-0.55f, 0.55f) * w); std::vector<float> lean, low; std::vector<v3> foot;
	for (size_t i = 0; i + 1 < cut.size(); i++) {
		const float x0 = cut[i], x1 = cut[i + 1], xc = 0.5f * (x0 + x1), q = R.chance(0.25f) ? R.in(0.35f, 0.75f) : R.in(-0.02f, 0.28f), y1 = Y(xc) - T * 1.2f, z1 = d + g; lean.push_back(q); foot.push_back(V(y1 - L * std::cos(q), z1 + L * std::sin(q), 0));
		if (!folded && cut.size() > 2 && R.chance(0.18f)) continue;                 // 掉了一截
		part& k = leaf(f, x0 + (i ? 0.004f : 0), x1 - (i + 2 < cut.size() ? 0.004f : 0), foot.back(), V(y1, z1, 0), T, tone * R.in(0.85f, 1.15f), 0.8f); k.X = spin(k.X, k.Z, (dot(k.X, f.X) > 0 ? 1.0f : -1.0f) * a); k.Y = cross(k.Z, k.X); if (skin_) { k.kind = SHEET; k.mat = HIDE; k.amp = 0.006f; k.L = 1; } else { if (i) k.jl = R.in(0.015f, 0.05f); if (i + 2 < cut.size()) k.jr = R.in(0.015f, 0.05f); }
	}
	auto lipz = [&](float x) { for (size_t i = 0; i + 1 < cut.size(); i++) if (x < cut[i + 1] || i + 2 == cut.size()) return foot[i]; return foot[0]; };
	for (float e : {-1.0f, 1.0f}) board(f, V(e * (w + g - T), Y(e * w) - T - L * 0.5f, d + g - 0.17f), EZ, EY, V(0.165f, L * 0.5f, T), tone * R.in(0.8f, 1.1f), 0.8f);      // 两头的围板，只要前头一截：一口跟一口的界就是它
	// 底板：比盖子错开一点
	{ part& k = board(f, V(0, T, d + b.slip - 0.085f), EX, EZ, V(w - 0.004f, 0.085f, T), tone * R.in(0.7f, 1.0f), 0.9f); if (R.chance(0.35f)) k.jr = R.in(0.02f, 0.09f); if (R.chance(0.35f)) k.jl = R.in(0.02f, 0.09f); }
	std::vector<v3> knee;                                                    // 每一节折在哪儿 (y, z)
	std::vector<float> col = {-w};
	if (folded) {
		int n = b.w > 1.05f ? 3 : 2; for (int i = 1; i < n; i++) col.push_back(-w + b.w * (i + R.in(-0.22f, 0.22f)) / n); col.push_back(w);
		for (int i = 0; i < n; i++) {
			const float xc = 0.5f * (col[i] + col[i + 1]), top = Y(xc) - L * 0.82f, o = R.chance(0.74f) ? R.in(0.035f, 0.105f) : -R.in(0.03f, 0.08f), ym = mix(2 * T, top, R.in(0.34f, 0.66f)); knee.push_back(V(ym, d + o, 0));
			for (int j = 0; j < 2; j++) {
				v3 lo = j ? V(ym + 0.003f, d + o, 0) : V(2 * T, d - 0.006f + 0.5f * b.slip, 0), hi = j ? V(top, d - 0.004f, 0) : V(ym - 0.003f, d + o - 0.006f, 0); if (hi.x - lo.x < 0.02f) continue;
				part& k = leaf(f, col[i] + 0.002f, col[i + 1] - 0.002f, lo, hi, T * 0.9f, tone * R.in(0.78f, 1.18f), 1.0f); if (skin_) { k.kind = SHEET; k.mat = HIDE; k.amp = 0.012f; } else { k.jl = i ? R.in(0.01f, 0.05f) : 0.004f; k.jr = i + 1 < n ? R.in(0.01f, 0.05f) : 0.004f; k.bow = R.in(-0.006f, 0.006f); }
			}
		}
	} else {                                                                // 压扁的：当中是压烂的板头，长长短短地支出来
		const float lo = 2 * T, hi = hm - 2 * T; const int n = hi - lo < 0.012f ? 0 : 1 + (int)(R() * 3.0f); for (int i = 0; i < n; i++) { const float l = R.in(0.16f, 0.46f) * b.w, xc = R.in(-0.85f, 0.85f) * (w - l * 0.5f), y = mix(lo, hi, (i + R()) / n), wid = R.in(0.03f, 0.06f), til = R.in(-0.5f, 0.5f); part& k = board(f, V(xc, y, d - wid + R.in(-0.045f, 0.055f)), spin(EX, EY, R.in(-0.16f, 0.16f)), spin(EZ, EX, til * std::min(1.0f, (hi - lo) / 0.06f)), V(l * 0.5f, wid, std::min(0.0085f, (hi - lo) * 0.4f + 0.002f)), tone * R.in(0.6f, 1.2f), 1.2f); k.jl = R.in(0.01f, 0.07f); k.jr = R.in(0.01f, 0.07f); }
	}
	auto kneed = [&](float x) { for (size_t i = 0; i < knee.size(); i++) if (x < col[i + 1]) return knee[i]; return knee.empty() ? V(hm * 0.45f, d - 0.01f, 0) : knee.back(); };
	const float t = 0.0034f;
	if (b.style == 0 || skin_ || (b.style == 3 && R.chance(0.5f))) {                // 铁条、皮带：顺着折弯，拱出来；有的从折的地方崩断，翘着
		const int n = b.w > 1.05f ? (R.chance(0.4f) ? 3 : 2) : b.w > 0.7f ? 2 : 1; const float hw = R.in(0.018f, 0.024f);
		for (int i = 0; i < n; i++) {
			const float x = n == 1 ? R.in(-0.25f, 0.25f) * w : (-0.62f + 1.24f * i / (n - 1) + R.in(-0.08f, 0.08f)) * w, yt = Y(x) + t; v3 lip = lipz(x), kn = kneed(x); const bool burst = !walk && R.chance(0.26f); const float puff = R.in(0.004f, 0.030f); const int mat = skin_ ? HIDE : IRON; const float tn = skin_ ? 0.75f : 1.0f;
			std::vector<v3> q = {V(hid ? d - 0.30f : -d * 0.9f, yt, 0), V(d + g + t, yt, 0), V(lip.y + 2 * T + t, lip.x, 0)};
			if (burst) { const float y0 = lip.x, z0 = lip.y + 2 * T + t; q.push_back(V(z0 + 0.020f, y0 - 0.022f, 0)); q.push_back(V(z0 + 0.050f, y0 - 0.028f, 0)); q.push_back(V(z0 + 0.072f, y0 - 0.010f, 0)); if (R.chance(0.5f)) q.push_back(V(z0 + 0.070f, y0 + 0.016f, 0)); }
			else { if (folded) { q.push_back(V(std::max(kn.y, d) + 0.6f * T + t + puff * 0.7f, mix(kn.x, lip.x, 0.45f), 0)); q.push_back(V(std::max(kn.y, d) + 0.6f * T + t + puff, kn.x, 0)); q.push_back(V(std::max(kn.y, d) + t + puff * 0.6f, kn.x * 0.5f, 0)); } else q.push_back(V(std::max(lip.y, d) + T + t + puff, lip.x * 0.5f, 0)); q.push_back(V(d + std::max(b.slip, 0.0f) + t, 0.002f, 0)); q.push_back(V(d - 0.12f, -t, 0)); }
			band(f, x, q, hw, t, mat, tn, walk ? 0.7f : 0.0f, walk, burst ? 2 : 99); nails(f, x, 0.5f * (Y(x) + lip.x), 0.5f * (d + g + lip.y) + 2.2f * T + 2 * t, hw, R); if (!hid) for (float z : {d - 0.05f, d * 0.35f, -d * 0.3f}) stud(f, V(x + R.in(-0.006f, 0.006f), yt + t, z), EY, 0.0068f);
		}
	}
	if (b.style == 2) for (int i = 0; i < 2; i++) {                                  // 绳捆的：两道绳跟着压扁，松了
		const float x = (i ? 0.46f : -0.50f) * w + R.in(-0.05f, 0.05f), r = 0.0115f, yt = Y(x) + r * 0.7f; v3 lip = lipz(x), kn = kneed(x); const float sw = R.in(-0.03f, 0.03f), z1 = lip.y + 2 * T + r; line(f, {V(x + 0.01f, yt, hid ? d - 0.30f : -d * 0.9f), V(x, yt, d - 0.02f), V(x, yt - 0.006f, d + g + r), V(x + sw * 0.3f, lip.x, z1), V(x + sw, folded ? kn.x : lip.x * 0.5f, (folded ? std::max(kn.y + T, z1) : z1) + 0.008f), V(x + sw * 0.6f, 0.0f, d + std::max(b.slip, 0.0f) + r * 0.6f), V(x, -r * 0.6f, d - 0.12f)}, r, ROPE, R.in(0.8f, 1.05f), 4);
	}
	if (b.style == 3 && folded) for (float e : {-1.0f, 1.0f}) { part& k = board(f, V(e * (w - 0.04f), hm * 0.30f, d + 0.010f), V(R.in(-0.35f, 0.35f), 1, 0), EX, V(hm * 0.34f, 0.030f, 0.010f), tone * R.in(0.9f, 1.2f), 0.9f); k.jr = R.in(0.01f, 0.04f); }
	if ((b.hand & 4) && hm > 0.09f) { const float x = R.in(-0.12f, 0.12f) * w; v3 lip = lipz(x); hasp(f, x, 0.5f * (Y(x) + lip.x) + 0.006f, 0.5f * (d + g + lip.y) + 1.6f * T, 0.95f, std::atan2(lip.y - d - g, Y(x) - lip.x) + (folded ? 0.10f : 0.0f), R); }
	if ((b.hand & 8) && hm > 0.08f) for (float e : {-1.0f, 1.0f}) if (R.chance(0.75f)) { frame q = f; q.c = at(f, V(0, 0, 0)); corner(q, e, V(w + g, (L + 0.002f) * 0.5f, d + g), V(0, Y(e * w * 0.92f) - L * 0.5f, 0), 0.050f); }
	if ((b.hand & 1) && !hid) for (float e : {-1.0f, 1.0f}) ring_(f, e, e * (w + 0.002f), std::max(hm - L - 0.03f, 0.05f), 0.0f, 0.85f, b.style > 1, R);
	if (R.chance(folded ? 0.5f : 0.34f) && hm > 0.085f) { const float hw = R.in(0.10f, 0.30f) * b.w; wad(f, V(R.in(-0.8f, 0.8f) * (w - hw), hm * R.in(0.36f, 0.52f), d - 0.10f), V(hw, hm * R.in(0.13f, 0.24f), 0.10f), R.in(0.010f, 0.040f), R.in(0.55f, 1.05f), R.in(-0.05f, 0.05f)); }
}
static void more();                                               // 这一截另外要添的
static void rest(const frame& f, float x0, float x1, float y0, float y1, float z0, float z1) { pack(f, V(0.5f * (x0 + x1), 0.5f * (y0 + y1), 0.5f * (z0 + z1)), V(0.5f * (x1 - x0), 0.5f * (y1 - y0), 0.5f * (z1 - z0))); }

// ---------------- 一样一样量离多远 ----------------

static inline float splinter(float y, float z, int id, int e) {       // 断茬：顺着纹一丝一丝，长短不齐。0 到 1
	const float s = id * 3.17f + e * 41.0f; return sat(0.50f + 0.45f * gn(V(y * 17.0f, z * 23.0f, s), 772) + 0.55f * gn(V(y * 62.0f, z * 48.0f, s), 773) + 0.25f * gn(V(y * 190.0f, z * 130.0f, s), 774));
}
static bool SMOOTH = false, BIG = false;                         // BIG 只要大块的（板、皮、布），绳、铁片、钉头不算：格子粗，进去了会碎成渣，贴图里有就行；SMOOTH 落灰的时候只要大形，量得快
static hit one(v3 p, const part& k) {
	hit h; const v3 e = p - k.c; v3 q = V(dot(e, k.X), dot(e, k.Y), dot(e, k.Z)); h.mat = k.mat; h.id = k.id; h.tone = k.tone; h.L = k.r.x; h.W = k.r.y; h.deep = k.deep; h.worn = k.worn;
	if (k.kind == ROD) {
		const float t = clampf(q.x, -k.r.x, k.r.x), away = std::sqrt(sqr(q.x - t) + sqr(q.y) + sqr(q.z)); h.t = k.s0 + t + k.r.x; h.a = std::atan2(q.z, q.y); h.b = away; h.W = k.r.y; h.L = k.L;
		h.d = away - k.r.y * (SMOOTH || k.mat != ROPE ? 1.0f : 1.0f + 0.10f * gn(V(h.t * 21.0f, k.id * 3.3f, 0.5f), 711)); return h;
	}
	if (k.kind == STUD) { const float l = std::sqrt(sqr(q.x) + sqr(q.y)), r = k.r.x; h.t = q.x; h.a = q.y; h.b = q.z; h.d = l > 3 * r || std::fabs(q.z) > 3 * r ? len(q) - 1.3f * r : smax(l - r * (1.0f + (SMOOTH ? 0.0f : 0.12f * gn(q * 90.0f + V(k.id, 0, 0), 734))), std::fabs(q.z) - r * 0.55f * (1.0f - 0.45f * sqr(sat(l / r))), 0.0020f); return h; }
	const float pad = std::fabs(k.bow) + std::fabs(k.cup) + 1.5f * k.amp, far = std::fmax(std::fmax(std::fabs(q.x) - k.r.x, std::fabs(q.y) - k.r.y), std::fabs(q.z) - k.r.z - pad);
	h.t = q.x; h.a = q.y; h.b = q.z; if (far > 0.05f) { h.d = far - 0.010f; return h; }
	const float s = k.id * 5.13f;
	switch (k.kind) {
	case BOARD: {
		const float u = q.x / k.r.x; q.z -= k.bow * (1.0f - u * u) + k.cup * sqr(q.y / k.r.y); h.b = q.z;
		if (SMOOTH) { h.d = brick(q, k.r, 0.003f); if (k.jl > 0) h.d = std::fmax(h.d, -(q.x + k.r.x) + k.jl * 0.5f); if (k.jr > 0) h.d = std::fmax(h.d, q.x - k.r.x + k.jr * 0.5f); return h; }
		v3 r = k.r + V(0.0f, 0.0026f * gn(V(q.x * 3.1f, s, 1.5f), 701), 0.0012f * gn(V(q.x * 2.7f, s, 8.5f), 702)); const float kr = clampf(k.round * (1.0f + 1.1f * gn(V(q.x * 6.0f, s, q.y * 9.0f + q.z * 9.0f), 703)), 0.0012f, std::min(r.y, r.z) * 0.9f);
		h.d = brick(q, r, kr) + 0.0014f * gn(V(q.x * 5.0f + s, q.y * 14.0f, q.z * 14.0f), 704);
		if (k.jl > 0) h.d = smax(h.d, -(q.x + r.x) + k.jl * splinter(q.y, q.z, k.id, 0), 0.0015f); if (k.jr > 0) h.d = smax(h.d, q.x - r.x + k.jr * splinter(q.y, q.z, k.id, 1), 0.0015f);
		if (h.d < 0.012f && h.d > -0.016f) { const float edge = brick(q, r - V(0.006f, 0.006f, 0.006f), 0.0f); h.d += 0.0055f * step01(0.0013f, 0.0040f, edge - 0.006f) * step01(0.05f, 0.30f, gn(V(q.x * 13.0f + s, q.y * 22.0f, q.z * 22.0f), 705)) + 0.0004f * chips(V(q.x * 0.55f + s, q.y, q.z), 0.085f, 706); }      // 棱上一口一口的磕碰
		return h; }
	case PLATE: h.d = brick(q, k.r + V(SMOOTH ? 0.0f : 0.0013f * gn(V(q.y * 26.0f + k.s0 * 26.0f, s, 0.5f), 707), 0, 0), k.round); h.b = q.z; if (k.mat == HIDE) { h.t = k.s0 + q.y; h.a = q.x; } return h;
	case SHEET: {
		float z = q.z - k.amp * (1.1f * gn(V(q.x * 4.3f + s, q.y * 6.0f, 0.5f), 731) + 0.7f * gn(V(q.x * 11.0f + s, q.y * 15.0f, 3.5f), 732)); if (k.mat == CLOTH) { const float hang = sat(0.5f - q.y / (2 * k.r.y)); z -= k.amp * hang * 1.6f * std::sin(q.x * 31.0f + 2.4f * gn(V(q.x * 5.0f + s, q.y * 2.0f, 0.5f), 733)); }
		h.b = z; h.d = brick(V(q.x, q.y, z), k.r, std::min(k.round, k.r.z * 0.8f)); if (k.jl > 0) h.d = smax(h.d, -(q.y + k.r.y) + k.jl * sat(0.5f + 0.7f * gn(V(q.x * 9.0f, s, 0.5f), 735) + 0.4f * gn(V(q.x * 33.0f, s, 0.5f), 736)), 0.002f); h.d *= 0.8f; return h; }
	case WAD: {                                                              // 一沓布：前沿一道一道叠着，拱出来
		const float v = q.y / k.r.y, front = k.r.z + k.amp * (1.0f - v * v) + 0.010f * gn(V(q.x * 9.0f, s, 0.5f), 741) + 0.004f * gn(V(q.x * 34.0f, q.y * 20.0f + s, 0.5f), 742), y = q.y + 0.010f * gn(V(q.x * 3.2f, s, 2.5f), 743) + 0.004f * gn(V(q.x * 12.0f, s, 4.5f), 744), n = std::fmax(2.0f, std::floor(k.r.y * 2.0f / 0.013f)), fo = std::fabs(std::sin(y / (2 * k.r.y) * n * 3.14159265f + 0.6f * gn(V(q.x * 2.0f, s, 7.5f), 745)));
		h.a = y; h.d = smax(smax(std::fabs(q.y) - k.r.y * (1.0f + 0.16f * gn(V(q.x * 6.0f, s, 8.5f), 746)) + 0.02f * sqr(q.x / k.r.x) * k.r.y, std::fabs(q.x) - k.r.x * (1.0f + 0.10f * gn(V(q.y * 60.0f, s, 9.5f), 747)), 0.012f), q.z - front + 0.0075f * (1.0f - std::sqrt(fo)), 0.010f); h.d = std::fmax(h.d, -k.r.z - q.z) * 0.8f; return h; }
	case CAP: {                                                              // 包角：挨着盖子那只角的一层壳
		const float sh = brick(q, k.r, 0.005f), a = k.r.x - q.x, b = k.r.y - q.y, c = k.r.z - q.z, lo = std::fmin(a, std::fmin(b, c)), hi = std::fmax(a, std::fmax(b, c)), m = a + b + c - lo - hi; if (hi > k.amp + 0.08f) { h.d = std::fmax(sh, hi - k.amp) - 0.01f; h.d = std::fmax(h.d, 0.02f); return h; }
		h.d = smax(std::fabs(sh - 0.0020f) - 0.0024f, std::fmax(m - k.amp * 0.62f, hi - k.amp - 0.005f * gn(q * 30.0f + V(s, 0, 0), 788)), 0.0014f); return h; }
	case PACK: h.d = brick(q, k.r, 0.006f); if (!SMOOTH && h.d < 0.05f) h.d += 0.010f * gn(p * V(9.0f, 22.0f, 9.0f), 751) + 0.006f * gn(p * V(26.0f, 60.0f, 26.0f), 752); return h;
	}
	return h;
}

// ---------------- 哪儿有哪些零件：切成一格一格，只问挨着的 ----------------

static const float PAD = 0.16f;                                  // 离得再远就只答“至少这么远”
static struct { v3 o; float h = 0.13f; int nx = 0, ny = 0, nz = 0; std::vector<int> from, who; } SHELF;
static void shelve() {
	auto& S = SHELF; S.o = BOX.lo - V(0.3f, 0.3f, 0.3f); v3 e = BOX.hi - BOX.lo + V(0.6f, 0.6f, 0.6f); S.nx = (int)std::ceil(e.x / S.h); S.ny = (int)std::ceil(e.y / S.h); S.nz = (int)std::ceil(e.z / S.h);
	std::vector<std::vector<int>> in((size_t)S.nx * S.ny * S.nz);
	for (int i = 0; i < (int)BITS.size(); i++) {
		const part& k = BITS[i]; v3 r = k.r; const float m = std::fabs(k.bow) + std::fabs(k.cup) + 1.5f * k.amp; if (k.kind == WAD) r = r + V(0.02f, 0.02f, k.amp); else if (k.kind == CAP) r = r + V(0.006f, 0.006f, 0.006f); else r.z += m;
		v3 c = k.c; if (k.kind == CAP) { v3 q = k.r - V(k.amp, std::min(k.amp, k.r.y), k.amp) * 0.5f; c = k.c + k.X * q.x + k.Y * q.y + k.Z * q.z; r = V(k.amp, k.amp, k.amp) * 0.6f; }
		v3 h = V(std::fabs(k.X.x) * r.x + std::fabs(k.Y.x) * r.y + std::fabs(k.Z.x) * r.z, std::fabs(k.X.y) * r.x + std::fabs(k.Y.y) * r.y + std::fabs(k.Z.y) * r.z, std::fabs(k.X.z) * r.x + std::fabs(k.Y.z) * r.y + std::fabs(k.Z.z) * r.z) + V(PAD, PAD, PAD);
		auto lo = [&](float a, float o, int) { return std::max(0, (int)std::floor((a - o) / S.h)); };
		for (int z = lo(c.z - h.z, S.o.z, 0); z <= std::min(S.nz - 1, (int)std::floor((c.z + h.z - S.o.z) / S.h)); z++) for (int y = lo(c.y - h.y, S.o.y, 0); y <= std::min(S.ny - 1, (int)std::floor((c.y + h.y - S.o.y) / S.h)); y++) for (int x = lo(c.x - h.x, S.o.x, 0); x <= std::min(S.nx - 1, (int)std::floor((c.x + h.x - S.o.x) / S.h)); x++) in[((size_t)z * S.ny + y) * S.nx + x].push_back(i);
	}
	S.from.assign(in.size() + 1, 0); S.who.clear(); for (size_t i = 0; i < in.size(); i++) { S.who.insert(S.who.end(), in[i].begin(), in[i].end()); S.from[i + 1] = (int)S.who.size(); }
	std::printf("零件 %d 样，一格平均 %.1f 样\n", (int)BITS.size(), S.who.size() / (double)in.size());
}
static void solid(v3 p, hit& h) {                                 // 没落灰以前
	h.d = PAD * 0.95f; const auto& S = SHELF; const int x = (int)std::floor((p.x - S.o.x) / S.h), y = (int)std::floor((p.y - S.o.y) / S.h), z = (int)std::floor((p.z - S.o.z) / S.h); if (x < 0 || y < 0 || z < 0 || x >= S.nx || y >= S.ny || z >= S.nz) return;
	const size_t c = ((size_t)z * S.ny + y) * S.nx + x; for (int i = S.from[c]; i < S.from[c + 1]; i++) { const part& k = BITS[S.who[i]]; if (BIG ? k.kind == PLATE || k.kind == ROD || k.kind == STUD || k.kind == CAP : SMOOTH && k.loose) continue; put(h, one(p, k)); }
}

// ---------------- 灰 ----------------
// 从天上落下来，落在头一个接得住的面上：薄薄一层结了壳，靠着高出来的东西积一条边；路上踩没了；伸出来的边沿让雨冲掉一块块，断口是齐的

static struct { v3 o; float h = 0.012f; int nx = 0, nz = 0; std::vector<float> top, ash; } FALL;       // top 东西的顶，ash 灰面多高（没灰的地方沉在东西里头）
static float bare(v3 p) { hit h; solid(p, h); return h.d; }
static float trodden(float x, float z) { return step01(0.60f, 0.34f, std::fabs(z - 0.02f + 0.10f * gn(V(x * 1.1f, 0.5f, 0.5f), 861)) + 0.13f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 862)); }      // 他走的那条：1 踩光了
#ifndef ASHY
#define ASHY(x, z) 1.0f                                          // 这一截哪儿灰多、哪儿灰少，几成
#endif
static void ashfall() {
	auto& A = FALL; A.o = BOX.lo; A.nx = (int)((BOX.hi.x - BOX.lo.x) / A.h) + 1; A.nz = (int)((BOX.hi.z - BOX.lo.z) / A.h) + 1; const size_t N = (size_t)A.nx * A.nz; A.top.assign(N, BOX.lo.y); A.ash.assign(N, -9.0f); SMOOTH = true;
	#pragma omp parallel for schedule(dynamic, 4)
	for (int k = 0; k < A.nz; k++) for (int i = 0; i < A.nx; i++) { float y = BOX.hi.y; const float x = A.o.x + i * A.h, z = A.o.z + k * A.h; while (y > BOX.lo.y) { const float d = bare(V(x, y, z)); if (d < 0.0012f) break; y -= std::fmax(d * 0.92f, 0.0015f); } A.top[(size_t)k * A.nx + i] = std::fmax(y, BOX.lo.y); }
	SMOOTH = false; const std::vector<float>& T = A.top; const int R = 8;
	#pragma omp parallel for schedule(static, 8)
	for (int k = 0; k < A.nz; k++) for (int i = 0; i < A.nx; i++) {
		const size_t me = (size_t)k * A.nx + i; const float t = T[me], x = A.o.x + i * A.h, z = A.o.z + k * A.h; if (t < BOX.lo.y + 0.01f) continue; float lean = t, drop = 0; int flat = 0, all = 0;
		for (int b = -R; b <= R; b++) for (int a = -R; a <= R; a++) { const int I = i + a, K = k + b; if (I < 0 || K < 0 || I >= A.nx || K >= A.nz) continue; const float r = std::sqrt((float)(a * a + b * b)); if (r > R) continue; const float q = T[(size_t)K * A.nx + I]; if (r <= 3.2f) { all++; flat += std::fabs(q - t) < 0.014f; } lean = std::fmax(lean, std::fmin(q, t + 0.055f) - 0.80f * r * A.h); if (r <= 4.0f && q < t - 0.022f) drop = std::fmax(drop, 1.0f - (r - 1.0f) / 4.0f); }
		auto g1 = [&](int a, int b) { const int I = std::min(std::max(i + a, 0), A.nx - 1), K = std::min(std::max(k + b, 0), A.nz - 1); return std::fabs(T[(size_t)K * A.nx + I] - t); };
		if (std::fmin(g1(1, 0), g1(-1, 0)) > 0.95f * A.h || std::fmin(g1(0, 1), g1(0, -1)) > 0.95f * A.h) { A.ash[me] = t - 0.030f; continue; }      // 陡的面上灰站不住
		if (flat < 0.40f * all) { A.ash[me] = t - 0.030f; continue; }                    // 三四公分都不到的窄条上（绳、铁条、板头）站不住灰
		const float n = 0.72f * gn(V(x * 1.9f, 0.5f, z * 2.3f), 871) + 0.34f * gn(V(x * 5.0f, 0.5f, z * 6.0f), 872) + 0.10f * gn(V(x * 19.0f, 0.5f, z * 19.0f), 873), foot = trodden(x, z);
		const float much = (0.66f + n - 0.42f * drop * (0.6f + gn(V(x * 7.0f, 2.5f, z * 7.0f), 874)) - 1.25f * foot) * ASHY(x, z), crisp = step01(0.05f, 0.30f, gn(V(x * 2.6f, 6.5f, z * 2.6f), 877)), on = step01(0.26f, mix(0.62f, 0.32f, crisp), much), thick = 0.0100f + 0.0070f * n + 0.0030f * gn(V(x * 12.0f, 0.5f, z * 12.0f), 875);
		const float heap_ = (lean - t) * (1.0f - 0.75f * foot) * step01(-0.35f, 0.15f, gn(V(x * 3.0f, 4.5f, z * 3.0f), 876)); const float y = std::fmax(on * thick, heap_); A.ash[me] = y > 0.0018f ? t + y : t - 0.030f;
	}
}
// 这一点上头的灰面多高：四角里只认顶跟这一点差不多高的那几格，不然一口箱子的立面上会挂下一道灰帘子。返回有没有
static bool ash_at(v3 p, float& ash, float& top) {
	const auto& A = FALL; const float u = clampf((p.x - A.o.x) / A.h, 0.0f, A.nx - 1.001f), v = clampf((p.z - A.o.z) / A.h, 0.0f, A.nz - 1.001f); const int i = (int)u, k = (int)v; const float a = u - i, b = v - k, w[4] = {(1 - a) * (1 - b), a * (1 - b), (1 - a) * b, a * b}; const size_t m = (size_t)k * A.nx + i, at4[4] = {m, m + 1, m + A.nx, m + A.nx + 1};
	float sum = 0; ash = top = 0; for (int q = 0; q < 4; q++) { const float t = A.top[at4[q]]; if (p.y > t + 0.10f || p.y < t - 0.045f) continue; sum += w[q]; ash += w[q] * A.ash[at4[q]]; top += w[q] * t; }
	if (sum < 0.02f) return false;
	ash /= sum; top /= sum; return true;
}

static void build(v3 p, hit& h) {
	solid(p, h); if (h.worn > 0 && h.d < 0.004f) h.worn *= trodden(p.x, p.z);
	float a, t; if (!ash_at(p, a, t)) return;
	hit g; g.mat = ASH; g.t = p.x; g.a = p.y; g.b = p.z; g.ash = a - t; const float bare_ = h.d;
	g.d = std::fmax((p.y - a) * 0.72f, t - 0.034f - p.y); g.d = std::fmax(g.d, bare_ - (p.y - t) - 0.0020f); put(h, g);      // 底下得有东西托着，出了沿就没了，也不往侧面上挂
}

static float base(v3 p) { hit h; build(p, h); return h.d; }
extern "C" void ready() {                                         // 每回载进来先把零件摆好、灰落好（几秒）
	if (!BITS.empty()) return;
	BITS.reserve(9000); LOOSE.clear(); for (const chest& b : CHEST) if (b.k) crushed(b); else whole(b);
	more(); shelve(); ashfall();
}
extern "C" void prepare() { WHOLE = false; BIG = true; fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 1.0f); BIG = false; keep_big(G, 0.0002f, 900); }

// ==== 往下只管细处和颜色 ====
static bool EXACT = false;
static inline bool near_skin(float d) { return d < (BIG ? 3.0f * G.h : 0.150f) && d > -3.0f * G.h; }              // 绳提手离盖子最高有十二三公分
static float body(v3 p) { const float d = G.at(p); return EXACT && near_skin(d) ? base(p) : d; }

// 木头的纹、裂（跟灯和家什那一路的箱子一个做法）
static float ring_of(const hit& q, float* kn, float* rim) {
	float s = q.id * 3.71f, sd = rnd1(q.id, 903) < 0.5f ? -1.0f : 1.0f, a = q.a - 0.07f * (rnd1(q.id, 901) - 0.5f) - 0.018f * gn(V(q.t * 1.4f, s, 0.3f), 501), b = q.b - sd * (0.040f + 0.080f * rnd1(q.id, 902)) - 0.10f * (rnd1(q.id, 904) - 0.5f) * q.t - 0.018f * gn(V(q.t * 1.2f, s, 7.3f), 502), r = std::sqrt(a * a + b * b);
	r += 0.007f * gn(V(q.a * 8.0f, q.t + s, q.b * 8.0f), 503) + 0.0022f * gn(V(q.a * 24.0f, q.t * 2.8f + s, q.b * 24.0f), 504); *kn = *rim = 0;
	for (int i = 0; i < 2; i++) { if (rnd1(q.id, 910 + i) < (q.W < 0.036f ? 0.90f : 0.40f)) continue; const float tk = (rnd1(q.id, 920 + i) * 1.6f - 0.8f) * q.L, ak = (rnd1(q.id, 930 + i) - 0.5f) * 1.3f * q.W, size = 0.007f + 0.009f * rnd1(q.id, 940 + i), d = std::sqrt(sqr(q.a - ak) + sqr((q.t - tk) * 0.70f)); if (d > size * 5.0f) continue; r = mix(r, d * 0.85f, step01(size * 1.1f, size * 0.5f, d)); r += size * 0.80f * bell(d - size * 0.9f, size * 1.2f) * step01(size * 0.5f, size * 1.1f, d); *kn = std::fmax(*kn, step01(size * 1.05f, size * 0.80f, d)); *rim = std::fmax(*rim, bell(d - size, size * 0.16f)); }
	return r;
}
static inline float hard_of(float r, float w) { float f = r / w; f -= std::floor(f); return std::pow(f, 2.1f) * step01(1.0f, 0.94f, f); }
static const float RINGW = 0.0086f;
static float checks(const hit& q) {
	float c = 0;
	for (int e = 0; e < 2; e++) for (int j = 0; j < 3; j++) { const int k = 950 + e * 10 + j; if (rnd1(q.id, k) < 0.30f) continue; const float in = q.L - (e ? q.t : -q.t), reach = std::min(0.05f + 0.24f * sqr(rnd1(q.id, k + 100)), q.L * 0.9f); if (in > reach || in < -0.02f) continue; const float at = (rnd1(q.id, k + 200) - 0.5f) * 1.6f * q.W + 0.010f * gn(V(q.t * 7.0f, q.id * 2.3f, j), 961) + 0.0016f * gn(V(q.t * 38.0f, q.id * 2.3f, j), 962), open = (0.0006f + 0.0012f * rnd1(q.id, k + 300)) * (1.0f - std::fmax(in, 0.0f) / reach); c = std::fmax(c, step01(open + 0.0008f, open * 0.35f, std::fabs(q.a - at))); }
	for (int j = 0; j < 2; j++) { if (rnd1(q.id, 980 + j) < 0.45f) continue; const float t0 = (rnd1(q.id, 982 + j) * 1.3f - 0.65f) * q.L, half = (0.18f + 0.30f * rnd1(q.id, 984 + j)) * q.L, u = (q.t - t0) / half; if (std::fabs(u) > 1) continue; const float at = (rnd1(q.id, 986 + j) - 0.5f) * 1.4f * q.W + 0.012f * gn(V(q.t * 4.0f, q.id * 2.9f, j + 5), 963) + 0.0018f * gn(V(q.t * 30.0f, q.id * 2.9f, j + 5), 964), open = 0.0013f * std::sqrt(1 - u * u) * (0.6f + 0.8f * rnd1(q.id, 988 + j)); c = std::fmax(c, step01(open + 0.0008f, open * 0.3f, std::fabs(q.a - at))); }
	return c;
}
static float wood_in(const hit& q) {
	const float s = q.id * 3.71f, calm = 1.0f - 0.90f * q.worn; float kn, rim, r = ring_of(q, &kn, &rim); const float wear = (0.50f + 0.50f * step01(-0.25f, 0.35f, gn(V(q.a * 6.0f, q.t * 1.6f + s, q.b * 6.0f), 521))) * calm, R = 0.0014f * q.deep * wear * mix(1.0f, 0.35f, kn);
	float d = R * (1.0f - hard_of(r, RINGW)) + 0.30f * R * (1.0f - hard_of(r + 0.0013f, RINGW * 0.31f)) - 0.0014f * kn * calm + 0.0024f * rim * mix(0.4f, 1.0f, calm);
	d += (0.0007f * gn(V(q.a * 170.0f, q.t * 5.0f + s, q.b * 170.0f), 523) + 0.0006f * gn(V(q.a * 330.0f, q.t * 12.0f + s, q.b * 330.0f), 524)) * calm * std::fmin(q.deep + 0.2f, 1.0f);
	d += 0.0012f * q.deep * calm * step01(0.055f, 0.0f, std::fabs(gn(V(q.a * 112.0f, q.t * 2.2f + s, q.b * 112.0f), 525))) * step01(0.04f, 0.32f, gn(V(q.a * 9.0f, q.t * 2.6f + s, q.b * 9.0f), 526)) + 0.0042f * std::fmin(q.deep, 1.0f) * checks(q);
	return d;
}
static inline float lay_of(float around, float along, float r) { return std::pow(std::fabs(std::cos(around * 1.5f + along * 3.14159265f / (r * 1.75f))), 0.55f); }
static inline float rust_at(v3 p) { return step01(-0.12f, 0.22f, gn(p * 9.0f, 781) + 0.50f * gn(p * 27.0f, 782) + 0.22f * gn(p * 80.0f, 783)); }
static float iron_in(v3 p, float worn) {
	const float k = 1.0f - 0.85f * worn, r = rust_at(p), scab = gn(p * 38.0f, 753) + 0.5f * gn(p * 90.0f, 754); float d = 0.0010f * chips(p, 0.030f, 751) + r * (0.0010f * step01(-0.10f, 0.02f, scab) - 0.0006f * bell(scab + 0.05f, 0.09f)) + r * 0.0009f * step01(0.10f, 0.38f, gn(p * 150.0f, 755)); return d * k;
}
static float studs(const hit& q, float* near_) {                      // 蒙皮箱子沿边一圈泡钉：五公分一颗。返回鼓起来多少
	const float a = q.L - std::fabs(q.t), b = q.W - std::fabs(q.a), in = 0.016f, step = 0.050f; float best = 9;
	{ const float n = std::fmax(1.0f, std::floor((q.L - in) * 2 / step)), g = (q.L - in) * 2 / n, i = std::floor((q.t + q.L - in) / g + 0.5f); if (i >= 0 && i <= n) best = std::fmin(best, std::sqrt(sqr(q.t + q.L - in - i * g) + sqr(b - in))); }
	{ const float n = std::fmax(1.0f, std::floor((q.W - in) * 2 / step)), g = (q.W - in) * 2 / n, i = std::floor((q.a + q.W - in) / g + 0.5f); if (i >= 0 && i <= n) best = std::fmin(best, std::sqrt(sqr(q.a + q.W - in - i * g) + sqr(a - in))); }
	*near_ = best; return best < 0.0085f ? 0.0045f * std::sqrt(1.0f - sqr(best / 0.0085f)) : 0.0f;
}
static float hide_in(const hit& q) {
	const v3 g = V(q.t, q.a, q.b); cell w = worley(g * 150.0f + V(q.id, 0, 0), 803); const float crease = std::fabs(gn(V(g.x * 11.0f + 0.9f * gn(g * 9.0f, 804), g.y * 11.0f, g.z * 11.0f + q.id), 805));
	return 0.00035f * step01(0.16f, 0.02f, w.f2 - w.f1) + 0.0018f * step01(0.09f, 0.0f, crease) * step01(-0.05f, 0.25f, gn(g * 7.0f + V(q.id, 3, 0), 806)) + 0.0014f * gn(g * 26.0f + V(0, 0, q.id), 809);
}
static bool nailed(const hit& q) { return q.mat == HIDE && q.L > 0.12f && q.W > 0.02f && q.W < 0.9f && q.id % 1 == 0; }
static float pock(v3 p, float many, int s, float share, float* in) {
	cell c = worley(V(p.x, 0.5f * p.y, p.z) * many + V(gn(p * 30.0f, s + 1), 0, gn(p * 30.0f, s + 2)) * 0.12f, s, 0.95f); const float r = 0.22f + 0.20f * rnd(mixh(c.id + 7)), q = c.f1 / r; *in = step01(1.0f, 0.6f, q); if (rnd(c.id) > share) { *in = 0; return 0.0f; } return r / many * (0.36f * std::fmax(1.0f - q * q, 0.0f) - 0.06f * bell(q - 1.15f, 0.25f));
}
static float skin(v3 p) {
	const float d0 = G.at(p); if (!near_skin(d0)) return d0; hit q; build(p, q); float d = q.d, a, b; if (d > 0.022f || d < -0.022f) return d;
	switch (q.mat) {
	case WOOD: d += wood_in(q); break;
	case IRON: d += iron_in(p, q.worn); break;
	case ROPE: d += 0.30f * q.W * (1.0f - lay_of(q.a, q.t, q.W)) - 0.08f * q.W + 0.0006f * gn(V(q.a * 9.0f + q.t * 480.0f, q.t * 60.0f, 0.5f), 51) - 0.0010f * step01(0.52f, 0.62f, gn(p * 160.0f, 53)); break;
	case CLOTH: d += 0.0005f * gn(V(q.t * 70.0f, q.a * 330.0f, 0.5f), 771) + 0.0005f * gn(V(q.t * 330.0f, q.a * 70.0f, 4.5f), 772) + 0.0016f * gn(p * V(30, 70, 30), 775); break;
	case HIDE: d += hide_in(q); if (nailed(q)) d -= studs(q, &a); break;
	case STUFF: d += 0.0030f * gn(p * V(40, 110, 40), 801) + 0.0050f * std::fabs(gn(p * V(12, 46, 12), 802)); break;
	case ASH: d += 0.0016f * fbm(p * 15.0f, 3, 163, 0.55f) + 0.0004f * gn(p * 120.0f, 162) + step01(0.004f, 0.011f, q.ash) * step01(-0.05f, 0.30f, gn(V(p.x * 3.1f, 0.5f, p.z * 3.1f), 833)) * 0.6f * (pock(p, 17.0f, 821, 0.10f, &a) + pock(p, 34.0f, 831, 0.30f, &b)); break;
	}
	return d;
}

// 路面往下一米照常，再往下一路暗下去：下半张画要能歇眼。朝天的那几道亮不动
static float way_y(float x) { float y = TREAD[0].y; for (const tread& t : TREAD) y = mix(y, t.y, step01(t.a - 0.45f, t.a + 0.45f, x)); return y; }
static float sunk(v3 p, v3 n) { return step01(-0.95f, -2.35f, p.y - way_y(p.x)) * step01(0.80f, 0.50f, n.y); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c; hit q; build(p, q); const float s = q.id * 3.71f, up = step01(0.25f, 0.85f, n.y), hang = gn(V(p.x * 34.0f, p.y * 1.9f, p.z * 34.0f), 221), run = step01(0.55f, 1.4f, flow * (1.0f + 0.9f * hang)) * step01(0.85f, 0.4f, n.y); v3 a = V(0.3f, 0.3f, 0.3f); float rough = 0.8f, damp = 0.3f, pa, pb;
	switch (q.mat) {
	case WOOD: {
		float kn, rim, r = ring_of(q, &kn, &rim), h = hard_of(r, RINGW), h2 = hard_of(r + 0.0013f, RINGW * 0.31f), t = 0.40f * (0.52f + 0.58f * h + 0.18f * h2) * (1.0f + 0.22f * gn(V(q.a * 150.0f, q.t * 4.0f + s, q.b * 150.0f), 531) + 0.32f * fbm(V(q.a * 5.0f, q.t * 1.1f + s, q.b * 5.0f), 3, 532)) * (0.78f + 0.44f * rnd1(q.id, 991)) * q.tone;
		t = mix(t, 0.128f * (1.0f + 0.35f * h + 0.20f * fbm(V(q.a * 6.0f, q.t * 2.0f + s, q.b * 6.0f), 3, 533)), 0.75f * q.worn); cave = step01(0.12f, 0.80f, cave); t *= (1.0f + 0.60f * edge) * mix(1.0f, 0.18f, cave); a = mix(V(0.97f, 1.0f, 1.03f), V(1.14f, 1.0f, 0.82f), step01(-0.1f, 0.4f, gn(V(q.a * 4.0f, q.t * 1.7f + s, q.b * 4.0f), 533)) * 0.7f) * t; a = mix(a, a * 0.45f, kn * 0.8f + 0.5f * rim); a = mix(a, a * 0.20f, checks(q) * std::fmin(1.0f, 1.25f * q.deep));
		const float comb = gn(V(q.a * 115.0f, q.t * 2.2f + s, q.b * 115.0f), 534) + 0.6f * gn(V(q.a * 31.0f, q.t * 1.5f + s, q.b * 31.0f), 535); a = a * mix(1.0f, 0.46f + 0.10f * comb, up); a = a * (1.0f - 0.24f * step01(0.15f, 0.60f, gn(V(p.x * 17.0f, p.y * 1.3f, p.z * 17.0f), 536) + 0.35f * comb + 0.45f * gn(p * V(2.1f, 1.0f, 2.1f), 537)) * step01(0.6f, 0.1f, std::fabs(n.y))); a = a * mix(1.0f, 0.62f, run);
		rough = mix(0.86f, 0.60f, q.worn); rough = mix(rough, 0.62f + 0.22f * comb + 0.12f * h, 0.8f * up); damp = 0.25f + 0.4f * sat(flow) + 0.3f * cave - 0.3f * edge + 0.35f * up * (1.0f - 0.8f * q.worn); break; }
	case IRON: {
		const float r = rust_at(p) * (1.0f - 0.85f * q.worn), scab = gn(p * 38.0f, 753) + 0.5f * gn(p * 90.0f, 754), bk = 0.040f * (1.0f + 0.45f * gn(p * 55.0f, 784) + 0.25f * gn(p * 210.0f, 785)), rs = 0.088f * (1.0f + 0.55f * gn(p * 47.0f, 786) + 0.35f * gn(p * 170.0f, 787)) * mix(1.25f, 0.70f, step01(-0.10f, 0.05f, scab)), bright = sat(edge * 1.25f * (1.0f - 0.55f * r) + 0.55f * q.worn * (0.75f + 0.5f * gn(p * 30.0f, 788)));
		a = mix(mix(V(0.94f, 1.0f, 1.10f) * bk, V(1.90f, 1.0f, 0.55f) * rs, r), V(0.98f, 1.0f, 1.02f) * 0.21f, bright) * (mix(1.0f, 0.30f, cave) * q.tone); rough = clampf(mix(mix(0.50f, 0.86f, r), 0.34f, bright), 0.30f, 0.95f); damp = sat(0.30f + 0.45f * sat(flow) + 0.2f * cave - 0.25f * r); break; }
	case ROPE: { const float l = lay_of(q.a, q.t, q.W), w = 0.35f * sat(flow) + 0.25f * up, t = 0.420f * q.tone * (0.40f + 0.60f * l) * (1.0f + 0.22f * gn(V(q.a * 9.0f + q.t * 480.0f, q.t * 60.0f, 0.5f), 51) + 0.24f * gn(p * 24.0f, 54)) * mix(1.0f, 0.45f, cave) * mix(1.0f, 0.50f, w); a = V(1.05f, 1.0f, 0.88f) * t; rough = 0.92f; damp = 0.25f + 0.5f * w; break; }
	case CLOTH: { const float yarn = 0.5f * gn(V(q.t * 70.0f, q.a * 330.0f, 0.5f), 771) + 0.5f * gn(V(q.t * 330.0f, q.a * 70.0f, 4.5f), 772), t = 0.200f * q.tone * mix(0.40f, 1.06f, std::sqrt(sat(ao))) * (1.0f + 0.30f * fbm(p * 9.0f, 3, 795) + 0.30f * yarn) * (1.0f + 0.4f * edge) * mix(1.0f, 0.25f, cave) * mix(1.0f, 0.55f, std::fmax(run, 0.6f * up)); a = V(1.03f, 1.0f, 0.93f) * t; rough = 0.93f; damp = 0.30f; break; }      // 旧布，脏的：不能白，白布像办丧事
	case HIDE: {
		const v3 g = V(q.t, q.a, q.b); float nd = 9, sc = step01(0.14f, 0.44f, gn(p * V(13, 9, 13) + V(q.id, 0, 0), 801) + 0.5f * gn(p * V(60, 30, 60), 802) - 0.10f), t = 0.105f * q.tone * (1.0f + 0.34f * fbm(g * 6.0f + V(q.id, 0, 0), 3, 811) + 0.16f * gn(g * 60.0f, 812)) * mix(1.0f, 0.35f, cave); t *= 1.0f + 1.4f * edge + 0.9f * sc * (0.35f + 0.65f * step01(0.0f, 0.4f, edge)); if (nailed(q)) { studs(q, &nd); }
		a = V(1.10f, 1.0f, 0.86f) * t * mix(1.0f, 0.60f, std::fmax(up, 0.8f * sat(flow))); rough = mix(mix(0.54f + 0.10f * gn(g * 30.0f, 813), 0.82f, sc), 0.42f + 0.14f * gn(p * 24.0f, 814), up); damp = 0.10f + 0.45f * up + 0.4f * sat(flow); if (nd < 0.0095f) { a = V(1.05f, 1.0f, 0.9f) * (0.060f + 0.10f * sat(edge * 1.5f)); rough = 0.50f; } break; }
	case STUFF: { const float t = 0.060f * (1.0f + 0.6f * gn(p * V(30, 90, 30), 805) + 0.4f * edge) * mix(1.0f, 0.4f, cave); a = V(1.06f, 1.0f, 0.90f) * t; rough = 0.93f; damp = 0.35f; break; }
	case ASH: {
		pock(p, 17.0f, 821, 0.10f, &pa); pock(p, 34.0f, 831, 0.30f, &pb); pa *= step01(-0.05f, 0.30f, gn(V(p.x * 3.1f, 0.5f, p.z * 3.1f), 833)); pb *= step01(-0.05f, 0.30f, gn(V(p.x * 3.1f, 0.5f, p.z * 3.1f), 833)); float t = 0.177f * (1.0f + 0.30f * fbm(p * 4.0f, 3, 191) + 0.12f * gn(p * 90.0f, 192)) * (1.0f + 0.30f * edge) * mix(1.0f, 0.55f, cave) * (1.0f - 0.14f * pa - 0.08f * pb); t *= mix(0.46f, 1.0f, step01(-0.0010f, 0.0085f, q.ash + 0.002f * gn(p * 11.0f, 193)));      // 薄的地方浸透了，发黑
		t *= mix(0.62f, 1.0f, up); a = V(1.0f, 0.99f, 0.97f) * t; rough = 0.97f; damp = 0.12f + 0.10f * pa; break; }
	}
	// 灰水：顺着前脸往下淌，干了留一道道灰印子；朝天的面、缝里都蒙一层
	if (q.mat != ASH && q.mat != STUFF) {
		const float strand = step01(0.10f, 0.60f, gn(V(p.x * 13.0f + 0.8f * gn(p * V(5, 1.2f, 5), 886), p.y * 0.9f, p.z * 13.0f), 881) + 0.50f * gn(V(p.x * 47.0f, p.y * 1.7f, p.z * 47.0f), 882) + 0.55f * gn(V(p.x * 2.3f, p.y * 1.1f, p.z * 2.3f), 887)), wall = step01(0.55f, 0.15f, std::fabs(n.y)), film = 0.42f * strand * wall * (1.0f - cave) + 0.55f * up * (1.0f - q.worn) * step01(-0.25f, 0.35f, gn(p * V(7, 7, 7), 883) + 0.5f * gn(p * 23.0f, 884)) * (1.0f - 0.85f * trodden(p.x, p.z));
		const float k = film * (q.mat == IRON ? 0.6f : 1.0f); a = mix(a, V(1.0f, 0.99f, 0.97f) * (0.130f * (1.0f + 0.3f * gn(p * 60.0f, 885))), k); rough = mix(rough, 0.95f, k * 0.8f); damp = mix(damp, 0.18f, k * 0.6f);
	}
	c.alb = V(clampf(a.x, 0.010f, 0.60f), clampf(a.y, 0.010f, 0.60f), clampf(a.z, 0.010f, 0.60f)); c.rough = clampf(rough, 0.20f, 1.0f); c.damp = sat(damp);
	const float k = sunk(p, n); c.alb = c.alb * mix(1.0f, 0.24f, k); c.rough = mix(c.rough, 0.98f, k); c.damp *= mix(1.0f, 0.25f, k); return c;
}

#define grid grid_
#define settle settle_
#define look look_
#include "kernels.hpp"
#undef grid
#undef settle
#undef look
extern "C" void grid(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) { EXACT = true; grid_(ox, oy, oz, h, nx, ny, nz, out); EXACT = false; }
extern "C" void settle(int n, float* p, float* nrm, float e, int rounds) { EXACT = true; settle_(n, p, nrm, e, rounds); EXACT = false; }
extern "C" void look(int w, int h, float cx, float cy, float cz, float view, float turn, float tilt, int fine, int samples, float* out) { EXACT = !fine; look_(w, h, cx, cy, cz, view, turn, tilt, fine, samples, out); EXACT = false; }
// 网格只照大块的建（lib.py 的 thick），悬着的另外扫
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) { BIG = true; grid(ox, oy, oz, h, nx, ny, nz, out); BIG = false; }
extern "C" int tubes(float* out, int cap) {
	int n = 0;
	for (int t = 0; t < (int)LOOSE.size(); t++) for (size_t i = 0; i < LOOSE[t].p.size(); i++, n++) {
		if (!out || n >= cap) continue;
		const wisp& q = LOOSE[t]; float* o = out + n * 12; const bool flat = q.w > 1.5f * q.t;
		o[0] = (float)t; o[1] = 3; o[2] = q.torn; o[3] = flat ? 4 : q.w > 0.010f ? 6 : 4; o[4] = q.p[i].x; o[5] = q.p[i].y; o[6] = q.p[i].z; o[7] = flat ? 0.0045f : q.w; o[8] = q.s[i]; o[9] = q.n[i].x; o[10] = q.n[i].y; o[11] = q.n[i].z;
	}
	return n;
}
extern "C" void around(int n, const float* in, float* out) { for (int i = 0; i < n; i++) { const float* q = in + i * 4; const wisp& k = LOOSE[(int)q[0]]; out[i] = 1.0f / std::sqrt(sqr(std::cos(q[2]) / k.w) + sqr(std::sin(q[2]) / k.t)); } }
extern "C" void who(int n, const float* p, float* out) { for (int i = 0; i < n; i++) { hit h; build(V(p[3 * i], p[3 * i + 1], p[3 * i + 2]), h); const float o[8] = {h.d, (float)h.mat, (float)h.id, h.t, h.a, h.b, h.L, h.W}; std::copy(o, o + 8, out + 8 * i); } }      // 查一点：离多远、什么料、哪一块、在它身上的哪儿
