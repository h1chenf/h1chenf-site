// 一块一块拼的木头东西：把 boards.py 摆好的板、木头、绳子、铁件接进来，给网格要断面，给贴图一个像素一个像素地问。
// 颜色按“这块木头这些年碰过什么”来：淋得着雨的地方发灰、纹路鼓出来；躲在底下的还留着桐油的黑；钉子往下淌锈；水线上头一道白垢，底下发黑发滑。
#include "boards.hpp"
#include "boards_paint.hpp"

// ---------------- 看得见看不见：一棵盒子树，射线往里打 ----------------

struct Tree {
	struct N { v3 lo, hi; int a, n; };                                             // n > 0 是叶子，从 a 起 n 个三角；n = 0 时两个孩子在 a、a+1
	std::vector<N> t; std::vector<int> id; std::vector<v3> p, e1, e2; std::vector<int> part;
	void build(int nt, const float* w, const int* prt) {
		p.resize(nt); e1.resize(nt); e2.resize(nt); part.assign(prt, prt + nt); id.resize(nt); t.clear(); t.reserve(nt * 2 + 2);
		std::vector<v3> c(nt), lo(nt), hi(nt);
		for (int i = 0; i < nt; i++) {
			const float* q = w + i * 9; v3 A = V(q[0], q[1], q[2]), B = V(q[3], q[4], q[5]), C = V(q[6], q[7], q[8]);
			p[i] = A; e1[i] = B - A; e2[i] = C - A; id[i] = i;
			lo[i] = V(std::min({A.x, B.x, C.x}), std::min({A.y, B.y, C.y}), std::min({A.z, B.z, C.z})); hi[i] = V(std::max({A.x, B.x, C.x}), std::max({A.y, B.y, C.y}), std::max({A.z, B.z, C.z}));
			c[i] = (lo[i] + hi[i]) * 0.5f;
		}
		struct J { int node, a, n; };
		std::vector<J> todo{{0, 0, nt}};
		t.push_back({});
		while (!todo.empty()) {
			J j = todo.back(); todo.pop_back();
			v3 l = V(1e9f, 1e9f, 1e9f), h = V(-1e9f, -1e9f, -1e9f), cl = l, ch = h;
			for (int i = j.a; i < j.a + j.n; i++) {
				int k = id[i];
				l = V(std::fmin(l.x, lo[k].x), std::fmin(l.y, lo[k].y), std::fmin(l.z, lo[k].z)); h = V(std::fmax(h.x, hi[k].x), std::fmax(h.y, hi[k].y), std::fmax(h.z, hi[k].z));
				cl = V(std::fmin(cl.x, c[k].x), std::fmin(cl.y, c[k].y), std::fmin(cl.z, c[k].z)); ch = V(std::fmax(ch.x, c[k].x), std::fmax(ch.y, c[k].y), std::fmax(ch.z, c[k].z));
			}
			t[j.node].lo = l; t[j.node].hi = h;
			v3 d = ch - cl;
			if (j.n <= 4 || std::max({d.x, d.y, d.z}) < 1e-6f) { t[j.node].a = j.a; t[j.node].n = j.n; continue; }
			int ax = d.x > d.y ? (d.x > d.z ? 0 : 2) : (d.y > d.z ? 1 : 2), m = j.a + j.n / 2;
			auto key = [&](int k) { return ax == 0 ? c[k].x : ax == 1 ? c[k].y : c[k].z; };
			std::nth_element(id.begin() + j.a, id.begin() + m, id.begin() + j.a + j.n, [&](int x, int y) { return key(x) < key(y); });
			int k = (int)t.size(); t.push_back({}); t.push_back({});
			t[j.node].a = k; t[j.node].n = 0;
			todo.push_back({k, j.a, m - j.a}); todo.push_back({k + 1, m, j.a + j.n - m});
		}
	}
	// 往 d 那边看，far 以内碰到谁；返回多远，碰不到返回 far。any = 碰到就停
	float hit(v3 o, v3 d, float far, bool any, int* who = nullptr, float* bu = nullptr, float* bv = nullptr) const {
		if (t.empty()) return far;
		v3 inv = V(1 / (std::fabs(d.x) > 1e-9f ? d.x : 1e-9f), 1 / (std::fabs(d.y) > 1e-9f ? d.y : 1e-9f), 1 / (std::fabs(d.z) > 1e-9f ? d.z : 1e-9f));
		int st[64], sp = 0; st[sp++] = 0;
		float best = far;
		while (sp) {
			const N& n = t[st[--sp]];
			v3 a = (n.lo - o) * inv, b = (n.hi - o) * inv;
			float t0 = std::fmax(std::fmax(std::fmin(a.x, b.x), std::fmin(a.y, b.y)), std::fmin(a.z, b.z)), t1 = std::fmin(std::fmin(std::fmax(a.x, b.x), std::fmax(a.y, b.y)), std::fmax(a.z, b.z));
			if (t1 < std::fmax(t0, 0.0f) || t0 > best) continue;
			if (!n.n) { st[sp++] = n.a; st[sp++] = n.a + 1; continue; }
			for (int i = n.a; i < n.a + n.n; i++) {
				int k = id[i];
				v3 q = cross(d, e2[k]); float det = dot(e1[k], q);
				if (std::fabs(det) < 1e-12f) continue;
				float f = 1 / det; v3 s = o - p[k]; float u = f * dot(s, q);
				if (u < 0 || u > 1) continue;
				v3 r = cross(s, e1[k]); float v = f * dot(d, r);
				if (v < 0 || u + v > 1) continue;
				float x = f * dot(e2[k], r);
				if (x > 1e-5f && x < best) { best = x; if (who) *who = k; if (bu) { *bu = u; *bv = v; } if (any) return best; }
			}
		}
		return best;
	}
};
static Tree TREE;
static std::vector<std::vector<int>> NEAR;

