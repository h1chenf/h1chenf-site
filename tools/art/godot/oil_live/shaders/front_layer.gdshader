// 前景层（檐顶 + 近景框）：单独渲染成一张带透明的图，叠在角色前面。只做揉边，让黑框的边也是笔边。
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform float warp_px = 2.6;
uniform vec2 pan_px = vec2(0.0);
uniform float zoom = 1.0;

void fragment() {
	vec2 fp = (FRAGCOORD.xy - vec2(960.0, 540.0)) / zoom + pan_px * 1.15;
	vec2 wv = vec2(texture(noise_tex, fp / 170.0 + 0.2).r, texture(noise_tex, fp.yx / 210.0 + 0.7).r) - 0.5;
	vec4 c = texture(TEXTURE, UV + wv * warp_px * zoom * TEXTURE_PIXEL_SIZE * 2.0);
	// 透明视口出来的是预乘过的颜色，边上还原一下
	COLOR = c;
}
