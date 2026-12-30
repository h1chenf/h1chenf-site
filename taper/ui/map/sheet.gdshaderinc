// 地图几层共用的。坐标都是“大纸”上的：整张图摊满一屏是 2222.22 宽，左边从 -111.11 起（怎么来的见 tools/taper/map/draw/layout.py）。
// 纸贴在屏幕上不动，镜头推拉的是纸上的画和墨。

uniform vec3 win;                    // 这会儿屏幕上是大纸的哪一块：左、上、宽
uniform vec2 screen = vec2(1920.0, 1080.0);
uniform float clock = 0.0;
uniform sampler2D paper : repeat_disable, filter_linear;
uniform sampler2D noise : repeat_enable, filter_linear;

const float LIT = 0.826;             // 纸平均多亮

vec2 on_sheet(vec2 uv) {
	return win.xy + uv * vec2(win.z, win.z * screen.y / screen.x);
}

// 纸铺满屏幕，不是 16:9 的窗口裁掉两边，不拉长
float sheet(vec2 uv) {
	float wide = screen.x / screen.y * 9.0 / 16.0;
	vec2 s = wide > 1.0 ? vec2(1.0, 1.0 / wide) : vec2(wide, 1.0);
	return texture(paper, (uv - 0.5) * s + 0.5).r;
}

float hash3(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float speck(vec2 c, float t) {
	return hash3(vec3(c, t)) + hash3(vec3(c + 71.7, t + 3.0)) - 1.0;
}

// 胶片的颗粒，亮的地方少一点。how = 多重
float grain(vec2 uv, float y, float how) {
	vec2 at = uv * screen / (2.75 * screen.y / 1080.0);
	vec2 c = floor(at);
	vec2 f = fract(at);
	float t = mod(floor(clock * 15.0), 997.0);
	float g = mix(mix(speck(c, t), speck(c + vec2(1.0, 0.0), t), f.x), mix(speck(c + vec2(0.0, 1.0), t), speck(c + vec2(1.0, 1.0), t), f.x), f.y) * 3.674;
	return g * how * (0.35 + 2.6 * y * (1.0 - y));
}
