// Puts a finished picture on the screen.

uniform sampler2D src;
uniform vec2 inSize, outSize;
out vec4 color;
uniform vec2 origin;
uniform float tick, lines;          // the old TV look goes on last, so it isn't sharpened
vec3 tv(vec3 c, vec2 p){
  if(tick<0.0) return c;
  vec2 q=p/outSize, cell=floor(q*vec2(lines*outSize.x/outSize.y,lines));
  vec3 h=fract(vec3(cell.xyx)*0.1031+fract(tick*0.137)); h+=dot(h,h.yzx+33.33);
  float n=fract((h.x+h.y)*h.z), far=length((q-0.5)*2.0);
  c=mix(c,vec3(step(0.5,n)),fract(n*7.0)*0.05);
  return mix(c,vec3(0.0,0.0,0.08),clamp((far-0.85)*0.37,0.0,0.23)+(mod(cell.y,3.0)<0.5?0.05:0.0));
}
void main(){
  vec2 p=gl_FragCoord.xy-origin; p.y=outSize.y-p.y;
  color=vec4(tv(texture(src,p/outSize).rgb,p),1.0);
}
