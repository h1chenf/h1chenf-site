// 裁缝在湿地上的倒影：同一张图上下翻，只要脚下一小段，压成墨色。
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 ink = vec3(0.03, 0.031, 0.036);
uniform float strength = 0.40;
uniform float fade_px = 110.0;
uniform float foot_y = 900.0;
uniform float clip_y = 940.0;

varying float wy;

void vertex() {
	wy = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).y;
}

void fragment() {
	float wob = (texture(noise_tex, vec2(UV.x * 3.0, wy * 0.02)).r - 0.5) * 0.004;
	float a = texture(TEXTURE, UV + vec2(wob, 0.0)).a;
	float fade = clamp(1.0 - (wy - foot_y) / fade_px, 0.0, 1.0) * step(foot_y, wy);
	COLOR = vec4(ink, a * strength * fade * fade * (1.0 - smoothstep(clip_y - 6.0, clip_y, wy)));
}
