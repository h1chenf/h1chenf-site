// 把低分辨率的画面放大到屏幕：每一格里头是平的，只在格和格交界那一个屏幕像素里过渡。
// 屏幕不是整数倍的时候（1080 对 720），格子也一样宽，不会一宽一窄。
shader_type canvas_item;
uniform sampler2D src : filter_linear, repeat_disable;

void fragment() {
	vec2 size = vec2(textureSize(src, 0));
	vec2 p = UV * size;
	vec2 w = max(fwidth(p), vec2(1e-4));
	vec2 e = floor(p - 0.5) + 0.5;
	COLOR = vec4(textureLod(src, (e + clamp((p - e - 0.5) / w + 0.5, 0.0, 1.0)) / size, 0.0).rgb, 1.0);
}
