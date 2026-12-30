// 露在外头的老树根：横过路面当台阶的、翻过路沿扒着土坡的、抱着石头的。给几个点，自动弯成顺的一条，分岔的地方长在一处。
// 皮有两样：背阴、贴土的地方还包着老树皮，顺着长的一道道深沟；朝天的、脚踩的地方皮掉光了，露着银灰的木头（照 timber.hpp）。
// 用它的 .cpp 先写好：
//   ROOT[]、NRT              一条一行
//   float trodden(v3 p)      脚磨得多厉害，0 到 1
//   float soil_near(v3 p)    离土多远
//   float peeled(v3 p, const on_root& o)   皮掉了没有，0 有皮，1 光的
#pragma once
#include "core.hpp"

struct root { const v3* at; int n; float r0, r1; int big, seed; };          // 几个点（从树那头往梢上写）；头上多粗、梢上多粗；1 大根 0 细根 2 梢上是撕断的；号
struct grown { std::vector<v3> p, X, Y; std::vector<float> r, s; std::vector<v3> lo, hi; v3 LO, HI; int big, seed; };
static std::vector<grown> ROOTS;
static const int CHUNK = 8;
struct on_root { float d; int which; float along, ca, sa, r; v3 mid, dir; };  // 离哪一条、走到哪儿、绕到哪边（X 是顺着地横出去，Y 大致朝天）、那儿多粗、芯子在哪、往哪儿长

