// 真布（tools/art/underground/tailor_stage/real.py 存的）：每一格布在哪、照成什么颜色，都摊在两张图里，一格占几行。照着连起来放，不当场算布。
uniform sampler2D pose : filter_nearest, repeat_disable, hint_default_black; // 半精度的小数：离 mid 多远
uniform sampler2D light : filter_nearest, repeat_disable, hint_default_white; // 照好的颜色（开方存，乘 top）
uniform int wide = 4096;
uniform int rows = 1;
uniform ivec4 keys = ivec4(0); // 前一格、这一格、下一格、再下一格
uniform float part = 0.0; // 从这一格往下一格走了几成
uniform float top = 1.0;
uniform vec3 mid = vec3(0.0);
uniform sampler2D crease : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white; // 料子上的细褶、折痕：0.5 是没有，亮的朝着光
uniform float fine = 0.0; // 细褶多明显
uniform vec2 patch = vec2(2.6, 5.2); // 那张细褶一块铺几米
uniform float hem = 0.0; // 撕口边上多少米压暗一道

vec3 _where(int v, int key) {
	return texelFetch(pose, ivec2(v % wide, v / wide + key * rows), 0).xyz;
}

// 走一条顺滑的线穿过四格：一秒只存十格，直着连会一顿一顿
vec3 play(int v) {
	vec3 a = _where(v, keys.x), b = _where(v, keys.y), c = _where(v, keys.z), d = _where(v, keys.w);
	float t = part;
	return mid + b + 0.5 * t * (c - a + t * (2.0 * a - 5.0 * b + 4.0 * c - d + t * (3.0 * (b - c) + d - a)));
}

vec3 shone(int v) {
	ivec2 at = ivec2(v % wide, v / wide);
	vec3 a = texelFetch(light, at + ivec2(0, keys.y * rows), 0).rgb, b = texelFetch(light, at + ivec2(0, keys.z * rows), 0).rgb;
	return mix(a * a, b * b, part) * top;
}

// 侧着看的那一溜，三角形挤得不到一个像素宽，插出来的数会冲到零以下或者亮过头，成一串黑点白点。变得太陡的地方改用顶点自己的数
vec3 steady(vec3 smooth_, vec3 flat_) {
	vec3 d = fwidth(smooth_) / (flat_ + 0.03);
	return mix(clamp(smooth_, flat_ * 0.25, flat_ * 3.0 + 0.02), flat_, smoothstep(0.5, 1.2, max(d.r, max(d.g, d.b))));
}

// 布太细的褶子网格装不下，画在料子上：跟着布走，布怎么动它怎么动。uv 是这一点在布上横着、竖着第几米，-9 以下就是没有（人台、铁丝）
float creased(vec2 uv) {
	if (uv.x < -8.0) {
		return 1.0;
	}
	float a = texture(crease, uv / patch).r - 0.5, b = texture(crease, uv / (patch * 0.43) + vec2(0.37, 0.11)).r - 0.5;
	return 1.0 + fine * (a + 0.55 * b) * 2.0;
}
