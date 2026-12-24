shader_type spatial;
render_mode cull_disabled, unshaded;
uniform vec3 body : source_color = vec3(0.045, 0.050, 0.062);
void fragment() {
	vec3 n = normalize(NORMAL); if (!FRONT_FACING) n = -n;
	vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	float f = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 2.5) * (0.4 + 0.6 * clamp(dot(n, up), 0.0, 1.0));
	ALBEDO = body + vec3(0.10, 0.115, 0.14) * f;
}
