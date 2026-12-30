shader_type sky;
// 试验房的天：没有太阳、没有颜色，只是一圈灰，贴着地平线最亮（雾被逆光照亮的那一带），越往上越暗。
// 画面里的天大半被雾盖着；这张天主要是给湿地反光用的：屏幕反射够不着的地方，地上映的就是它。

uniform vec3 horizon : source_color = vec3(0.30, 0.31, 0.32);
uniform vec3 zenith : source_color = vec3(0.012, 0.012, 0.013);
uniform float bend = 0.42;           // 亮的那一带多窄：越小越贴着地平线

void sky() {
	float up = clamp(EYEDIR.y, 0.0, 1.0);
	vec3 c = mix(horizon, zenith, pow(up, bend));
	if (EYEDIR.y < 0.0) {
		c = mix(horizon, zenith, clamp(-EYEDIR.y * 5.0, 0.0, 1.0));
	}
	COLOR = c;
}
