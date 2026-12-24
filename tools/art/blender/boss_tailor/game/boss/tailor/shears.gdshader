shader_type spatial;
render_mode cull_disabled, ambient_light_disabled, specular_disabled;
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic;
uniform float glint = 0.0;
uniform float gain = 1.0;
uniform float glare = 0.0;            // 追光打在她身上几成，同 tailor_skin.gdshader
uniform vec3 glint_col = vec3(1.0, 0.86, 0.44);
void fragment() {
	vec3 c = texture(tex, UV).rgb; float l = dot(c, vec3(0.3, 0.59, 0.11));
	vec3 n = normalize(NORMAL); if (!FRONT_FACING) n = -n;
	NORMAL = n;
	vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, n), 0.0)).xyz;
	float sky = smoothstep(-0.25, 0.75, r.y) * 0.55 + smoothstep(0.35, 0.95, -r.z) * 0.45;   // 背后是亮窗
	float fr = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 4.0);
	vec3 e = mix(vec3(0.200, 0.215, 0.245), vec3(0.80, 0.84, 0.90), clamp(sky + fr * 0.35, 0.0, 1.0));
	ALBEDO = vec3(l) * 0.5 * (1.0 - 0.25 * glare);
	EMISSION = e * mix(0.30, 1.0, l) * 0.78 * gain + glint_col * glint;
}
void light() { DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * smoothstep(0.0, 0.8, dot(NORMAL, LIGHT)); }
