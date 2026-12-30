// 树的骨头：主干和大枝照着图一个点一个点定；中枝、细枝顺着大枝自己长（往下看 grower）。
// 一股线怎么存、怎么交给 lib.py 去扫细枝，照 tubes.hpp 那套写法（tubes、around 两个出口一样），所以 make.py 不用改。
#pragma once
#include "quick.hpp"
#include <functional>

struct strand {
	std::vector<v3> p, n, k; std::vector<float> r, s, x, w;      // 位置、横着的轴、往哪走、多粗、走了多远；x = 走了几个半径远，w = 皮走了几块远（粗的地方皮块大，细的地方小）
	int kind = 0;                 // 0 = 粗的，网格照函数建；1 = 枝，2 = 梢，顺着扫
	bool torn = false;            // 头上是断的
	float till = 0;               // 粗到哪儿为止照函数建网格
	int from = -1; float born = 0;   // 从哪一股、走到哪儿长出来的
	float twist = 0;              // 纹理一米拧多少（弧度）
	int role = 0;                 // 0 干和枝，1 根，2 藤，3 断口上的木刺
	int seed = 0;
	float bulk = 1;               // 肉棱鼓多少
	float root = 0;               // 根埋在母枝里多深（母枝在那儿多粗）
	float tear = 1;               // 断头扯得多长（一般的几倍）
	bool dead = false;            // 木刺坐不实、不要了：号留着，后头的号才不会错位
	float flat = 0, turn = 0, cup = 0, face = 0;      // 扁的一条（撕下来的木片、皮）：厚是宽的几成（0 = 圆的）、一米拧多少、两边往里卷多少、起头转过去多少（弧度；0 = 侧着对镜头，1.57 = 宽面对镜头）
};
static inline float hide_scale(float r) { return std::sqrt(0.20f / std::max(r, 0.012f)); }      // 皮块多大跟着粗细走
struct scar { v3 p, n, k; float r, tall, lip, deep; };      // 掉了枝的疤、烂出来的洞：在哪、朝哪、纹理往哪走、多大、多长、唇多高、多深
static std::vector<scar> SCAR;
struct pin { float x, y, z, r; };
static std::vector<strand> T;

struct dice {                     // 一串随机数，写定了籽就每回一样
	uint32_t h;
	explicit dice(int s) : h(mixh(s * 7919 + 13)) {}
	float operator()() { h = mixh(h + 0x9e3779b9U); return rnd(h); }
	float operator()(float a, float b) { return mix(a, b, (*this)()); }
	v3 ball() { for (;;) { v3 q = V((*this)(-1, 1), (*this)(-1, 1), (*this)(-1, 1)); if (dot(q, q) < 1) return q; } }
};

static void finish(strand& q) {   // 走了多远、横着的那根轴（一路带过去不打转）
	int n = (int)q.p.size();
	q.s.assign(n, 0.0f); q.n.assign(n, V(0, 0, 1)); q.k.assign(n, V(0, 1, 0)); q.x.assign(n, 0.0f); q.w.assign(n, 0.0f);
	for (int i = 1; i < n; i++) {
		float l = len(q.p[i] - q.p[i - 1]), r = 0.5f * (q.r[i] + q.r[i - 1]);
		q.s[i] = q.s[i - 1] + l; q.x[i] = q.x[i - 1] + l / std::max(r, 0.012f); q.w[i] = q.w[i - 1] + l * hide_scale(r);
	}
	v3 k0 = norm(q.p[1] - q.p[0]);
	v3 u = norm(cross(k0, std::fabs(k0.z) < 0.9f ? V(0, 0, 1) : V(1, 0, 0)));
	for (int i = 0; i < n; i++) {
		v3 k = i && i + 1 < n ? norm(norm(q.p[i + 1] - q.p[i]) + norm(q.p[i] - q.p[i - 1])) : norm(q.p[std::min(i + 1, n - 1)] - q.p[std::max(i - 1, 0)]);
		u = norm(u - k * dot(u, k)); q.n[i] = u; q.k[i] = k;
	}
}
static float reach_thick(const strand& q, float thin) {      // 粗到哪儿
	for (size_t i = q.p.size(); i-- > 0;) if (q.r[i] >= thin) return i + 1 < q.p.size() ? q.s[i] : q.s.back() + 1.0f;
	return -1.0f;
}

