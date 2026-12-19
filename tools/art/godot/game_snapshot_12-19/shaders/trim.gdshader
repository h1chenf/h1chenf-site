shader_type canvas_item;
render_mode unshaded;
void fragment() {
	vec4 stamp = texture(TEXTURE,UV);
	vec2 p = floor(UV/TEXTURE_PIXEL_SIZE);
	float ground = 300.0-46.0*clamp((p.x-1236.)/80.,0.,1.)-34.0*clamp((p.x-2138.)/50.,0.,1.)+110.0*clamp((p.x-3330.)/150.,0.,1.);
	float y = ground-p.y;
	float v = dot(stamp.rgb,vec3(.28,.57,.15));
	float band = 1.-smoothstep(78.,112.,y);
	vec3 tint = stamp.rgb+vec3(.94,1.,1.06)*max(.0,.269-v)*band;
	if (p.x>71. && y<70.) tint = mix(tint,vec3(.30,.306,.31),.15);
	COLOR=vec4(tint,stamp.a);
}
