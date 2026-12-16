shader_type canvas_item;
render_mode unshaded, blend_add;
uniform vec4 source : source_color = vec4(0.98,0.74,0.38,1.);
uniform float energy = .24;
uniform float flicker = .0;
uniform float phase = .0;
void fragment(){
	vec2 xy = (UV-.5)*2.;
	float d = length(xy);
	float intensity = max(0.,1.-d);
	float v = intensity*intensity*(.6+.4*intensity);
	float t = floor(TIME*8.)*.125;
	float f = 1.+flicker*(sin(t*3.7+phase)+.5*sin(t*8.3+phase));
	COLOR = vec4(source.rgb*vec3(1.,.73,.41),floor(32.*v*f)/32.*energy);
}