extern "C" void load(int np, const Part* p, const Node* n, const Feat* f, const World* w) {
	PARTS = p; NODES = n; FEATS = f; NPART = np; W = *w;
	NEAR.assign(np, {});
	for (int i = 0; i < np; i++) for (int j = 0; j < np; j++) {
		if (i == j || p[j].kind == SHEET || p[j].kind == ROPE || p[j].kind == MAT) continue;
		const v3 &a = p[i].lo, &b = p[i].hi, &c = p[j].lo, &d = p[j].hi;
		const float m = 0.04f;
		if (a.x - m < d.x && b.x + m > c.x && a.y - m < d.y && b.y + m > c.y && a.z - m < d.z && b.z + m > c.z) NEAR[i].push_back(j);
	}
}
extern "C" void land(int part, int nx, int nz, float x0, float z0, float step, const float* h) { LAND.part = part; LAND.nx = nx; LAND.nz = nz; LAND.x0 = x0; LAND.z0 = z0; LAND.step = step; LAND.h = nx > 0 ? h : nullptr; }
extern "C" int sizes(int which) { return which == 0 ? sizeof(Part) : which == 1 ? sizeof(Node) : which == 2 ? sizeof(Feat) : sizeof(World); }
extern "C" void tree(int nt, const float* w, const int* part) { TREE.build(nt, w, part); }

// 给网格用：某一根在 s 处的断面（左右各多宽、半厚、鼓多少、四个角磨掉多少）
extern "C" void sections(int part, int n, const float* s, float* out) {
	const Part& P = PARTS[part];
	for (int i = 0; i < n; i++) { Node q = at(P, s[i]); Sec r = section(P, q, s[i]); std::memcpy(out + i * 8, &r, sizeof r); }
}
extern "C" void rims(int part, int n, const float* s, float* out) {              // 挖空的木头：两边口沿各多高（−u、+u）
	const Part& P = PARTS[part];
	for (int i = 0; i < n; i++) { float h = at(P, s[i]).hb; out[i * 2] = h - gnaw(P, s[i], -1); out[i * 2 + 1] = h - gnaw(P, s[i], 1); }
}
extern "C" void radii(int part, int n, const float* s, const float* ang, float* out) {
	const Part& P = PARTS[part];
	for (int i = 0; i < n; i++) out[i] = radius(P, at(P, s[i]), s[i], std::cos(ang[i]), std::sin(ang[i]));
}
extern "C" void ends(int part, int which, int n, const float* uv, float R, float* out) { for (int i = 0; i < n; i++) out[i] = end_off(PARTS[part], which, uv[i * 2], uv[i * 2 + 1], R); }
extern "C" void place(int part, int n, const float* suv, float* out) {
	const Part& P = PARTS[part];
	for (int i = 0; i < n; i++) { Node q = at(P, suv[i * 3]); v3 p = world(q, suv[i * 3 + 1], suv[i * 3 + 2]); std::memcpy(out + i * 3, &p, 12); }
}
extern "C" void where(int part, int n, const float* p, float* out) {
	for (int i = 0; i < n; i++) { v3 q = local(PARTS[part], V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2])); std::memcpy(out + i * 3, &q, 12); }
}
extern "C" void solid(int part, int n, const float* p, float* out) {      // 世界里几个点离这一根多远
	#pragma omp parallel for schedule(static, 256)
	for (int i = 0; i < n; i++) { v3 q = local(PARTS[part], V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2])); out[i] = base(PARTS[part], q.x, q.y, q.z); }
}

