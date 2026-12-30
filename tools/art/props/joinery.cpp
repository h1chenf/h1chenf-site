// joinery.hpp 接到 Python 的那一头：一根料问形状、整件东西攒成一格一格的远近（量挤在一起的地方多暗、哪儿淋得着雨）、一根根烘贴图、烘麻绳的长条。
#include "core.hpp"
#include "joinery.hpp"

static box BOX = {{-1, -1, -1}, {1, 1, 1}};
static float GROUND = -1e9f;                                                               // 地在多高，没有地就很低
#define FLOOR_Y GROUND
struct lattice3 {                                                                          // 整件东西的远近，粗格子，远的地方只记“远”
	v3 o{}; float h = 0.016f, far = 0.16f; int nx = 0, ny = 0, nz = 0; std::vector<float> a;
	float at(v3 p) const {
		float x = (p.x - o.x) / h, y = (p.y - o.y) / h, z = (p.z - o.z) / h;
		int i = (int)std::floor(x), j = (int)std::floor(y), k = (int)std::floor(z);
		if (i < 0 || j < 0 || k < 0 || i + 1 >= nx || j + 1 >= ny || k + 1 >= nz) return far;
		float u = x - i, v = y - j, w = z - k; const float* q = &a[((size_t)k * ny + j) * nx + i]; size_t dy = nx, dz = (size_t)nx * ny;
		return mix(mix(mix(q[0], q[1], u), mix(q[dy], q[dy + 1], u), v), mix(mix(q[dz], q[dz + 1], u), mix(q[dz + dy], q[dz + dy + 1], u), v), w);
	}
};
static lattice3 ALL;
static float body(v3 p) { return ALL.at(p); }
static float skin(v3 p) { return ALL.at(p); }
static Paint paint(v3, v3, float, float, float, float) { return {{0.30f, 0.29f, 0.27f}, 0.85f, 0.3f}; }
#include "kernels.hpp"

extern "C" int widths(int* a) { a[0] = sizeof(Timber) / 4; a[1] = sizeof(Feat) / 4; a[2] = sizeof(Cord) / 4; return 3; }
extern "C" void parts(int nw, const float* w, int nf, const float* f) {
	WOOD.resize(nw); std::memcpy((void*)WOOD.data(), w, sizeof(Timber) * nw);
	FEAT.resize(nf + 1); std::memcpy((void*)FEAT.data(), f, sizeof(Feat) * nf);
}
extern "C" void hair(float x) { HAIR = x; }
extern "C" void part_grid(int i, const float* o, const float* h, const int* n, float* out) {      // t 走得最快
	const Timber& w = WOOD[i];
	#pragma omp parallel for schedule(dynamic, 2)
	for (int c = 0; c < n[2]; c++) for (int b = 0; b < n[1]; b++) for (int a = 0; a < n[0]; a++)
		out[((size_t)c * n[1] + b) * n[0] + a] = timber(w, {o[0] + a * h[0], o[1] + b * h[1], o[2] + c * h[2]});
}
extern "C" void part_out(int i, int n, const float* p, float* out) {
	for (int k = 0; k < n; k++) { v3 q = leave(WOOD[i], {p[k * 3], p[k * 3 + 1], p[k * 3 + 2]}); out[k * 3] = q.x; out[k * 3 + 1] = q.y; out[k * 3 + 2] = q.z; }
}
extern "C" void part_in(int i, int n, const float* p, float* out) {
	for (int k = 0; k < n; k++) { tim q = enter(WOOD[i], V(p[k * 3], p[k * 3 + 1], p[k * 3 + 2])); out[k * 3] = q.t; out[k * 3 + 1] = q.a; out[k * 3 + 2] = q.b; }
}
extern "C" void part_ask(int i, int n, const float* p, float* out) {                          // 外头的点，离这根料的面多远
	#pragma omp parallel for schedule(static, 256)
	for (int k = 0; k < n; k++) out[k] = timber(WOOD[i], enter(WOOD[i], V(p[k * 3], p[k * 3 + 1], p[k * 3 + 2])));
}

