shader_type canvas_item;
render_mode unshaded;
uniform sampler2D scene : hint_screen_texture, repeat_disable, filter_nearest;
uniform vec4 stone : source_color = vec4(.095,.105,.12,1.);
uniform vec4 wet : source_color = vec4(.46,.49,.52,1.);
uniform vec4 amber : source_color = vec4(.98,.74,.38,1.);
uniform vec4 wood : source_color = vec4(.18,.145,.115,1.);
uniform float reflection_strength : hint_range(0.,1.) = 0.64;

float bounce(float x, float pos, float radius, float depth) {
	float d=abs(x-pos)/radius;
	return pow(max(0.,1.-d),1.6)*max(0.,1.-abs(depth-13.)/25.);
}
void fragment(){
	vec4 mask=texture(TEXTURE,UV);
	vec2 p=floor(UV/TEXTURE_PIXEL_SIZE)+vec2(0,200.);
	float surface = round(300.0-46.0*clamp((p.x-1236.)/80.,0.,1.)-34.0*clamp((p.x-2138.)/50.,0.,1.)+110.0*clamp((p.x-3330.)/150.,0.,1.));
	float d=p.y-surface;
	float x=p.x;
	bool timber=x>=1711. && x<1944.;
	vec3 base = mix(stone.rgb,wet.rgb,clamp((mask.r-.115)*2.55,0.,1.));
	// 12-16: down the cliff stairs, below the treads and risers the side is the same dark masonry as the road front.
	bool stair_side = x>3330. && x<3480. && d>=16.;
	if (d>=30. || stair_side) base*=.87;
	if(timber)base=mix(base,wood.rgb*1.47,.44);
	if(d>0. && d<30.){
		// Sample only the scenery pass. The original actor reflection remains independent.
		float ripple = round(1.6*sin(floor(x/11.)+d*8.+floor(TIME*7.)*.5)+mask.b*6.);
		float dx = ripple+floor((mask.g-.55)*3.);
		float dist=2.9*d+2.+ripple;
		vec3 refl = texture(scene,SCREEN_UV+vec2(dx,-dist)*SCREEN_PIXEL_SIZE).rgb;
		float wetness = mask.g * reflection_strength;
		base=mix(base,refl*.96+wet.rgb*.14,wetness);
		float light = bounce(x+dx,125.,47.,d)+.42*bounce(x+dx,1012.,58.,d)
			+.7*bounce(x+dx,1354.,41.,d)+.55*bounce(x+dx,1443.,31.,d)
			+.52*bounce(x+dx,1661.,16.,d)+.46*bounce(x+dx,1702.,36.,d)
			+.45*bounce(x+dx,1953.,36.,d)+.55*bounce(x+dx,2076.,53.,d)
			+.63*bounce(x+dx,2200.,54.,d)+.79*bounce(x+dx,2263.,71.,d)+.5*bounce(x+dx,2427.,43.,d);
		base+=vec3(.8,.43,.096)*light*(.23+wetness*.86+mask.b);
		base+=wet.rgb*mask.b*.87;
		base=min(base,vec3(.78,.68,.59));
	}
	if((x>1236. && x<1316.)||(x>2138. && x<2188.)||(x>3330. && x<3480. && !stair_side))base=vec3(.91,.97,1.)*mask.r;
	else if(d==0.)base=wet.rgb*clamp(mask.r*1.98,.94,1.15);
	COLOR=vec4(base,mask.a);
}