extern "C" void shape(int part, int n, const float* p, float* out) {      // 自己坐标里几个点离面多远
	#pragma omp parallel for schedule(static, 256)
	for (int i = 0; i < n; i++) out[i] = base(PARTS[part], p[i * 3], p[i * 3 + 1], p[i * 3 + 2]);
}

static inline void frame(v3 n, v3* a, v3* b) { *a = norm(std::fabs(n.y) < 0.9f ? cross(V(0, 1, 0), n) : cross(V(1, 0, 0), n)); *b = cross(n, *a); }
static float open_air(v3 p, v3 n, int rays, uint32_t seed, float far) {       // 四下里看得见多少天
	v3 a, b; frame(n, &a, &b);
	float r0 = rnd(mixh(seed)), r1 = rnd(mixh(seed + 77)), sum = 0;
	for (int i = 0; i < rays; i++) {
		float x = (i + r0) / rays, g = 6.2831853f * (i * 0.61803399f + r1), r = std::sqrt(x), z = std::sqrt(1 - x);
		v3 d = a * (r * std::cos(g)) + b * (r * std::sin(g)) + n * z;
		float t = TREE.hit(p, d, far, true);
		float g_ = d.y < -0.01f ? std::fmax(p.y - W.floor_y, 0.0f) / -d.y : 1e9f;
		sum += t >= far ? (g_ < far ? 0.62f + 0.38f * g_ / far : 1.0f) : (g_ < t ? 0.62f * mix(0.55f, 1.0f, sat(g_ / 0.15f)) : 0.55f * sqr(t / far));      // 水和泥也反一点光上来
	}
	return sum / rays;
}
static float under_rain(v3 p, v3 n, int rays, uint32_t seed) {
	float r0 = rnd(mixh(seed + 5)), sum = 0;
	for (int i = 0; i < rays; i++) {
		float g = 6.2831853f * (i * 0.61803399f + r0), r = 0.42f * std::sqrt((i + 0.5f) / rays);
		v3 d = norm(-W.rain + V(r * std::cos(g), 0, r * std::sin(g)));
		if (dot(d, n) < -0.30f) continue;
		sum += TREE.hit(p + n * 0.004f, d, 6.0f, true) >= 6.0f;
	}
	return sum / rays * mix(0.45f, 1.0f, sat(dot(n, norm(-W.rain)) * 1.4f));
}

// 哪些三角谁也看不见（夹在板缝里、压在铺板底下的）：不出网格，也不占贴图。out = 看得见几成
extern "C" void seen(int nt, const float* w, const float* nrm, int rays, float far, float* out) {
	#pragma omp parallel for schedule(dynamic, 16)
	for (int i = 0; i < nt; i++) {
		const float* q = w + i * 9; v3 A = V(q[0], q[1], q[2]), B = V(q[3], q[4], q[5]), C = V(q[6], q[7], q[8]), n = norm(cross(B - A, C - A));
		if (dot(n, V(nrm[i * 3], nrm[i * 3 + 1], nrm[i * 3 + 2])) < 0) n = -n;
		float best = 0;
		const float at_[7][2] = {{0.333f, 0.333f}, {0.08f, 0.08f}, {0.84f, 0.08f}, {0.08f, 0.84f}, {0.46f, 0.08f}, {0.08f, 0.46f}, {0.46f, 0.46f}};
		for (int k = 0; k < 7; k++) {
			v3 p = A + (B - A) * at_[k][0] + (C - A) * at_[k][1] + n * 0.0012f, a, b; frame(n, &a, &b);
			float s = 0;
			for (int r = 0; r < rays; r++) {
				float x = (r + 0.5f) / rays, g = 6.2831853f * (r * 0.61803399f + rnd1(i * 7 + k, 3)), l = std::sqrt(x), z = std::sqrt(1 - x);
				s += TREE.hit(p, a * (l * std::cos(g)) + b * (l * std::sin(g)) + n * z, far, true) >= far;
			}
			best = std::fmax(best, s / rays);
		}
		out[i] = best;
	}
}

