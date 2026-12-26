shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// 远山、谷里的屋顶、撕碎的云：一层一张画好的卡，前后隔开，走起来自己错开。
uniform sampler2D paint : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float sail = 0.0;            // 云慢慢挪，左右各挪几米；几分钟才走一个来回，看着就是往一边飘
uniform vec4 part = vec4(0.0, 0.0, 1.0, 1.0);
uniform float strength = 1.0;

void vertex() {
	VERTEX.x += sail * sin(TIME * 0.022 - 0.6);
}

void fragment() {
	vec4 c = texture(paint, part.xy + UV * part.zw);
	ALBEDO = c.rgb;
	ALPHA = c.a * strength;
}
