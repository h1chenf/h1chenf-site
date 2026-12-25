// 吊裙子的一把银线，从图上取下来的，加在后头的颜色上。上头钉死，下头跟着裙子升降、晃；裙子转，线不转。UV2.x 是跟着走几成。
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, ambient_light_disabled, fog_disabled;
uniform sampler2D wires : filter_linear_mipmap, repeat_disable;
uniform vec3 home = vec3(0.0); // 裙子的轴心本来在哪

void vertex() {
	vec3 world = VERTEX + home + (MODEL_MATRIX[3].xyz - home) * UV2.x;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(world, 1.0)).xyz;
}

void fragment() {
	ALBEDO = texture(wires, UV).rgb; // 直接加在显示值上
}