// ---------------- 烘 ----------------

static float next_to(int part, v3 p) {                                          // 离挨着的别的木头多远
	float d = 0.2f;
	for (int j : NEAR[part]) {
		const Part& Q = PARTS[j];
		if (Q.kind == IRON || Q.kind == ROPE) continue;                          // 铁件、绳子底下不积泥
		const float m = std::fmin(d, 0.04f);
		if (p.x < Q.lo.x - m || p.y < Q.lo.y - m || p.z < Q.lo.z - m || p.x > Q.hi.x + m || p.y > Q.hi.y + m || p.z > Q.hi.z + m) continue;
		v3 q = local(Q, p);
		d = std::fmin(d, base(Q, q.x, q.y, q.z));
	}
	return d;
}

// 每个三角：uv 6 个数，哪一根，局部坐标 9 个，世界坐标 9 个，朝向 9 个，切线 12 个。out 每个像素 12 个数，和 lib.write_maps 要的一样
extern "C" void cook(int S, int fine, int nt, const float* uv, const int* part, const float* lp, const float* wp, const float* wn, const float* wt, int rays, float grow, float* out, uint8_t* mask) {
	const int G = S * fine;
	std::vector<int> tri((size_t)G * G, -1); std::vector<float> ba((size_t)G * G * 2), best((size_t)G * G, -1e9f);
	for (int t = 0; t < nt; t++) {
		const float* q = uv + t * 6;
		float ax = q[0] * G, ay = q[1] * G, bx = q[2] * G, by = q[3] * G, cx = q[4] * G, cy = q[5] * G, A = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay);
		if (std::fabs(A) < 1e-7f) continue;
		float la = std::hypot(cx - bx, cy - by), lb = std::hypot(ax - cx, ay - cy), lc = std::hypot(bx - ax, by - ay), K = std::fabs(A);
		int x0 = std::max(0, (int)(std::min({ax, bx, cx}) - grow)), x1 = std::min(G - 1, (int)(std::max({ax, bx, cx}) + grow)), y0 = std::max(0, (int)(std::min({ay, by, cy}) - grow)), y1 = std::min(G - 1, (int)(std::max({ay, by, cy}) + grow));
		for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
			float px = x + 0.5f, py = y + 0.5f, a = ((bx - px) * (cy - py) - (cx - px) * (by - py)) / A, b = ((cx - px) * (ay - py) - (ax - px) * (cy - py)) / A, c = 1 - a - b;
			float m = std::min({a * K / la, b * K / lb, c * K / lc});
			if (m < -grow) continue;
			if (m >= 0) m = 1e3f;
			size_t i = (size_t)y * G + x;
			if (m > best[i]) { best[i] = m; tri[i] = t; ba[i * 2] = a; ba[i * 2 + 1] = b; }
		}
	}
	best.clear(); best.shrink_to_fit();
	auto mixin = [](const float* a, int st, float x, float y, float z) { return V(a[0] * x + a[st] * y + a[2 * st] * z, a[1] * x + a[st + 1] * y + a[2 * st + 1] * z, a[2] * x + a[st + 2] * y + a[2 * st + 2] * z); };
	#pragma omp parallel for schedule(dynamic, 4)
	for (int Y = 0; Y < S; Y++) for (int X = 0; X < S; X++) {
		int ix[16], n = 0;
		for (int j = 0; j < fine; j++) for (int i = 0; i < fine; i++) { size_t k = (size_t)(Y * fine + j) * G + X * fine + i; if (tri[k] >= 0) ix[n++] = (int)k; }
		size_t o = (size_t)Y * S + X;
		mask[o] = n > 0;
		if (!n) continue;
		float acc[12] = {0};
		// 看天、淋雨、挨着谁：一个像素问一回就够
		int k0 = ix[n / 2], t0 = tri[k0]; float a0 = clampf(ba[(size_t)k0 * 2], 0, 1), b0 = clampf(ba[(size_t)k0 * 2 + 1], 0, 1), c0 = clampf(1 - a0 - b0, 0, 1), sm = 1 / (a0 + b0 + c0); a0 *= sm; b0 *= sm; c0 *= sm;
		v3 p0 = mixin(wp + t0 * 9, 3, a0, b0, c0), n0 = norm(mixin(wn + t0 * 9, 3, a0, b0, c0));
		uint32_t seed = hsh(X, Y, 3, 77);
		Ctx cx{};
		cx.ao = open_air(p0 + n0 * 0.0025f, n0, rays, seed, 0.9f); cx.rain = under_rain(p0, n0, std::max(6, rays / 3), seed); cx.near = next_to(part[t0], p0);
		for (int z = 0; z < n; z++) {
			size_t k = ix[z]; int t = tri[k]; float a = ba[k * 2], b = ba[k * 2 + 1], c = 1 - a - b;
			const Part& P = PARTS[part[t]];
			v3 q = mixin(lp + t * 9, 3, a, b, c), p = mixin(wp + t * 9, 3, a, b, c), N = norm(mixin(wn + t * 9, 3, a, b, c)), T = norm(mixin(wt + t * 12, 4, a, b, c));
			const float* w4 = wt + t * 12;
			v3 B = V(0, 0, 0);
			for (int g = 0; g < 3; g++) { const float *nn = wn + t * 9 + g * 3, *tt = w4 + g * 4; B = B + cross(V(nn[0], nn[1], nn[2]), V(tt[0], tt[1], tt[2])) * (tt[3] * (g == 0 ? a : g == 1 ? b : c)); }
			B = norm(B);
			float disp = 0; v3 wnrm;
			cx.p = p; cx.n = N; cx.part = part[t];
			Paint c_;
			if (P.kind == SHEET) c_ = sheet_skin(P, cx, &wnrm, &disp);
			else if (P.kind == MAT) {                                              // 篾席：顺着篾的两个方向从三角自己的坐标里反推出来
				const float *L_ = lp + t * 9, *X_ = wp + t * 9; v3 e1 = V(X_[3] - X_[0], X_[4] - X_[1], X_[5] - X_[2]), e2 = V(X_[6] - X_[0], X_[7] - X_[1], X_[8] - X_[2]);
				float a1 = L_[3] - L_[0], l1 = L_[4] - L_[1], a2 = L_[6] - L_[0], l2 = L_[7] - L_[1], det = a1 * l2 - a2 * l1; v3 Ta = V(0, 0, 0), Tl = V(0, 0, 0);
				if (std::fabs(det) > 1e-9f) { Ta = (e1 * l2 - e2 * l1) * (1 / det); Tl = (e2 * a1 - e1 * a2) * (1 / det); }
				waterlines(P, cx); cx.nd = NODES[P.n0]; c_ = mat_skin(P, cx, q, Ta, Tl, &wnrm, &disp);
			}
			else {
				Node nd = at(P, clampf(q.x, 0.0f, P.L));
				v3 nl = V(dot(N, nd.t), dot(N, nd.a), dot(N, nd.b));
				float m = 0, d = 0;
				for (int r = 0; r < 5; r++) { v3 x = q + nl * m; d = base(P, x.x, x.y, x.z); if (std::fabs(d) < 0.0002f) break; m = clampf(m - d, -0.03f, 0.03f); }
				v3 x = q + nl * m;
				float corner, te; base(P, x.x, x.y, x.z, &corner, &te);
				cx.s = x.x; cx.u = x.y; cx.v = x.z; cx.corner = corner; cx.toend = te; cx.nd = nd;
				waterlines(P, cx);
				Mark mk; float H = detail(P, x.x, x.y, x.z, cx.rain, cx.smooth, &mk);
				cx.H = H;                                                              // 苔、水洼要先知道这儿凹不凹
				const v3 k1 = V(1, -1, -1), k2 = V(-1, -1, 1), k3 = V(-1, 1, -1), k4 = V(1, 1, 1);
				auto gb = [&](v3 e, float h) { v3 y = x + e * h; return base(P, y.x, y.y, y.z); };
				auto gd = [&](v3 e, float h) { v3 y = x + e * h; return detail(P, y.x, y.y, y.z, cx.rain, cx.smooth, nullptr) + grown(P, cx, world(at(P, clampf(y.x, 0, P.L)), y.y, y.z)); };
				const float e1 = 0.0011f, e2 = 0.0008f;
				v3 g1 = (k1 * gb(k1, e1) + k2 * gb(k2, e1) + k3 * gb(k3, e1) + k4 * gb(k4, e1)) * (0.25f / e1), g2 = (k1 * gd(k1, e2) + k2 * gd(k2, e2) + k3 * gd(k3, e2) + k4 * gd(k4, e2)) * (0.25f / e2);
				v3 b1 = norm(g1), g = norm(b1 + g2);
				v3 wb = norm(nd.t * b1.x + nd.a * b1.y + nd.b * b1.z);
				wnrm = norm(nd.t * g.x + nd.a * g.y + nd.b * g.z);
				cx.H = H; cx.n = wb; cx.nd = nd;
				c_ = paint(P, mk, cx, wnrm);
				if (cx.puddle > 0) wnrm = norm(mix(wnrm, wb, cx.puddle));
				disp = m;
			}
			// 换到贴图自己的朝向里
			float det = dot(T, cross(B, N)); v3 tn;
			if (std::fabs(det) > 1e-4f) { v3 i1 = cross(B, N) * (1 / det), i2 = cross(N, T) * (1 / det), i3 = cross(T, B) * (1 / det); tn = V(dot(wnrm, i1), dot(wnrm, i2), dot(wnrm, i3)); } else tn = V(0, 0, 1);
			tn.z = std::fmax(tn.z, 0.04f); tn = norm(tn);
			const float v12[12] = {disp, tn.x, tn.y, tn.z, cx.dark, c_.alb.x, c_.alb.y, c_.alb.z, c_.rough, c_.damp, cx.rain, cx.ao};
			for (int g = 0; g < 12; g++) acc[g] += v12[g];
		}
		for (int g = 0; g < 12; g++) out[o * 12 + g] = acc[g] / n;
	}
}

