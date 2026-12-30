// 只在定形的时候用（ruin_shape.py 编的那份）：涂黑的一张，人站在平时那个机位看过去的影子。包在 kernels.hpp 后头。
#pragma once
extern "C" void shade_black(int w, int h, float cx, float cy, float cz, float view, float turn, float tilt, uint8_t* out) {
	v3 fw = V(-std::sin(turn) * std::cos(tilt), -std::sin(tilt), -std::cos(turn) * std::cos(tilt)), rt = V(std::cos(turn), 0, -std::sin(turn)), up = cross(rt, fw);
	const float dist = view * 0.5f / 0.17632698f, rad = len(BOX.hi - BOX.lo) * 0.5f;
	const v3 eye = V(cx, cy, cz) - fw * dist, mid = (BOX.hi + BOX.lo) * 0.5f;
	#pragma omp parallel for schedule(dynamic, 2)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
		v3 d = norm(fw * dist + rt * ((x + 0.5f - w * 0.5f) / h * view) + up * ((h * 0.5f - y - 0.5f) / h * view)), om = eye - mid;
		float b = dot(om, d), q = b * b - dot(om, om) + rad * rad, tg = d.y < 0 ? (FLOOR_Y - eye.y) / d.y : 1e9f;
		uint8_t hit = 0;
		if (q > 0) { q = std::sqrt(q); float t = march(eye, d, std::max(-b - q, 0.0f), std::min(-b + q, tg), body, 0.001f); hit = t > 0; }
		out[(size_t)y * w + x] = hit;
	}
}
