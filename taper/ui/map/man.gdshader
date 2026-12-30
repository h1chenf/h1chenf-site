shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;
// 他。开头就是游戏里那个人，一个像素不差；镜头退远了涂成一道黑影。
uniform float black = 0.0;
uniform float shown = 1.0;

void fragment() {
	vec2 one = vec2(dFdx(UV.x), dFdy(UV.y));
	vec4 s = vec4(0.0);
	for (int j = 0; j < 4; j++) {
		for (int i = 0; i < 4; i++) {
			s += texture(TEXTURE, UV + one * ((vec2(float(i), float(j)) + 0.5) / 4.0 - 0.5) * smoothstep(0.0, 0.1, black));
		}
	}
	s /= 16.0;
	COLOR = vec4(mix(s.rgb, vec3(0.025) * s.a, black), s.a) * shown;
}