// ---------------- 攒成一整件 ----------------

extern "C" void gather(const float* lo, const float* hi, float h, float ground, int nseg, const float* seg) {      // seg 每段：两头的位置和粗细，8 个数
	ALL.o = V(lo[0], lo[1], lo[2]); ALL.h = h; GROUND = ground; BOX = {V(lo[0], lo[1], lo[2]), V(hi[0], hi[1], hi[2])};
	ALL.nx = (int)std::ceil((hi[0] - lo[0]) / h) + 1; ALL.ny = (int)std::ceil((hi[1] - lo[1]) / h) + 1; ALL.nz = (int)std::ceil((hi[2] - lo[2]) / h) + 1;
	ALL.a.assign((size_t)ALL.nx * ALL.ny * ALL.nz, ALL.far);
	const float F = ALL.far;
	auto span = [&](float a, float b, float o, int n, int& i, int& j) { i = std::max(0, (int)std::floor((a - F - o) / h)); j = std::min(n - 1, (int)std::ceil((b + F - o) / h)); };
	#pragma omp parallel for schedule(dynamic, 1)
	for (int z = 0; z < ALL.nz; z++) {                                                      // 一层一层来，各写各的，不打架
		float Z = ALL.o.z + z * h;
		for (const Timber& w : WOOD) {
			float ra = std::fabs(w.ha) * std::fmax(1.0f, w.sa) * (1.3f + 1.7f * w.flare) + std::fabs(w.bowa) + std::fabs(w.wava) + 0.02f, rb = std::fabs(w.hb) * std::fmax(1.0f, w.sb) * (1.3f + 1.7f * w.flare) + std::fabs(w.bowb) + std::fabs(w.wavb) + std::fabs(w.cup) + 0.02f;
			float e0 = w.e0 == 3 ? w.x0 : 0.02f, e1 = w.e1 == 3 ? w.x1 : 0.02f;
			if ((int)w.kind == 4) { ra *= 1.25f; rb *= 1.25f; e0 = e1 = 0.24f * w.L; }
			float r = std::sqrt(ra * ra + rb * rb);
			v3 a = w.O - w.T * e0, b = w.O + w.T * (w.L + e1);
			if (Z < std::fmin(a.z, b.z) - r - F || Z > std::fmax(a.z, b.z) + r + F) continue;
			int x0, x1, y0, y1; span(std::fmin(a.x, b.x) - r, std::fmax(a.x, b.x) + r, ALL.o.x, ALL.nx, x0, x1); span(std::fmin(a.y, b.y) - r, std::fmax(a.y, b.y) + r, ALL.o.y, ALL.ny, y0, y1);
			for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
				v3 p = V(ALL.o.x + x * h, ALL.o.y + y * h, Z), e = p - w.O;
				float t = dot(e, w.T); if (t < -e0 - F || t > w.L + e1 + F) continue;
				if (std::fabs(dot(e, w.A)) > ra + F || std::fabs(dot(e, w.B)) > rb + F) continue;
				float& c = ALL.a[((size_t)z * ALL.ny + y) * ALL.nx + x];
				c = std::fmin(c, timber(w, enter(w, p)));
			}
		}
		for (int s = 0; s < nseg; s++) {
			const float* q = seg + s * 8; float r = std::fmax(q[3], q[7]);
			if (Z < std::fmin(q[2], q[6]) - r - F || Z > std::fmax(q[2], q[6]) + r + F) continue;
			int x0, x1, y0, y1; span(std::fmin(q[0], q[4]) - r, std::fmax(q[0], q[4]) + r, ALL.o.x, ALL.nx, x0, x1); span(std::fmin(q[1], q[5]) - r, std::fmax(q[1], q[5]) + r, ALL.o.y, ALL.ny, y0, y1);
			for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
				float& c = ALL.a[((size_t)z * ALL.ny + y) * ALL.nx + x];
				c = std::fmin(c, ::seg(V(ALL.o.x + x * h, ALL.o.y + y * h, Z), V(q[0], q[1], q[2]), V(q[4], q[5], q[6]), q[3], q[7]));
			}
		}
	}
}
extern "C" void inside(int n, const float* p, float* out) {                                   // 整件里头，这几个点离面多远（负的是埋在里头）
	#pragma omp parallel for schedule(static, 512)
	for (int i = 0; i < n; i++) out[i] = ALL.at(V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]));
}
static float rained(v3 p, uint32_t seed) {                                                  // 雨从右上方斜着来，淋得着几成
	float s = 0;
	for (int i = 0; i < 5; i++) {
		v3 d = norm(V(0.22f + 0.22f * (rnd(mixh(seed + i * 7)) - 0.5f), 1.0f, 0.26f * (rnd(mixh(seed + i * 13 + 5)) - 0.5f)));
		float t = 0.02f; bool hit = false;
		while (t < 2.2f) { float h = ALL.at(p + d * t); if (h < 0.004f) { hit = true; break; } t += std::max(h * 0.85f, 0.012f); }
		s += hit ? 0.0f : 0.2f;
	}
	return s;
}
extern "C" void sky(int n, const float* p, const float* nn, float start, int rays, float reach, float* out) {      // 外头随便几个点：看得见多少天、淋得着几成雨
	#pragma omp parallel for schedule(dynamic, 64)
	for (int i = 0; i < n; i++) {
		v3 a = V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]), d = norm(V(nn[i * 3], nn[i * 3 + 1], nn[i * 3 + 2]));
		out[i * 2] = open_sky(a + d * start, d, rays, reach, mixh(i), body, 0.012f); out[i * 2 + 1] = rained(a + d * start, mixh(i + 99));
	}
}

