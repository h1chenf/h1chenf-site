// 洞里塌下来的大石头：地那几块共用
#pragma once
#include "cave.hpp"
// 一块塌下来的石头：十几个朝向匀开、远近不一的面切出来的，不是方盒子
static float crag(v3 p, const fallen& f) {
	const v3 q = into(p - f.at, f.yaw, f.pitch, f.roll);
	const v3 k_ = V(q.x / f.r.x, q.y / f.r.y, q.z / f.r.z); const float round_ = (len(k_) - 1.55f) * std::fmin(f.r.x, std::fmin(f.r.y, f.r.z));          // 套在外头的椭球，离得远就不细算
	if (round_ > 0.12f) return round_;
	const v3 w = q + V(gn(q * 2.2f + V(f.seed * 1.3f, 0, 0), 81), gn(q * 2.2f + V(0, f.seed * 1.3f, 0), 82), gn(q * 2.2f + V(0, 0, f.seed * 1.3f), 83)) * (0.12f * f.r.y);
	float d = -9.0f;
	for (int i = 0; i < 15; i++) {
		const float y = 1.0f - 2.0f * (i + 0.5f) / 15.0f, a = 2.39996f * i + 6.2831853f * rnd1(f.seed, 71), k = std::sqrt(1.0f - y * y);
		const v3 n = norm(V(k * std::cos(a) + 0.5f * (rnd1(i, f.seed + 72) - 0.5f), y + 0.4f * (rnd1(i, f.seed + 73) - 0.5f), k * std::sin(a) + 0.5f * (rnd1(i, f.seed + 74) - 0.5f)));
		const float far = std::sqrt(sqr(n.x * f.r.x) + sqr(n.y * f.r.y) + sqr(n.z * f.r.z)) * mix(0.80f, 1.08f, rnd1(i, f.seed + 75)), e = dot(w, n) - far;
		d = d < -8.0f ? e : smax(d, e, f.sharp);
	}
	return d + 0.05f * f.r.y * facets(q + V(f.seed * 1.7f, 0, 0), 0.70f * f.r.x, 84) + 0.02f * f.r.y * facets(q, 0.24f * f.r.x, 85);
}
