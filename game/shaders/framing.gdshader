shader_type canvas_item;
render_mode unshaded;
uniform vec4 ink : source_color = vec4(.03,.032,.038,1.);
void fragment(){
	vec2 p=abs((UV-.5)*2.);
	float corners=smoothstep(.86,1.54,length(p*vec2(.94,1.)));
	float edge=max(smoothstep(.86,1.,p.x)*.07, smoothstep(.83,1.,p.y)*.06);
	float a=(corners*.29+edge)*(1.-.62*smoothstep(.44,.68,UV.y));
	COLOR=vec4(ink.rgb,floor(a*72.)/72.);
}
