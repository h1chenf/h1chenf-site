// 大件的网格粗（一个三角十几厘米），离真的石头面常常差五六厘米。原来的 bake 只往外找 3 厘米，找不着的点会烘成一颗颗黑点；
// 找得远了，窄缝里又会错认成对面那道壁。这一份从网格上的点出发，往里往外都找，先碰到哪个面就是哪个面。
// 参数和出来的数跟 kernels.hpp 的 bake 一模一样，接在 kernels.hpp 后头包。cave_make.py 会拿它换掉原来的。
// 还有一处不一样：量缝里多暗的时候先把点抬出大形外头。细坑、崩口比大形凹进去一点，原来从坑底量，等于在石头肚子里量，坑坑都是死黑的一颗，满身豹子点。
#pragma once
static inline v3 lifted(v3 q, v3 g) { return q + g * (0.0015f + 1.25f * std::max(0.0f, 0.005f - body(q))); }
extern "C" void bake_near(int m, const int* run, const float* p, const float* nn, float reach, float eps, int rays, float ao_reach, float* out) {
	#pragma omp parallel for schedule(dynamic, 64)
	for (int j = 0; j < m; j++) {
	float ao = 0, cave = 0, edge = 0;                                    // 看天、量凹凸最慢，又是平缓的：最后缩成一个像素的那几个只算一回
	RAINED = -1;
	for (int i = run[j]; i < run[j + 1]; i++) {
		v3 a = V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]), d = norm(V(nn[i * 3], nn[i * 3 + 1], nn[i * 3 + 2]));
		float h = skin(a), t = 0, side_ = h < 0 ? 1.0f : -1.0f;      // 在石头里头就往外走，在外头就往里走
		bool hit = false;
		float t0 = 0;
		for (int s = 0; s < 60; s++) {
			float step_ = std::max(std::fabs(h) * 0.7f, eps * 0.6f);
			t0 = t; t += side_ * step_;
			if (std::fabs(t) > reach) break;
			float g = skin(a + d * t);
			if ((g < 0) != (h < 0)) { hit = true; h = g; break; }
			h = g;
		}
		if (hit) { float lo = t0, hi = t; bool in0 = skin(a + d * lo) < 0; for (int s = 0; s < 7; s++) { float m = 0.5f * (lo + hi); if ((skin(a + d * m) < 0) == in0) lo = m; else hi = m; } t = 0.5f * (lo + hi); }
		else {                                                           // 顺着这个方向没有面（棱边上擦过去了）：直接挪到最近的面上
			v3 q = a; for (int s = 0; s < 6; s++) q = q - slope(body, q, 0.004f) * (body(q) * 0.9f);
			t = clampf(dot(q - a, d), -reach, reach); a = q - d * t;
		}
		v3 q = a + d * t, g = slope(skin, q, eps);
		if (dot(g, d) < 0.05f) { v3 c = g + d * (0.05f - dot(g, d)); g = norm(c); }
		if (i == run[j]) { ao = open_sky(lifted(q, g), g, rays, ao_reach, mixh(j), body, 0.006f); relief(q, g, cave, edge); }
		float flow = FLOW.at(q + g * (FLOW.h * 0.3f));
		Paint c = paint(q, g, flow, ao, cave, edge);
		float* o = out + (size_t)i * 12;
		o[0] = t; o[1] = g.x; o[2] = g.y; o[3] = g.z; o[4] = sat(ao * mix(1.0f, 0.45f, cave)); o[5] = c.alb.x; o[6] = c.alb.y; o[7] = c.alb.z; o[8] = c.rough; o[9] = c.damp; o[10] = flow; o[11] = cave;
	}
	}
}
