shader_type canvas_item;
render_mode unshaded;
uniform vec4 ivory : source_color = vec4(0.76,0.78,0.76,1.0);
uniform vec4 fire : source_color = vec4(1.0,0.96,0.86,1.0);
void fragment(){
	vec2 p = floor(UV / TEXTURE_PIXEL_SIZE);
	vec4 s = texture(TEXTURE, UV);
	vec3 body = ivory.rgb + clamp((s.rgb - 0.8)*0.58,vec3(-0.18), vec3(0.054));
	float d = length(p - vec2(997.5,78.0));
	float thread = step(21.0,abs(p.x-993.0));
	body = mix(body,vec3(0.68,0.70,0.72),thread*0.73);
	float a = s.a * (1.0-0.76*smoothstep(97.,171.,p.y));
	vec4 col = vec4(body,a);
	if (d<11.) {
		float glow = floor(6.0*pow(1.0-d/11.,2.0))/6.0;
		col.rgb = mix(col.rgb,fire.rgb,glow*0.68);
		col.a = max(col.a,glow);
	}
	if (s.r>0.97 && s.g>0.89 && s.b<0.89 || d<1.1) {col = fire;}
	COLOR = col;
}
