// 大件先看形用的小图：灰泥一样的素模，侧光打出高低（看形）；或者照残石古亭的光（看明暗）。放在 kernels.hpp 后头包。
#pragma once
extern "C" void peek(int w, int h, float cx, float cy, float cz, float view, float turn, float tilt, int fine, int film, float ao_reach, int samples, float* out) {
	v3 key = film ? norm(V(0.45f, 0.55f, -0.70f)) : norm(V(-0.62f, 0.62f, 0.48f));
	v3 fw = V(-std::sin(turn) * std::cos(tilt), -std::sin(tilt), -std::cos(turn) * std::cos(tilt)), rt = V(std::cos(turn), 0, -std::sin(turn)), up = cross(rt, fw);
	if (turn != 0) { v3 bk = norm(V(-fw.x, 0, -fw.z)); key = rt * key.x + V(0, 1, 0) * key.y + bk * key.z; }
	float dist = view * 0.5f / 0.17632698f;
	v3 c = V(cx, cy, cz), eye = c - fw * dist;
	float rad = len(BOX.hi - BOX.lo) * 0.5f;
	v3 mid = (BOX.hi + BOX.lo) * 0.5f;
	float (*f)(v3) = fine ? skin : body;
	const float px_m = view / h;                                     // 一个像素几米
	#pragma omp parallel for schedule(dynamic, 1)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
		float acc = 0;
		for (int s = 0; s < samples; s++) {
			float px = (x + (s + 0.5f) / samples - w * 0.5f) / h * view, py = (h * 0.5f - y - (s * 0.618f - std::floor(s * 0.618f))) / h * view;
			v3 d = norm(fw * dist + rt * px + up * py);
			v3 om = eye - mid; float b = dot(om, d), q = b * b - dot(om, om) + rad * rad, t = -1;
			if (q > 0) { q = std::sqrt(q); t = march(eye, d, std::max(-b - q, 0.0f), -b + q, f, px_m * 0.15f); }
			float col = 0.165f;
			if (t > 0) {
				v3 p = eye + d * t, n = slope(f, p, px_m * 0.5f);
				float ao = open_sky(p + n * 0.01f, n, 14, ao_reach, mixh(x * 9973 + y * 131 + s), f, 0.02f);
				float sh = dot(n, key) > 0 ? (march(p + n * 0.02f, key, 0.02f, 7.0f, f, 0.004f) < 0 ? 1.0f : 0.0f) : 0.0f;
				if (film) {
					float cave, edge; relief(p, n, cave, edge);
					Paint m = paint(p, n, FLOW.at(p + n * (FLOW.h * 0.3f)), ao, cave, edge);
					float alb = (m.alb.x * 0.2126f + m.alb.y * 0.7152f + m.alb.z * 0.0722f) * mix(1.0f, 0.52f, m.damp * 0.35f);
					v3 hv = norm(key - d);
					float rough = mix(m.rough, m.rough * 0.42f, m.damp * 0.35f), a2 = rough * rough; a2 *= a2;
					float nh = std::max(dot(n, hv), 0.0f), dd = nh * nh * (a2 - 1) + 1;
					float spec = a2 / (3.14159f * dd * dd) * 0.04f * (0.25f + 4.0f * std::pow(1 - std::max(dot(hv, key), 0.0f), 5.0f)) * std::max(dot(n, key), 0.0f) * sh * 1.7f * 3.14159f * 0.25f;
					col = alb * (1.7f * std::max(dot(n, key), 0.0f) * sh + (0.17f + 0.07f * n.y) * ao) + spec;
					v3 r = d - n * (2 * dot(d, n)); float shiny = step01(0.30f, 0.06f, rough);                                         // 滑的面照见天
					if (shiny > 0 && r.y > 0) col += shiny * (0.04f + 0.96f * std::pow(1 - std::max(-dot(d, n), 0.0f), 5.0f)) * 0.26f * (march(p + n * 0.01f, r, 0.02f, 3.0f, f, 0.004f) < 0 ? 1.0f : 0.1f);
				} else col = 0.42f * (0.95f * std::max(dot(n, key), 0.0f) * sh + (0.34f + 0.10f * n.y) * ao);
			}
			acc += col;
		}
		out[(size_t)y * w + x] = acc / samples;
	}
}
// 照给的镜头出两张：多亮（只有天光，0 到 1）、多远（离镜头平面几米，没打着是 -1）。拿去摆进别人的构图小样
extern "C" void peek_far(int w, int h, float cx, float cy, float cz, float view, float tilt, float* tone, float* far) {
	const v3 fw = V(0, -std::sin(tilt), -std::cos(tilt)), rt = V(1, 0, 0), up = cross(rt, fw); const float dist = view * 0.5f / 0.17632698f; const v3 eye = V(cx, cy, cz) - fw * dist, mid = (BOX.hi + BOX.lo) * 0.5f; const float rad = len(BOX.hi - BOX.lo) * 0.5f, px_m = view / h;
	#pragma omp parallel for schedule(dynamic, 1)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
		const v3 d = norm(fw * dist + rt * ((x + 0.5f - w * 0.5f) / h * view) + up * ((h * 0.5f - y - 0.5f) / h * view)), om = eye - mid; float b = dot(om, d), q = b * b - dot(om, om) + rad * rad, t = -1; const size_t i = (size_t)y * w + x; tone[i] = 0; far[i] = -1;
		if (q > 0) { q = std::sqrt(q); t = march(eye, d, std::max(-b - q, 0.0f), -b + q, body, px_m * 0.15f); }
		if (t <= 0) continue;
		const v3 p = eye + d * t, n = slope(body, p, px_m * 0.6f); tone[i] = open_sky(p + n * 0.01f, n, 12, 1.2f, mixh(x * 9973 + y * 131), body, 0.03f) * (0.25f + 0.75f * std::fmax(n.y, 0.0f)); far[i] = p.z;
	}
}
