shader_type canvas_item;
render_mode unshaded;
uniform vec2 origin;
uniform int layer_kind;
uniform bool open_slope;
uniform bool gate;
uniform bool low_street;
uniform bool cliff_foot;
uniform vec4 mist : source_color = vec4(0.38,0.42,0.46,1.);
uniform vec4 amber : source_color = vec4(0.98,0.74,0.38,1.);
uniform vec4 slate : source_color = vec4(0.24,0.26,0.29,1.);
uniform vec4 wood : source_color = vec4(0.18,0.145,0.115,1.);
float pool(vec2 p,vec2 center,vec2 size) {
	vec2 r=(p-center)/size;
	float v = max(0.,1.0-length(r));
	return floor(v*v*18.)/18.;
}
void fragment() {
	vec4 s=texture(TEXTURE, UV);
	vec2 uvpx=floor(UV / TEXTURE_PIXEL_SIZE);
	vec2 p = uvpx+origin;
	float ground = 300.0-46.0*clamp((p.x-1236.)/80.,0.,1.)-34.0*clamp((p.x-2138.)/50.,0.,1.)+110.0*clamp((p.x-3330.)/150.,0.,1.);
	float h=ground-p.y;
	float band=1.-smoothstep(69.,107.,h);
	float l=dot(s.rgb,vec3(.28,.57,.15));
	float warm=smoothstep(0.008,.103,s.r-s.b);
	float lamp=smoothstep(.52,.8,s.r)*smoothstep(.11,.26,s.r-s.b);
	vec3 c;
	if (layer_kind==0) {
		// Haze compresses windows and distant timber, including unlit wall sides.
		if (open_slope && (uvpx.x>320. || uvpx.y>286.)) discard;
		if (open_slope) s.a *= 1.-smoothstep(194.,315.,uvpx.x);
		if (low_street && ((uvpx.x>316. && uvpx.x<353. && uvpx.y<310.) || (uvpx.x>657. && uvpx.x<721. && uvpx.y<214.))) discard;
		float a=clamp(l*.69,0.,.42);
		c=mix(slate.rgb*.53,mist.rgb*1.37,a*2.35);
		c+=vec3(.032,.005,-.018)*warm;
		c=mix(c,mist.rgb,0.12+band*.29+smoothstep(270.,365.,uvpx.y)*.16);
		if (!open_slope && !low_street) c-=vec3(.015);
		c=mix(c,amber.rgb,.38*lamp);
		if (low_street) c=mix(c,mist.rgb,.14);
	} else if (layer_kind==2) {
		c=vec3(0.056,0.059,0.064)+clamp(l*.22,0.,.082);
	} else {
		float woodgrain = clamp(l*1.17-.073,.015,.47);
		c=mix(slate.rgb*.44,wood.rgb*.56,warm)+vec3(woodgrain)*.74;
		c+=clamp(s.rgb-vec3(l),vec3(-.066),vec3(.066))*.62;
		if(h<-23.) c*=.62;
		float exposure = pool(p,vec2(125.,218.),vec2(129.,106.))*1.12
			+pool(p,vec2(1011.,137.),vec2(117.,92.))*.81
			+pool(p,vec2(1381.,211.),vec2(96.,66.))*.64
			+pool(p,vec2(1825.,119.),vec2(77.,54.))*.62
			+pool(p,vec2(2072.,122.),vec2(109.,112.))*.85
			+pool(p,vec2(2252.,138.),vec2(147.,128.))*.99
			+pool(p,vec2(2426.,141.),vec2(64.,79.))*.6;
		float lantern_row = smoothstep(1930.,2080.,p.x);
		c+=exposure*mix(vec3(.34,.165,.052),vec3(.189,.134,.096),lantern_row);
		// Lift values behind the actor, preserve a low-frequency contact shadow.
		float v = dot(c,vec3(.28,.57,.15));
		vec3 lifted = c+max(.0,.269-v*.95)*vec3(.92,.98,1.07);
		lifted=mix(lifted,vec3(.273,.286,.30),.08);
		if(h>=0.&&h<26.&&l<.36) lifted=mix(lifted,vec3(.256,.269,.28),.33);
		c*=mix(1.,.86,smoothstep(78.,129.,h));
		c=mix(c, lifted,band*smoothstep(-7.,6.,h));
		if(h<7. && h>=-3. && l>.39) c=mix(c,slate.rgb,.8);
		if(gate) c*=.96;
		vec3 flame = mix(amber.rgb,vec3(1.,.91,.71),.16+exposure*.63);
		c=mix(c,flame,lamp*.90);
		if (lamp<.1) c=mix(c, vec3(dot(c,vec3(.28,.57,.15))),warm*.30*lantern_row);
	}
	// The terrace is already rendered through mist. Keep its two rows of
	// stilt houses separate; let the fog gather below the stone shoes.
	if (cliff_foot) {
		vec3 timber = mix(slate.rgb,wood.rgb,.18);
		c = mix(timber*.73, mist.rgb*1.24, smoothstep(.13,.53,l));
		c = mix(c, mist.rgb, .09 + .38*smoothstep(290.,388.,uvpx.y));
	} else if (p.x >= 3330. && layer_kind == 1 && h >= 0.) {
		// Keep the original facets and mortar. The opening's value floor
		// otherwise maps almost every dark face to the same grey.
		float foot = 1.-smoothstep(66.,142.,h);
		vec3 face = slate.rgb*.35 + vec3(l*1.04);
		face += clamp(s.rgb-vec3(l),vec3(-.04),vec3(.04))*.55;
		vec3 wash = mix(slate.rgb*.97,mist.rgb*1.07,clamp(l*2.75,0.,1.));
		vec3 stone = mix(face,wash,foot);
		if (p.x < 3952.) {
			// Wet shelves catch the sky on their broken upper lip.
			float above = texture(TEXTURE, UV-vec2(0.,TEXTURE_PIXEL_SIZE.y)).g;
			stone += mist.rgb*smoothstep(.047,.17,l-above)*mix(.28,.085,foot);
			c = mix(c,stone,smoothstep(3330.,3390.,p.x));
		} else if (p.x < 4156. && p.y >= 244. && p.y < 325. &&
				(p.x < 4115. || p.y >= 294. || (p.x < 4125. && p.y >= 284.))) {
			// Beyond the broken courses the pale strip at y=282 is the
			// road behind the wall. Leave its original mist grade intact.
			c = slate.rgb + vec3(.075, .085, .085)*clamp(l*2.,0.,1.);
		} else {
			// Quiet grey under the house, dark dry timber above the posts.
			c = mix(c,wash,foot*.78);
		}
	}
	COLOR=vec4(c,s.a);
}