// ---------------- 烘 ----------------

struct Skin { const Timber& w; float operator()(v3 q) const { return timber_skin(w, {q.x, q.y, q.z}); } };
static v3 grad3(const Skin& f, v3 p, float e) {
	const v3 a = V(1, -1, -1), b = V(-1, -1, 1), c = V(-1, 1, -1), d = V(1, 1, 1);
	return norm(a * f(p + a * e) + b * f(p + b * e) + c * f(p + c * e) + d * f(p + d * e));
}
// given 有的话，缝暗、淋雨、凹、凸不再量，直接用给的（一格里四个小像素只量一个，快一倍多）；share 把量到的交出去。
// who 是哪根料；p、nn 是低面上的位置和朝向，都在那根料自己的坐标里。out 12 个数：位置差、朝向（外头的）、缝暗、颜色 3、糙、湿、淋雨、凹
extern "C" void part_bake(int n, const int* who, const float* p, const float* nn, float reach0, float eps, int rays, float ao_reach, const float* given, float* share, float* out) {
	#pragma omp parallel for schedule(dynamic, 256)
	for (int i = 0; i < n; i++) {
		const Timber& w = WOOD[who[i]]; Skin f{w}; const float reach = reach0 * ((int)w.kind == 4 ? 2.4f : 1.0f);      // 石头减面减得狠，离真的面远一些
		v3 a = V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]), d = norm(V(nn[i * 3], nn[i * 3 + 1], nn[i * 3 + 2]));
		float t = reach; bool hit = false;
		for (int s = 0; s < 40; s++) { float h = f(a + d * t); if (h < eps * 0.25f) { hit = true; break; } t -= std::max(h * 0.8f, eps * 0.4f); if (t < -reach) break; }
		if (!hit) t = -clampf(timber(w, {a.x, a.y, a.z}), -reach, reach);
		v3 q = a + d * t, g = grad3(f, q, eps);
		if (dot(g, d) < 0.05f) g = norm(g + d * (0.05f - dot(g, d)));
		tim at{q.x, q.y, q.z}; v3 P = leave(w, at), G = leave_dir(w, at, g), D = leave_dir(w, at, d);
		float ao, wet, cave, edge;
		if (given) { const float* k = given + (size_t)i * 4; ao = k[0]; wet = k[1]; cave = k[2]; edge = k[3]; }      // 旁边那个像素量过了，拿来用
		else {
			float cv[3]; const float rr[3] = {0.004f, 0.012f, 0.034f};
			v3 tx = norm(std::fabs(g.y) < 0.9f ? cross(g, V(0, 1, 0)) : cross(g, V(1, 0, 0))), bx = cross(g, tx);
			for (int k = 0; k < 3; k++) cv[k] = (f(q + tx * rr[k]) + f(q - tx * rr[k]) + f(q + bx * rr[k]) + f(q - bx * rr[k])) * 0.25f / rr[k];
			cave = sat(sat(-cv[0] * 2.2f) * 0.35f + sat(-cv[1] * 2.6f) * 0.45f + sat(-cv[2] * 2.4f) * 0.40f); edge = sat(sat(cv[0] * 1.6f) * 0.40f + sat(cv[1] * 1.7f) * 0.45f + sat(cv[2] * 1.2f) * 0.35f);
			ao = open_sky(P + D * 0.016f, norm(G + D), rays, ao_reach, mixh(i), body, 0.012f); wet = rained(P + D * 0.018f, mixh(i + 77));
		}
		if (share) { float* k = share + (size_t)i * 4; k[0] = ao; k[1] = wet; k[2] = cave; k[3] = edge; }
		Paint c = timber_paint(w, at, P, G, ao, cave, edge);
		c.damp = sat(c.damp * mix(0.70f, 1.10f, wet) + 0.12f * wet * step01(0.2f, 0.9f, G.y));
		float* o = out + (size_t)i * 12;
		o[0] = t; o[1] = G.x; o[2] = G.y; o[3] = G.z; o[4] = sat(ao * mix(1.0f, 0.45f, cave)); o[5] = c.alb.x; o[6] = c.alb.y; o[7] = c.alb.z; o[8] = c.rough; o[9] = c.damp; o[10] = wet; o[11] = cave;
	}
}
// 麻绳的长条：横着是顺着绳子（左右接得上），竖着是绕绳子一圈（上下接得上）。朝向直接是贴图里的（右 = 顺着走，上 = 往回绕）
extern "C" void cord_strip(int W, int H, const float* cord, float* out) {
	Cord c; std::memcpy((void*)&c, cord, sizeof c); const int kind = (int)c.kind;
	#pragma omp parallel for schedule(dynamic, 2)
	for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
		float u = (x + 0.5f) / W, v = (y + 0.5f) / H, eu = 0.5f / W, ev = 0.5f / H, r;
		auto high = [&](float t, float s) { return kind == 1 ? vine(t, s, c).h : kind == 2 ? iron_h(t, s, c, &r) : laid(t, s, c).h; };
		float h = high(v, u), hs = (high(v, u + eu) - high(v, u - eu)) / (2 * eu * c.P), ht = (high(v + ev, u) - high(v - ev, u)) / (2 * ev * 6.2831853f * (c.R + h));
		v3 n = norm(V(-hs, ht, 1.0f));
		float ao = 1, deep = 0; Paint p;
		if (kind == 1) { Vine l = vine(v, u, c); p = vine_paint(l, v, u, c, &ao); deep = l.crack; }
		else if (kind == 2) { float rust; iron_h(v, u, c, &rust); p = iron_paint(rust, v, u, c, &ao); }
		else { Lay l = laid(v, u, c); p = laid_paint(l, v, u, c, &ao); deep = l.deep; }
		float* o = out + ((size_t)y * W + x) * 12;
		o[0] = h; o[1] = n.x; o[2] = n.y; o[3] = n.z; o[4] = ao; o[5] = p.alb.x; o[6] = p.alb.y; o[7] = p.alb.z; o[8] = p.rough; o[9] = p.damp; o[10] = 0; o[11] = deep;
	}
}