static float sound(const strand& q) { return q.torn && q.till > q.s.back() ? q.s.back() - 3.6f * q.tear * q.r.back() : q.s.back() + 1.0f; }      // 走到哪儿为止是整的：粗枝的断茬要往回吃掉三四个半径，那一截上不能再长东西，长了就悬在半空

struct bend { float gnarl = 0.02f; float kink = 0.0f; bool torn = false; float thin = 0.030f; float twist = 0.6f; int role = 0; float bulk = 1.0f; float every = 0.045f; };

// 照着几个定死的点画一股：gnarl 抖多少（米），kink 弯折得多硬（0 圆弯，1 折线）
static int thread(const std::vector<pin>& c, int seed, bend o = {}) {
	strand q; q.torn = o.torn; q.twist = o.twist; q.role = o.role; q.seed = seed; q.bulk = o.bulk;
	int n = (int)c.size();
	auto P = [&](int i) { return V(c[i].x, c[i].y, c[i].z); };
	for (int i = 0; i + 1 < n; i++) {
		v3 b = P(i), e = P(i + 1), a = i ? P(i - 1) : b - (e - b), f = i + 2 < n ? P(i + 2) : e + (e - b);
		float l = len(e - b), step = std::max(o.every, 0.45f * std::min(c[i].r, c[i + 1].r));
		int m = std::max(2, (int)(l / step));
		float ta = std::sqrt(std::max(len(b - a), 1e-4f)), tb = std::sqrt(std::max(l, 1e-4f)), tc = std::sqrt(std::max(len(f - e), 1e-4f));
		v3 m1 = ((b - a) * (1 / ta) - (e - a) * (1 / (ta + tb)) + (e - b) * (1 / tb)) * tb, m2 = ((e - b) * (1 / tb) - (f - b) * (1 / (tb + tc)) + (f - e) * (1 / tc)) * tb;      // 走得匀的那种曲线，点疏密不一也不会打圈
		for (int j = 0; j < m + (i + 2 == n); j++) {
			float t = (float)j / m, t2 = t * t, t3 = t2 * t;
			v3 p = b * (2 * t3 - 3 * t2 + 1) + m1 * (t3 - 2 * t2 + t) + e * (-2 * t3 + 3 * t2) + m2 * (t3 - t2);
			p = mix(p, mix(b, e, t), o.kink);
			float r = mix(c[i].r, c[i + 1].r, t), g = o.gnarl * mix(0.5f, 1.0f, sat(r / 0.10f));
			p = p + V(gn(p * 2.3f, seed), 0.7f * gn(p * 2.3f, seed + 1), gn(p * 2.3f, seed + 2)) * g * 1.3f + V(gn(p * 6.1f, seed + 3), 0.7f * gn(p * 6.1f, seed + 4), gn(p * 6.1f, seed + 5)) * (g * 0.5f * sat(0.06f / r));      // 粗的地方别抖得碎，抖碎了纹理会打折
			q.p.push_back(p); q.r.push_back(std::fmax(r, 0.0065f));
		}
	}
	finish(q);
	q.till = o.torn && !(o.role == 2 && q.r.back() < o.thin) ? q.s.back() + 1.0f : reach_thick(q, o.thin);      // 细藤整根扫，不进网格
	q.kind = q.till < 0 ? 1 : 0;
	T.push_back(q);
	return (int)T.size() - 1;
}

// 扁的一条：撕开的木片、扯下来的皮。pin 的 r 是半边宽，flat 是厚占宽几成
static int strap(const std::vector<pin>& c, int seed, float flat, float turn = 0.0f, float cup = 0.0f, bool torn = true, int role = 0, float face = 0.0f) {
	int t = thread(c, seed, {0.010f, 0.05f, torn, 0.0f, 0.25f, role, 0.0f, 0.03f}); T[t].flat = flat; T[t].face = face; T[t].turn = turn; T[t].cup = cup; T[t].till = T[t].s.back() + 1.0f; T[t].kind = 0; return t;
}