// ---------------- 先看一眼：不进引擎，几秒钟一张 ----------------

extern "C" void peek(int w, int h, const float* at_, float view, float foot, float turn, float tilt, int mode, const float* nrm, const float* tuv, int ts, const float* tex, float* out) {
	const float fov = 20.0f * 0.01745329f, dist = view * 0.5f / std::tan(fov * 0.5f);
	v3 c = V(at_[0], at_[1] + view * (0.5f - foot), at_[2]), back = V(std::sin(turn) * std::cos(tilt), std::sin(tilt), std::cos(turn) * std::cos(tilt)), eye = c + back * dist;
	v3 right = norm(cross(V(0, 1, 0), back)), up = cross(back, right), sun = norm(V(0.45f, 0.55f, -0.70f));
	#pragma omp parallel for schedule(dynamic, 4)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
		float px = (x + 0.5f - w * 0.5f) / h * view, py = (h * 0.5f - y - 0.5f) / h * view;
		v3 d = norm(c + right * px + up * py - eye);
		int k = -1; float u, v, t = TREE.hit(eye, d, 1e5f, false, &k, &u, &v);
		float bg = mode == 1 ? 0.35f : 0.20f + 0.10f * (0.5f - (float)y / h);
		float* o = out + ((size_t)y * w + x);
		if (k < 0) { *o = bg; continue; }
		if (mode == 1) { *o = 0.002f; continue; }
		if (mode == 3 && tex) { const float* z = tuv + k * 6; float a = z[0] * (1 - u - v) + z[2] * u + z[4] * v, b = z[1] * (1 - u - v) + z[3] * u + z[5] * v; int i = (int)clampf(a * ts, 0, ts - 1), j = (int)clampf(b * ts, 0, ts - 1); *o = tex[(size_t)j * ts + i]; continue; }
		const float* q = nrm + k * 9; v3 n = norm(V(q[0], q[1], q[2]) * (1 - u - v) + V(q[3], q[4], q[5]) * u + V(q[6], q[7], q[8]) * v), g = norm(cross(TREE.e1[k], TREE.e2[k]));
		if (dot(g, d) > 0) { g = -g; }
		if (dot(n, d) > 0.2f) n = -n;
		float alb = 0.22f;
		if (tex && ts) { const float* z = tuv + k * 6; float a = z[0] * (1 - u - v) + z[2] * u + z[4] * v, b = z[1] * (1 - u - v) + z[3] * u + z[5] * v; int i = (int)clampf(a * ts, 0, ts - 1), j = (int)clampf(b * ts, 0, ts - 1); alb = tex[(size_t)j * ts + i]; }
		v3 p = eye + d * t + g * 0.002f;
		float lit = dot(n, sun) > 0 && TREE.hit(p, sun, 30.0f, true) >= 30.0f ? dot(n, sun) : 0.0f, sky = open_air(p, g, mode == 2 ? 24 : 10, hsh(x, y, 1, 9), 1.5f) * (0.35f + 0.65f * (0.5f + 0.5f * n.y));
		*o = alb * (2.3f * lit + 1.1f * sky);
	}
}
