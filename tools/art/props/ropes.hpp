// 绳子：拧成股的一根、十字扣、绕在木头上的几道。粗细都是半径（米），别细过六毫米。
// 每个函数算离绳子面多远，q 给出顺着绳子的位置（从 40 起：wood 的裂缝见了 40 往上的就不裂）。放在 poles.hpp 后头包，自己在 extra() 里叫。
#pragma once
#include "poles.hpp"

// 离绳心多远 x、绕着绳心的角 an、顺着绳子的长 t：两股拧的，面上一道一道斜纹
static float laid(float x, float an, float t, float r) { return x - r + 0.20f * r * std::fabs(std::sin(1.5f * an + t * 1.45f / r)) - 0.06f * r; }

// 十字扣：两根木头交叉的地方斜着绕，两个方向各 n 道
struct hitch { v3 c, o, g[2], k[2]; float A, B; int n; };
static hitch tied(v3 one, v3 along, v3 two, v3 along2, float r1, float r2, int n = 3) {      // 第一根上的点、朝哪边；第二根上的点、朝哪边；两根多粗
	hitch a; const v3 u = norm(along), w = norm(along2); v3 o = two - one; float d = len(o);
	if (d < 0.01f) { o = cross(u, w); d = 0.01f; }
	a.o = norm(o); a.A = (r1 + r2 + d) * 0.5f + 0.007f; a.B = std::fmax(r1, r2) * 1.10f; a.c = one + a.o * ((d + r2 - r1) * 0.5f); a.n = n;
	for (int i = 0; i < 2; i++) { a.g[i] = norm(u + w * (i ? 1.0f : -1.0f)); a.k[i] = norm(cross(a.o, a.g[i])); }
	return a;
}
static float tie(const hitch& a, v3 p, float r, float t0, tim* q) {
	const v3 e = p - a.c; const float big = std::fmax(a.A, a.B) + r * (a.n + 2);
	if (len(e) > big + 0.10f) return len(e) - big;
	float d = 9.0f;
	for (int i = 0; i < 2; i++) for (int j = 0; j < a.n; j++) {
		const float at = j - 0.5f * (a.n - 1), x = dot(e, a.o), y = dot(e, a.g[i]), z = dot(e, a.k[i]) - at * r * 1.95f - 0.10f * y * at, A = a.A + 0.35f * r * i, B = a.B + 0.30f * r * i, s = std::sqrt(sqr(x / A) + sqr(y / B));
		const float f = s < 0.05f ? -std::fmin(A, B) : (s - 1.0f) * s / std::sqrt(sqr(x / (A * A)) + sqr(y / (B * B))), t = std::atan2(y / B, x / A) * std::fmax(A, B), an = std::atan2(z, f), h = laid(std::hypot(f, z), an, t, r);
		if (h < d) { d = h; if (q) *q = {t0 + 0.7f * i + 0.2f * j + t, 0.8f * r * std::cos(an + t * 55.0f), 0.8f * r * std::sin(an + t * 55.0f)}; }
	}
	return d;
}
// 绕在木头上的 n 道：绕着 ax 转，一道挨一道
static float coil(v3 p, v3 c, v3 ax, v3 front, float R, float n, float r, float t0, tim* q) {
	const v3 e = p - c; const float z = dot(e, ax); const v3 o = e - ax * z; const float x = len(o), a = std::atan2(dot(o, cross(ax, front)), dot(o, front)) / 6.2831853f, half = 0.5f * n;
	const float far0 = std::hypot(x - R, std::fmax(std::fabs(z) - half * 2.0f * r, 0.0f));
	if (far0 > 0.10f) return far0 - 1.5f * r;
	float k = std::floor(z / (2.0f * r) - a + 0.5f); k = clampf(k, -std::floor(half), std::ceil(half) - 1.0f);
	const float g = z - (k + a) * 2.0f * r - 0.12f * r * std::sin(6.2831853f * a * 2.0f + k * 1.7f), t = (k + a) * 6.2831853f * R, f = x - R - 0.25f * r * gn(V(k * 1.3f, a * 2.0f, 0.5f), 584);
	const float an = std::atan2(g, f);
	if (q) *q = {t0 + t, 0.8f * r * std::cos(an + t * 55.0f), 0.8f * r * std::sin(an + t * 55.0f)};      // 丝要绕着绳子走，不带 an 就成了一串珠子
	return laid(std::hypot(f, g), an, t, r);
}
// 一条线，过这几个点揉顺
static std::vector<v3> smooth(const std::vector<v3>& k, int sub = 4) {
	std::vector<v3> c; const int n = (int)k.size();
	for (int i = 0; i + 1 < n; i++) for (int j = 0; j < sub; j++) { const float u = (float)j / sub; const v3 A = k[std::max(0, i - 1)], B = k[i], D = k[i + 1], E = k[std::min(n - 1, i + 2)]; c.push_back((B * 2.0f + (D - A) * u + (A * 2.0f - B * 5.0f + D * 4.0f - E) * (u * u) + (B * 3.0f - A - D * 3.0f + E) * (u * u * u)) * 0.5f); }
	c.push_back(k[n - 1]); return c;
}
// 松着的一根，断头散开（loose 米长）
static float cord(const std::vector<v3>& C, v3 p, float r, float loose, float t0, tim* q) {
	float d = 9.0f, along = 0, t = 0; v3 o{}, w{};
	for (size_t i = 0; i + 1 < C.size(); i++) {
		const v3 ba = C[i + 1] - C[i]; const float l = len(ba), h = sat(dot(p - C[i], ba) / (l * l)); const v3 e = p - C[i] - ba * h; const float x = len(e);
		if (x < d) { d = x; t = along + h * l; o = e; w = ba * (1.0f / l); }
		along += l;
	}
	if (d > 0.12f) return d - 2.0f * r;
	const v3 s = norm(cross(w, std::fabs(w.y) < 0.8f ? V(0.1f, 1.0f, 0.2f) : V(0.1f, 0.3f, 1.0f))), v = cross(w, s); const float an = std::atan2(dot(o, v), dot(o, s)), k = loose > 0 ? step01(along - loose, along, t) : 0.0f;
	if (q) *q = {t0 + t, 0.8f * r * std::cos(an + t * 55.0f), 0.8f * r * std::sin(an + t * 55.0f)};
	return laid(d, an, t, r * (1.0f + 0.7f * k)) + 0.65f * r * k * std::fabs(gn(V(an * 1.6f, 0.5f, 3.0f), 583));
}