static v3 along(const strand& q, float f, float* r = nullptr, v3* k = nullptr) {      // 走到几成的那一点
	float at = f * q.s.back(); size_t i = 1;
	while (i + 1 < q.s.size() && q.s[i] < at) i++;
	float t = sat((at - q.s[i - 1]) / std::max(q.s[i] - q.s[i - 1], 1e-6f));
	if (r) *r = mix(q.r[i - 1], q.r[i], t);
	if (k) *k = norm(q.p[i] - q.p[i - 1]);
	return mix(q.p[i - 1], q.p[i], t);
}

// 断头：顺着年轮撕成一片片竖着的薄片，有长有短，头是尖的。返回比最高的尖矮多少（几个半径）
static inline float jag_tall(float r) { return r > 0.12f ? 1.6f : r > 0.03f ? 2.6f : 2.0f; }
static inline float jag(float a, float b, float r, int seed, float tall) {
	float l = std::sqrt(a * a + b * b) + 1e-6f, th = 2.3f;
	cell c = worley(V(a / l * th, l / r * 2.6f, b / l * th), seed + 611, 0.9f), e = worley(V(a / l * th * 2.7f, l / r * 5.0f, b / l * th * 2.7f), seed + 613, 0.9f);
	float lean = 0.5f + 0.5f * (a * std::cos(seed * 1.7f) + b * std::sin(seed * 1.7f)) / r;          // 折的时候一边先断，一边连着皮扯长
	const float fine = step01(0.05f, 0.15f, r);                                                    // 细枝的断口不再往碎里分：再分就比一厘米还细，断成一截一截悬着
	return tall * (0.55f * (1.0f - sqr(rnd(c.id))) + 0.50f * (1.0f - lean) + mix(0.16f, 0.30f, fine) * c.f1 + fine * (0.22f * rnd(e.id) + 0.16f * e.f1) + (1.0f - fine) * 0.11f);
}
// 断头上支棱着的细木刺：从茬口里扎出来，顺着纹理，长短不一，根上宽、头上尖。网格做不了这么细，照细枝那样扫
static void sliver(v3 a, v3 k, float length, float r, int seed, int from = -1) {
	dice d(seed); v3 u = norm(cross(k, V(0.3f, 0.2f, 1.0f))), v = cross(k, u); float w = d(0.0f, 6.283f), bow = d(0.01f, 0.07f); v3 o = u * std::cos(w) + v * std::sin(w);
	strand q; q.seed = seed; q.kind = 2; q.role = 3; q.from = from; q.till = -1;
	for (float t : {0.0f, 0.14f, 0.40f, 0.70f, 1.0f}) { q.p.push_back(a + k * (length * t) + o * (length * bow * t * t)); q.r.push_back(std::max(r * (1.0f - 0.80f * t), 0.0050f)); }
	finish(q); T.push_back(q);
}
static void fray(int t, int n, float longest, int seed) {
	const strand q = T[t]; dice d(seed); float S = q.s.back(), r = q.r.back(); v3 k = q.k.back(), N = q.n.back(), B = cross(k, N);
	for (int i = 0; i < n; i++) {
		float w = 6.283f * (i + d(0.0f, 0.9f)) / n, l = r * d(0.40f, 0.88f), a = l * std::cos(w), b = l * std::sin(w), at = S - r * jag(a, b, r, q.seed, jag_tall(r) * q.tear);
		v3 o = along(q, std::min(at, S) / S), up = norm(k + (N * std::cos(w) + B * std::sin(w)) * d(-0.05f, 0.11f));
		float x = d(), len_ = r * mix(0.35f, 0.72f * longest, x * x);      // 顺着木头走，短的多；张得太开、太长就成了一把刺
		sliver(o + N * a + B * b - k * 0.05f, up, len_ + 0.05f, clampf(0.24f * r * d(0.7f, 1.3f), 0.0085f, 0.030f), seed * 17 + i, t);
	}
}