static bool grow(const root* S, int n, float wobble = 0.30f) {
	if (!ROOTS.empty()) return true;
	for (int c = 0; c < n; c++) {
		const root& a = S[c]; grown k; k.big = a.big; k.seed = a.seed; const int M = 12; float total = 0;
		for (int i = 0; i + 1 < a.n; i++) for (int j = 0; j < M + (i + 2 == a.n); j++) {
			v3 p0 = a.at[std::max(i - 1, 0)], p1 = a.at[i], p2 = a.at[i + 1], p3 = a.at[std::min(i + 2, a.n - 1)];
			const float t = j / (float)M, t2 = t * t, t3 = t2 * t, u = (i + t) / (a.n - 1), free_ = std::sin(3.14159265f * sat(u));
			v3 q = (p1 * 2.0f + (p2 - p0) * t + (p0 * 2.0f - p1 * 5.0f + p2 * 4.0f - p3) * t2 + (p1 * 3.0f - p0 - p2 * 3.0f + p3) * t3) * 0.5f;
			q = q + V(gn(V(u * a.n * 1.3f, a.seed * 1.7f, 0.5f), 951), 0.6f * gn(V(u * a.n * 1.3f, a.seed * 1.7f, 1.5f), 952), gn(V(u * a.n * 1.3f, a.seed * 1.7f, 2.5f), 953)) * (wobble * 0.12f * free_ * std::fmin(1.0f, 0.045f / a.r0));
			const float r = mix(a.r0, a.r1, std::pow(u, 0.85f)) * (1.0f + 0.26f * gn(V(u * a.n * 1.7f, a.seed * 2.9f, 3.5f), 954));
			k.p.push_back(q); k.r.push_back(r);
		}
		{                                                                  // 粗根拐不了急弯：弯得比自己还粗的地方，里侧的花纹会错开一道裂线。按粗细把弯揉缓
			const int n_ = (int)k.p.size();
			for (int it = 0; it < 40; it++) { std::vector<v3> q = k.p; for (int i = 1; i + 1 < n_; i++) if (it < 420.0f * k.r[i]) q[i] = k.p[i] * 0.5f + (k.p[i - 1] + k.p[i + 1]) * 0.25f; k.p = q; }
			for (int i = 0; i < n_; i++) { if (i) total += len(k.p[i] - k.p[i - 1]); k.s.push_back(total); }
		}
		// 一路带着走的横向：根往下拐的时候花纹不会突然转一圈
		const int m = (int)k.p.size(); k.X.resize(m); k.Y.resize(m);
		v3 t0 = norm(k.p[1] - k.p[0]), y = norm(V(0, 1, 0) - t0 * t0.y);
		for (int i = 0; i < m; i++) { v3 t = norm(k.p[std::min(i + 1, m - 1)] - k.p[std::max(i - 1, 0)]); y = norm(y - t * dot(y, t)); k.Y[i] = y; k.X[i] = cross(y, t); }
		k.LO = V(9e9f, 9e9f, 9e9f); k.HI = V(-9e9f, -9e9f, -9e9f);
		for (int i = 0; i + 1 < m; i += CHUNK) {
			v3 lo = V(9e9f, 9e9f, 9e9f), hi = V(-9e9f, -9e9f, -9e9f);
			for (int j = i; j <= std::min(i + CHUNK, m - 1); j++) { const float r = 1.25f * k.r[j]; lo = V(std::fmin(lo.x, k.p[j].x - r), std::fmin(lo.y, k.p[j].y - r), std::fmin(lo.z, k.p[j].z - r)); hi = V(std::fmax(hi.x, k.p[j].x + r), std::fmax(hi.y, k.p[j].y + r), std::fmax(hi.z, k.p[j].z + r)); }
			k.lo.push_back(lo); k.hi.push_back(hi);
			k.LO = V(std::fmin(k.LO.x, lo.x), std::fmin(k.LO.y, lo.y), std::fmin(k.LO.z, lo.z)); k.HI = V(std::fmax(k.HI.x, hi.x), std::fmax(k.HI.y, hi.y), std::fmax(k.HI.z, hi.z));
		}
		ROOTS.push_back(k);
	}
	return true;
}
static inline float off_box(v3 p, v3 lo, v3 hi) { const float x = std::fmax(std::fmax(lo.x - p.x, p.x - hi.x), 0.0f), y = std::fmax(std::fmax(lo.y - p.y, p.y - hi.y), 0.0f), z = std::fmax(std::fmax(lo.z - p.z, p.z - hi.z), 0.0f); return std::sqrt(x * x + y * y + z * z); }
// 树皮的深沟：顺着根走，分开又并上。0 沟底，1 棱上
static inline float furrow(const on_root& o) {
	const float s = ROOTS[o.which].seed * 3.7f, R = o.r, tw = 0.55f * gn(V(o.along * 1.7f, s, 0.5f), 971), c = std::cos(tw), z = std::sin(tw), x = (c * o.ca - z * o.sa) * R, y = (z * o.ca + c * o.sa) * R;      // 沟还拧着
	const v3 u = V(x * 27.0f + s, o.along * 2.3f, y * 27.0f);
	return step01(0.0f, 0.23f, std::fabs(gn(u, 972) + 0.35f * gn(u * V(2.2f, 2.6f, 2.2f), 973)));
}
// 弯子里侧，离好几段都一样近：不挑一段，按远近掺着算。只挑最近的一段，粗细和花纹会在那儿错开，根上横着一道坎
static float root_d(const grown& k, int c, v3 p, float far, on_root* o) {
	float best = far; int n = 0; static thread_local int A[256]; static thread_local float D[256], T[256];
	const float band = 0.34f * k.r[0] + 0.003f;                                        // 根头上最粗，往梢上越走越窄，下头再按那儿的粗细收
	for (size_t b = 0; b < k.lo.size(); b++) {
		if (off_box(p, k.lo[b], k.hi[b]) > best + band) continue;
		for (int i = (int)b * CHUNK; i < std::min((int)(b + 1) * CHUNK, (int)k.p.size() - 1); i++) {
			const v3 ba = k.p[i + 1] - k.p[i], pa = p - k.p[i]; const float t = sat(dot(pa, ba) / dot(ba, ba)), d = len(pa - ba * t) - mix(k.r[i], k.r[i + 1], t);
			if (d < best + band && n < 256) { A[n] = i; D[n] = d; T[n++] = t; }
			if (d < best) best = d;
		}
	}
	if (best >= far || !n) return far;
	int at = 0; for (int i = 1; i < n; i++) if (D[i] < D[at]) at = i;
	const float near_ = 0.30f * mix(k.r[A[at]], k.r[A[at] + 1], T[at]) + 0.003f; float W = 0, along = 0, r = 0; v3 m = V(0, 0, 0), X = V(0, 0, 0), Y = V(0, 0, 0), Z = V(0, 0, 0);
	for (int i = 0; i < n; i++) {
		const float w1 = 1.0f - (D[i] - best) / near_; if (w1 <= 0) continue;
		const int j = A[i]; const float t = T[i], w = w1 * w1 * (k.s[j + 1] - k.s[j] + 1e-5f); W += w;
		along += w * mix(k.s[j], k.s[j + 1], t); r += w * mix(k.r[j], k.r[j + 1], t); m = m + (k.p[j] + (k.p[j + 1] - k.p[j]) * t) * w;
		X = X + mix(k.X[j], k.X[j + 1], t) * w; Y = Y + mix(k.Y[j], k.Y[j + 1], t) * w; Z = Z + norm(k.p[j + 1] - k.p[j]) * w;
	}
	along /= W; r /= W; m = m * (1.0f / W); X = norm(X); Y = norm(Y);
	const v3 e = p - m; const float x = dot(e, X), y = dot(e, Y), l = std::sqrt(x * x + y * y) + 1e-5f;
	best = std::fmin(best, len(e) - r);
	*o = {best, c, along, x / l, y / l, r, m, norm(Z)};
	if (best > 0.35f * o->r + 0.03f) return best - 0.22f * o->r;                 // 远的随便答，只许小
	const float s = k.seed * 3.7f;
	best -= o->r * (0.21f * gn(V(o->ca * 1.4f + s, o->along * 2.6f / (0.4f + 6.0f * o->r), o->sa * 1.4f), 961) + 0.10f * gn(V(o->ca * 3.0f + s, o->along * 5.5f, o->sa * 3.0f), 962));      // 不是正圆，一段粗一段细，鼓着包
	best += 0.10f * o->r * step01(0.16f, 0.0f, std::fabs(gn(V(o->ca * 1.1f + s, o->along * 0.7f, o->sa * 1.1f), 963)));                                                                  // 两股并成一条的那道长沟
	if (k.big == 2) {                                                               // 撕断的梢：一丛长短不齐的茬
		const int n = (int)k.p.size() - 1; const v3 g = p - k.p[n], T = norm(k.p[n] - k.p[n - 2]); const float past = dot(g, T), R = k.r[n];
		if (past > -2.5f * R) { const float a = dot(g, k.X[n]) / R, b = dot(g, k.Y[n]) / R; best = smax(best, (past + 0.9f * R - R * (0.55f * a + 1.5f * std::fabs(gn(V(a * 1.9f + s, 0.5f, b * 1.9f), 964)) + 0.35f * gn(V(a * 5.0f, 1.5f, b * 5.0f + s), 965))) * 0.50f, 0.003f); }
	}
	return best;
}
// 所有的根合起来：分岔、交叉的地方长在一处。o 是离得最近的那一条
static float roots(v3 p, on_root* o, float far = 0.22f) {
	float d1 = far, d2 = far, r2 = 0.02f; o->which = -1; o->d = far;
	for (size_t c = 0; c < ROOTS.size(); c++) {
		const grown& k = ROOTS[c]; if (off_box(p, k.LO, k.HI) > d2) continue;
		on_root q; q.which = -1; const float d = root_d(k, (int)c, p, d2 + 0.05f, &q); if (q.which < 0) continue;
		if (d < d1) { d2 = d1; r2 = o->which >= 0 ? o->r : 0.02f; d1 = d; *o = q; o->d = d; } else if (d < d2) { d2 = d; r2 = q.r; }
	}
	if (o->which < 0) return far;
	const float k = 0.55f * std::fmin(o->r, r2) + 0.006f;
	return d2 < far ? smin(d1, d2, k) : d1;
}
// ---------------- 皮 ----------------
#ifndef ROUND
#define ROUND
#endif
static const float PITH[2] = {0.0f, 0.0f};
static const knot KNOT[] = {{-99.0f, 0.0f, 0.0f}};
static const split SPLIT[] = {{0, 0, 0, 0, 0, 0}};
#ifndef ROOT_GRAIN
static const float RINGW = 0.016f, RELIEF = 0.0045f;
#endif
static thread_local on_root RT;                                             // 眼下这一点在哪条根上
static tim frame(v3 p) { const float r = len(p - RT.mid); return {RT.along + 7.0f * RT.which, r * RT.ca, r * RT.sa}; }
static tim grain(v3 p) { return frame(p); }
static float soil_near(v3 p);
static float trodden(v3 p);
static float peeled(v3 p, const on_root& o);
static float damp_at(v3 p, const tim&) { return 0.50f * step01(0.070f, 0.0f, soil_near(p)); }          // 贴着土的只发黑，不烂成一小块一小块：活着时候长出来的根不那样烂，一溜小方块看着像梳子齿
#include "timber.hpp"
static float root_skin(v3 p, float d) {
	const float k = std::fmin(RT.r / 0.07f, 1.0f), bare = peeled(p, RT), worn = trodden(p) * step01(0.2f, 0.8f, RT.sa);
	const tim q = frame(p);
	float bark = d + (0.0085f * (1.0f - furrow(RT)) - 0.0030f * chips(V(q.a, q.t * 0.55f, q.b), 0.026f, 974) + 0.0016f * gn(V(q.a * 90.0f, q.t * 24.0f, q.b * 90.0f), 975)) * k;
	float wood = wood_skin(p, d) + 0.0040f * k * gullies(q) * (1.0f - 0.8f * worn);
	if (worn > 0) wood = mix(wood, d + 0.0012f * gn(V(q.a * 150.0f, q.t * 5.0f, q.b * 150.0f), 976) + 0.0020f * gn(V(q.a * 30.0f, q.t * 2.0f, q.b * 30.0f), 977), 0.8f * worn);
	return mix(bark, wood + 0.0050f * k * bare, bare);                       // 皮有厚薄：光的地方低半厘米，边上一道坎
}
static Paint root_paint(v3 p, v3 n, float flow, float cave, float edge) {
	const float bare = peeled(p, RT), worn = trodden(p) * step01(0.2f, 0.8f, RT.sa); const tim q = frame(p);
	const float f = furrow(RT), t = mix(0.040f, 0.125f, f) * (1.0f + 0.45f * gn(V(q.a * 60.0f, q.t * 9.0f, q.b * 60.0f), 978) + 0.30f * fbm(p * 5.0f, 3, 979) + 0.7f * edge) * mix(1.0f, 0.35f, cave);
	const float wet = step01(-0.15f, 0.35f, gn(p * 4.0f, 980) + 0.5f * flow);
	Paint bark = {V(1.06f, 1.0f, 0.90f) * std::fmax(t, 0.012f), mix(0.90f, 0.62f, wet * f), 0.40f + 0.45f * wet};
	if (bare <= 0) return bark;
	Paint wood = wood_paint(p, n, flow, cave, edge);
	wood.alb = wood.alb * mix(0.80f, 0.42f, step01(0.055f, 0.0f, soil_near(p)));
	if (worn > 0) {                                                          // 脚磨的：发亮
		const float g = 0.215f * (1.0f + 0.30f * gn(V(q.a * 120.0f, q.t * 3.0f, q.b * 120.0f), 981) + 0.25f * gn(p * 7.0f, 982) + 0.4f * edge) * mix(1.0f, 0.4f, cave);
		wood.alb = mix(wood.alb, V(1.04f, 1.0f, 0.92f) * g, 0.75f * worn); wood.rough = mix(wood.rough, 0.46f, 0.8f * worn); wood.damp = mix(wood.damp, 0.75f, worn);
	}
	return {mix(bark.alb, wood.alb, bare), mix(bark.rough, wood.rough, bare), mix(bark.damp, wood.damp, bare)};
}
