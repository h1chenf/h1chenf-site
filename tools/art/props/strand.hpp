// 长条的东西：露出来的根、挂在桩上的枯枝、绳。给几个点，自动弯成顺的一根，头粗尾细。
#pragma once
#include "core.hpp"

struct strand { const v3* at; int n; float r0, r1; int kind, seed; };       // 几个点；头上多粗、尾上多粗；什么料子（10 根，11 枯枝……）；号
struct cord { std::vector<v3> p; std::vector<float> r, s; v3 lo, hi; int kind, seed; };
static std::vector<cord> CORDS;

static void string_up(const strand* S, int n, float wobble = 0.35f) {
	if (!CORDS.empty()) return;
	for (int c = 0; c < n; c++) {
		const strand& a = S[c];
		cord k; k.kind = a.kind; k.seed = a.seed;
		k.lo = V(9e9f, 9e9f, 9e9f); k.hi = V(-9e9f, -9e9f, -9e9f);
		const int M = 7;
		float total = 0;
		for (int i = 0; i + 1 < a.n; i++) for (int j = 0; j < M + (i + 2 == a.n); j++) {
			v3 p0 = a.at[std::max(i - 1, 0)], p1 = a.at[i], p2 = a.at[i + 1], p3 = a.at[std::min(i + 2, a.n - 1)];
			float t = j / (float)M, t2 = t * t, t3 = t2 * t;
			v3 q = (p1 * 2.0f + (p2 - p0) * t + (p0 * 2.0f - p1 * 5.0f + p2 * 4.0f - p3) * t2 + (p1 * 3.0f - p0 - p2 * 3.0f + p3) * t3) * 0.5f;
			float u = (i + t) / (a.n - 1), r = mix(a.r0, a.r1, std::pow(u, 0.8f));
			float free_ = std::sin(3.14159265f * std::fmin(std::fmax(u, 0.0f), 1.0f));                       // 两头钉住，中间才晃
			q = q + V(gn(V(u * a.n * 1.3f, a.seed * 1.7f, 0.5f), 951), gn(V(u * a.n * 1.3f, a.seed * 1.7f, 1.5f), 952), gn(V(u * a.n * 1.3f, a.seed * 1.7f, 2.5f), 953)) * (wobble * 0.12f * free_);
			r *= 1.0f + 0.30f * gn(V(u * a.n * 2.3f, a.seed * 2.9f, 3.5f), 954);
			if (!k.p.empty()) total += len(q - k.p.back());
			k.p.push_back(q); k.r.push_back(r); k.s.push_back(total);
			k.lo = V(std::fmin(k.lo.x, q.x - r), std::fmin(k.lo.y, q.y - r), std::fmin(k.lo.z, q.z - r)); k.hi = V(std::fmax(k.hi.x, q.x + r), std::fmax(k.hi.y, q.y + r), std::fmax(k.hi.z, q.z + r));
		}
		CORDS.push_back(k);
	}
}
struct on_cord { float d, along, around, r; int which; };
static on_cord cords(v3 p, float far = 0.12f) {
	on_cord o{far, 0, 0, 0, -1};
	for (size_t c = 0; c < CORDS.size(); c++) {
		const cord& k = CORDS[c];
		v3 q = V(std::fmax(std::fmax(k.lo.x - p.x, p.x - k.hi.x), 0.0f), std::fmax(std::fmax(k.lo.y - p.y, p.y - k.hi.y), 0.0f), std::fmax(std::fmax(k.lo.z - p.z, p.z - k.hi.z), 0.0f));
		if (len(q) > o.d) continue;
		for (size_t i = 0; i + 1 < k.p.size(); i++) {
			v3 ba = k.p[i + 1] - k.p[i], pa = p - k.p[i];
			float l2 = dot(ba, ba), t = sat(dot(pa, ba) / l2);
			v3 e = pa - ba * t;
			float r = mix(k.r[i], k.r[i + 1], t), d = len(e) - r;
			if (d < o.d) {
				float l = std::sqrt(l2);
				v3 a = ba * (1.0f / l), x = norm(cross(a, std::fabs(a.y) < 0.8f ? V(0, 1, 0) : V(1, 0, 0))), y = cross(a, x);
				o = {d, k.s[i] + t * l, std::atan2(dot(e, y), dot(e, x)), r, (int)c};
			}
		}
	}
	return o;
}
// 根和枯枝的皮：顺着长的一道道棱，隔一段一个疙瘩
static float bark_skin(float d, const on_cord& o) {
	float s = CORDS[o.which].seed * 3.3f, k = std::fmin(o.r / 0.03f, 1.6f);
	d -= 0.0035f * k * gn(V(std::cos(o.around) * 2.6f + s, o.along * 5.0f, std::sin(o.around) * 2.6f), 961);
	d += 0.0020f * std::fabs(gn(V(std::cos(o.around) * 6.0f + s, o.along * 9.0f, std::sin(o.around) * 6.0f), 962));
	return d - 0.0008f * gn(V(std::cos(o.around) * 14.0f, o.along * 40.0f, std::sin(o.around) * 14.0f + s), 963);
}
static Paint bark_paint(v3 p, const on_cord& o, float cave, float edge) {
	float s = CORDS[o.which].seed * 3.3f, g = gn(V(std::cos(o.around) * 5.0f + s, o.along * 8.0f, std::sin(o.around) * 5.0f), 964);
	float t = (CORDS[o.which].kind == 11 ? 0.20f : 0.135f) * (1.0f + 0.45f * g + 0.25f * gn(p * 60.0f, 965)) * (1.0f + 0.5f * edge) * mix(1.0f, 0.35f, cave);
	return {V(1.08f, 1.0f, 0.88f) * t, 0.86f, 0.45f};
}