// 大枝上戳一截断桩：从母枝正中长出来，az 往哪边（度，0 右、90 上），dz 往前往后
static int peg(int t, float f, float az, float dz, float length, float r0, float r1, int seed, float out = 0.0f) {      // out：从芯子往外挪几成再起头（母枝劈掉了半边的时候用）
	float r; v3 p = along(T[t], f, &r), d = norm(V(std::cos(az * 0.01745329f), std::sin(az * 0.01745329f), dz)), u = norm(cross(d, V(0, 0, 1))); p = p + d * (out * r); r *= 1.0f - out;
	v3 a = p + d * (r + length * 0.45f) + u * (length * 0.07f), b = p + d * (r + length) - u * (length * 0.06f);
	int me = thread({{p.x, p.y, p.z, r0 * 1.05f}, {a.x, a.y, a.z, mix(r0, r1, 0.45f)}, {b.x, b.y, b.z, r1}}, seed, {0.010f, 0.4f, true});
	T[me].from = t; T[me].born = f * T[t].s.back(); T[me].root = r;
	if (r1 > 0.032f) fray(me, r1 > 0.050f ? 4 : 3, 1.6f, seed + 500);
	return me;
}

// ---------------- 自己长出来的枝 ----------------
// 一节一节往前长：每到一个节，挑一个空的方向拐一下，岔出去一根细的，自己也跟着细一点、往反方向让一点。粗的先长、占住地方，细的往空里填，
// 所以有粗有中有细，枝和枝不打架，中间透得出天。风一直往一边拽，越细拽得越动。长完再折：折了的头是断的，掉了的留一小截桩。

struct habit {
	v3 pull = {0, 0, 0}; float drag = 0.30f;                                    // 风往哪边拽、细的拽得多动
	float ang0 = 34, ang1 = 64;                                                 // 岔开多少度
	float gap = 0.135f, kink = 0.34f;                                           // 一节多长（粗 2 厘米的枝）、每节拐多少
	float side = 0.66f, thin0 = 0.46f, thin1 = 0.80f, expo = 2.25f;             // 一节上岔一根的机会、岔出去的有母枝几成粗、粗细怎么分
	float longy = 1.0f;                                                         // 比一般的长多少
	float tip = 0.0066f, room = 0.085f, flat = 0.75f;                           // 梢多粗、枝和枝至少隔多远（正面看）、前后岔开得多不多
	float snap = 0.34f, lost = 0.16f, stub = 0.22f;                             // 折了几成、整根掉了几成、只剩小桩几成
	float thin = 0.030f;                                                        // 比这粗的进网格
	std::function<float(v3)> in;                                                // 树冠多大（0 = 出去了）
	float wig = 0.05f;                                                          // 两节中间扭多少（根扭得厉害）
	int seed = 1, role = 0;                                                     // role 1 = 长的是根
};

static void simplify(std::vector<v3>& p, std::vector<float>& r, float tol, float longest) {      // 直的地方少放点，面数省给弯的地方
	int n = (int)p.size();
	std::vector<char> keep(n, 0); keep[0] = keep[n - 1] = 1;
	std::vector<std::pair<int, int>> todo{{0, n - 1}};
	while (!todo.empty()) {
		auto [a, b] = todo.back(); todo.pop_back();
		if (b - a < 2) continue;
		float worst = 0; int at = -1;
		for (int i = a + 1; i < b; i++) {
			v3 ba = p[b] - p[a]; float t = sat(dot(p[i] - p[a], ba) / std::max(dot(ba, ba), 1e-9f));
			float d = len(p[i] - p[a] - ba * t) + 0.5f * std::fabs(r[i] - mix(r[a], r[b], t));
			if (d > worst) { worst = d; at = i; }
		}
		if (worst > tol + 0.10f * r[at] || len(p[b] - p[a]) > longest) { if (worst <= 1e-6f) at = (a + b) / 2; keep[at] = 1; todo.push_back({a, at}); todo.push_back({at, b}); }
	}
	std::vector<v3> P; std::vector<float> R;
	for (int i = 0; i < n; i++) if (keep[i]) { P.push_back(p[i]); R.push_back(r[i]); }
	p.swap(P); r.swap(R);
}

static void ease(std::vector<v3>& p, std::vector<float>& r) {      // 折得硬的地方磨圆一点：一个点换成两个。细梢不管
	std::vector<v3> P{p[0]}; std::vector<float> R{r[0]};
	for (size_t i = 1; i + 1 < p.size(); i++) {
		v3 a = p[i - 1] - p[i], b = p[i + 1] - p[i]; float la = len(a), lb = len(b), hard = 1.0f + dot(a, b) / std::max(la * lb, 1e-9f), c = std::min(0.32f * std::min(la, lb), 1.8f * r[i]);
		if (r[i] < 0.0115f || hard < 0.045f) { P.push_back(p[i]); R.push_back(r[i]); continue; }
		P.push_back(p[i] + a * (c / la)); R.push_back(mix(r[i], r[i - 1], c / la));
		P.push_back(p[i] + b * (c / lb)); R.push_back(mix(r[i], r[i + 1], c / lb));
	}
	P.push_back(p.back()); R.push_back(r.back()); p.swap(P); r.swap(R);
}

struct grower {
	habit h; dice roll;
	struct mark { v3 p; int who; };
	std::vector<mark> near_;                                                    // 占了的地方
	struct shoot { v3 p, d; float r, room; int up; float born; int side, order; };
	std::vector<shoot> todo;
	explicit grower(const habit& h_) : h(h_), roll(h_.seed) {
		for (int t = 0; t < (int)T.size(); t++) claim(T[t].p, t);
	}
	void claim(const std::vector<v3>& p, int who) { for (size_t i = 0; i < p.size(); i++) { near_.push_back({p[i], who}); if (i + 1 < p.size() && len(p[i + 1] - p[i]) > 0.07f) near_.push_back({(p[i] + p[i + 1]) * 0.5f, who}); } }
	float open(v3 p, int me, int mom, v3 root) const {                          // 离别的枝多远（前后的只算一半：从正面看不打架就行）
		float m = 9.0f;
		for (const mark& q : near_) {
			if (q.who == me) continue;
			v3 e = q.p - p; float d = std::sqrt(e.x * e.x + e.y * e.y + 0.22f * e.z * e.z);
			if (q.who == mom) d += 0.6f * std::max(0.16f - len(q.p - root), 0.0f);
			m = std::min(m, d);
		}
		return m;
	}
	// 沿着一股已经有的大枝抽枝：every = 隔多远一根，ratio = 有母枝几成粗，lean = 顺着枝头歪多少
	void dress(int t, float f0, float f1, float every, float ratio0, float ratio1, float bias_up = 0.0f) {
		const strand q = T[t]; float L = q.s.back(), at = f0 * L + roll(0.0f, every), stop = std::min(f1 * L, sound(q)); int s = roll() < 0.5f ? -1 : 1;
		while (at < stop) {
			float r; v3 k; v3 p = along(q, at / L, &r, &k);
			float rs = r * roll(ratio0, ratio1);
			v3 o = norm(cross(k, V(0, 0, 1))) * (float)s;
			if (o.y * (float)1 < 0 && roll() < bias_up) { o = -o; }
			o = norm(o + V(0, 0, roll(-0.9f, 0.9f)) * h.flat);
			float a = roll(h.ang0, h.ang1) * 0.01745329f;
			todo.push_back({p, norm(k * std::cos(a) + o * std::sin(a)), std::min(rs, r * 0.85f), r, t, at, s, 1});
			s = -s; at += every * roll(0.6f, 1.5f);
		}
	}
	void lead(int t) {                                                          // 大枝的头接着往前长
		const strand& q = T[t]; v3 k = norm(q.p.back() - q.p[q.p.size() - 2]);
		if (q.torn) return;                                                        // 断了的头长不出东西来
		todo.push_back({q.p.back(), k, q.r.back() * 0.96f, 0.0f, t, q.s.back(), 1, 1});
	}
	void run() {
		int made = 0;
		while (!todo.empty()) {
			size_t w = 0; for (size_t i = 1; i < todo.size(); i++) if (todo[i].r > todo[w].r) w = i;      // 粗的先长
			shoot j = todo[w]; todo.erase(todo.begin() + w);
			if (j.r < h.tip * 0.96f) continue;
			int me = (int)T.size();
			if (j.room > 0 && roll() < h.lost * (j.r < 0.014f ? 1.3f : 0.6f)) {                   // 整根掉了，母枝上留个疤
				if (j.room > 0.035f && j.r > 0.012f) { v3 k = V(0, 1, 0); const strand& m = T[j.up]; for (size_t z = 1; z < m.s.size(); z++) if (m.s[z] >= j.born) { k = norm(m.p[z] - m.p[z - 1]); break; }
					v3 o = norm(j.d - k * dot(j.d, k)); SCAR.push_back({j.p + o * (j.room * 0.96f), o, k, std::min(j.r * 1.25f, 0.6f * j.room), 1.35f, 0.006f + 0.15f * j.r, j.r * roll(0.5f, 1.6f)}); }
				continue;
			}
			bool stub = j.room > 0 && roll() < h.stub * (j.r < 0.013f ? 1.0f : 0.45f);
			std::vector<v3> p{j.p}; std::vector<float> r{j.r};
			v3 d = j.d; float R = j.r, gone = 0;
			float want = h.longy * 0.60f * std::pow(j.r / 0.012f, 0.95f) * roll(0.70f, 1.30f);
			bool torn = false; int s = j.side;
			std::vector<shoot> kids; std::vector<int> kid_at;
			if (stub) { want = j.r * roll(2.5f, 6.0f) + j.room; torn = true; }
			if (j.room > 0) { gone = -j.room; }
			for (int i = 0; i < 60; i++) {
				float g = h.gap * std::sqrt(R / 0.010f) * roll(0.70f, 1.35f);
				if (i == 0 && j.room > 0) g = std::max(g * 0.8f, j.room * 1.25f);
				if (stub) g = std::max(want * 0.5f, 0.02f);
				v3 best = d; float top = -1e9f;
				for (int c = 0; c < 14; c++) {
					v3 b = roll.ball(); b.z *= h.flat;
					v3 q = norm(d + b * (c ? h.kink * 1.5f : 0.0f) + h.pull * (h.drag * sat(1.25f - R / 0.045f)));
					v3 e = p.back() + q * g;
					float o = open(e, me, j.up, j.p), o2 = open(p.back() + q * (g * 0.55f), me, j.up, j.p);
					float v = 1.3f * std::min(std::min(o, o2), h.room * 1.7f) / h.room + 0.8f * dot(q, d) + 0.35f * roll() - (h.in && h.in(e) <= 0 ? 2.5f : 0.0f);
					if (v > top) { top = v; best = q; }
				}
				v3 e = p.back() + best * g;
				float o = open(e, me, j.up, j.p);
				if (i > 0 && o < h.room * 0.42f) { torn = R > 0.0085f; break; }                   // 没地方了
				if (i > 1 && h.in && h.in(e) <= 0) break;
				d = best; p.push_back(e); gone += g;
				float R2 = std::max(R * (1.0f - 0.05f * g / 0.1f), h.tip);
				if (stub && gone >= want) { r.push_back(R2 * 0.92f); break; }
				if (gone >= want) { torn = R2 > 0.0105f; r.push_back(std::max(R2 * 0.85f, h.tip * 0.96f)); break; }
				if (!stub && gone > 0.02f && want - gone > 1.2f * g && roll() < h.side * (R2 < h.tip * 1.25f ? 0.45f : 1.0f)) {      // 岔一根。快到头了不岔，不然梢上全是十字、丁字，像刺
					float rs = R2 * roll(h.thin0, h.thin1);
					v3 u = norm(cross(d, V(0, 0, 1))) * (float)s;
					u = norm(u + V(0, 0, roll(-1.0f, 1.0f)) * h.flat);
					float a = roll(h.ang0, h.ang1) * 0.01745329f * mix(0.72f, 1.0f, sat((rs - h.tip) / (0.6f * h.tip)));      // 越细岔得越窄
					v3 k = norm(d * std::cos(a) + u * std::sin(a));
					if (rs < h.tip) rs = h.tip * roll(0.97f, 1.10f);
					kids.push_back({e, k, rs, R2, me, 0, -s, j.order + 1}); kid_at.push_back((int)p.size() - 1);
					float rest = std::pow(R2, h.expo) - 0.85f * std::pow(rs, h.expo);
					R2 = std::max(std::pow(std::max(rest, 0.0f), 1.0f / h.expo), R2 * 0.60f);
					d = norm(d - u * (0.42f * std::sin(a) * rs / R2));
					s = -s;
				}
				R = std::max(R2, h.tip * 0.96f); r.push_back(R);
			}
			while (r.size() < p.size()) r.push_back(std::max(r.back() * 0.9f, h.tip * 0.96f));
			int n = (int)p.size();
			if (n < 2) continue;
			bool cut_off = false;
			if (!stub && n > 4 && roll() < h.snap) {                                               // 折了
				int cut = 2 + (int)(roll() * (n - 3)); p.resize(cut + 1); r.resize(cut + 1); torn = r.back() > 0.0085f; n = cut + 1; cut_off = true;
				float back = roll(0.2f, 0.8f); p[cut] = mix(p[cut - 1], p[cut], back);
			}
			strand q; q.torn = torn; q.from = j.up; q.born = j.born; q.twist = roll() < 0.5f ? -0.9f : 0.9f; q.seed = h.seed * 131 + made; q.root = j.room; q.role = h.role;
			// 节和节之间不是直的：插一个点，稍微弯一点
			std::vector<v3> P; std::vector<float> Q;
			for (int i = 0; i < n; i++) {
				P.push_back(p[i]); Q.push_back(r[i]);
				if (i + 1 < n && len(p[i + 1] - p[i]) > 0.09f) { float g = len(p[i + 1] - p[i]); v3 b = roll.ball(); v3 in = i ? norm(p[i] - p[i - 1]) : norm(p[1] - p[0]); P.push_back((p[i] + p[i + 1]) * 0.5f + (in - norm(p[i + 1] - p[i])) * (g * 0.14f) + b * (g * h.wig)); Q.push_back(mix(r[i], r[i + 1], 0.45f)); }
			}
			std::vector<v3> whole = P;
			simplify(P, Q, Q[0] < 0.0115f ? 0.0045f : 0.0030f, 0.30f); ease(P, Q);
			q.p = P; q.r = Q; finish(q);
			q.till = reach_thick(q, h.thin);
			if (torn && q.r.back() >= h.thin) q.till = q.s.back() + 1.0f;
			q.kind = q.till > 0 ? 0 : (q.r[0] < 0.0105f ? 2 : 1);
			T.push_back(q); claim(whole, me); made++;
			if (j.room == 0 && j.up >= 0) {                                                        // 接着大枝的头长的：大枝自己那个尖顺着新枝弯进去藏起来，不然拐弯的地方戳出一根刺
				strand& m = T[j.up]; float e = m.r.back(); m.p.push_back(m.p.back() + norm(q.p[1] - q.p[0]) * (1.3f * e)); m.r.push_back(0.5f * e); float keep = m.till; finish(m); m.till = keep;
			}
			for (size_t i = 0; i < kids.size(); i++) if (kid_at[i] < n - (torn || cut_off ? 1 : 0)) {
				kids[i].born = 0; float b = 1e9f;
				for (size_t z = 0; z < q.p.size(); z++) { float e = len(q.p[z] - kids[i].p); if (e < b) { b = e; kids[i].born = q.s[z]; } }
				if (kids[i].born < sound(q)) todo.push_back(kids[i]);
			}
		}
	}
};

// ---------------- 给 Python 用（跟 tubes.hpp 一样的出口） ----------------
static int plant(int seed);                                  // 每件自己写：照图放大枝、撒光点
static void hash_all(const box& b); static float body(v3 p);      // 都在 deadwood.hpp 里
extern "C" void replant(int seed) { T.clear(); SCAR.clear(); plant(seed); hash_all(BOX); }      // 挑籽的时候用
static float off(const strand& q, v3 p) {                    // 离一股的面多远
	float m = 9.0f;
	for (size_t i = 0; i + 1 < q.p.size(); i++) { v3 a = q.p[i], d = q.p[i + 1] - a; float t = sat(dot(p - a, d) / std::max(dot(d, d), 1e-12f)); m = std::min(m, len(p - a - d * t) - mix(q.r[i], q.r[i + 1], t)); }
	return m;
}
static std::vector<int> ID;                                  // 交出去的第几股 → T 里的第几股（不要了的木刺跳过去）
extern "C" void kin(int t, float* o) { const strand& q = T[ID[t]]; int up = -1; if (q.from >= 0) for (int i = 0; i < (int)ID.size(); i++) if (ID[i] == q.from) up = i; o[0] = (float)up; o[1] = q.born; o[2] = (float)q.kind; o[3] = q.torn; o[4] = q.till; o[5] = q.s.back(); o[6] = q.r[0]; o[7] = q.r.back(); }      // 自检用：从哪一股、走到哪儿长出来的
extern "C" int tubes(float* out, int cap) {                 // 一行一个点：第几股、哪种、断没断、从多远起扫、位置 3、粗、走了多远、横轴 3
	int n = 0;
	auto put = [&](int t, v3 p, float r, float s, v3 u) {
		if (out && n < cap) { const strand& q = T[t]; float* o = out + n * 12; o[0] = (float)ID.size() - 1.0f; o[1] = (float)q.kind; o[2] = q.torn; o[3] = q.till; o[4] = p.x; o[5] = p.y; o[6] = p.z; o[7] = r; o[8] = s; o[9] = u.x; o[10] = u.y; o[11] = u.z; }
		n++;
	};
	ID.clear();
	for (int t = 0; t < (int)T.size(); t++) {
		const strand& q = T[t]; int m = (int)q.p.size(); if (q.dead) continue;
		ID.push_back(t);
		for (int i = 0; i < m; i++) {
			float r = q.r[i];
			if (q.kind && i && q.from >= 0 && off(T[q.from], q.p[i]) > -0.3f * r) r = clampf(-body(q.p[i]) / 1.30f, r, 1.45f * r);      // lib.py 看这一点深不深，深的当作埋在母枝里丢掉。已经出来了的别让它丢：粗一点点
			if (!q.torn && i && i + 1 == m) {                             // 梢头：lib.py 会从倒数第二个点一路收尖，最后一节长的话半截都细得断成点。离头两厘米再垫一个点，只收最后那一点
				const float l = len(q.p[i] - q.p[i - 1]); if (l > 0.045f) { const float f = 1.0f - 0.020f / l; put(t, mix(q.p[i - 1], q.p[i], f), std::max(r, mix(q.r[i - 1], q.r[i], f)), mix(q.s[i - 1], q.s[i], f), q.n[i]); }
			}
			put(t, q.p[i], r, q.s[i], q.n[i]);
			// 粗股露在外头的那截细尾巴，lib.py 会隔一个点丢一个：这里每两点中间垫一个，丢的就是垫的，弯和岔口不会跑
			if (q.kind == 0 && i + 1 < m && q.s[i] > q.till + 0.05f) put(t, (q.p[i] + q.p[i + 1]) * 0.5f, 0.5f * (q.r[i] + q.r[i + 1]), 0.5f * (q.s[i] + q.s[i + 1]), norm(q.n[i] + q.n[i + 1]));
		}
		if (q.torn && q.till < q.s.back() && q.r.back() > 0.012f) {      // 断头是斜着的一个面，不是一根刺
			float r = q.r.back(), a = q.seed * 1.9f; v3 k = q.k.back(), u = q.n.back(), v = cross(k, u), o = u * std::cos(a) + v * std::sin(a);
			v3 e = q.p.back() + k * (r * 0.55f) + o * (r * 0.42f);
			if (q.kind == 0) put(t, (q.p.back() + e) * 0.5f, r * 0.8f, q.s.back() + r * 0.27f, u);
			put(t, e, r * 0.46f, q.s.back() + r * 0.55f, u);
		}
	}
	return n;
}
