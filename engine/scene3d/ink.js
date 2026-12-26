// The pen. It does not filter a finished picture: the scene is drawn once more with very cheap materials that say
// what each point is made of, how much light it gets, and where the pieces end. Then the strokes are laid.
//   Every material has its own strokes, and detail is hinted, not filled in   (Winkenbach & Salesin 1994)
//   Trees are the outlines of leaf clumps, found as steps in depth            (Deussen & Strothotte 2000)
//   Lines come from piece ids, not from brightness                            (Obra Dinn; O. Shehata)
//   Strokes stick to the surface, their spacing sticks to the screen          (Praun 2001; R. Skovbo Johansen)
import {T, V3, U, tex, tStoneP, tClump, tFrond, tWood, BLADE} from './kit.js';
const KIND = {ground: 1, wall: 2, block: 3, wood: 4, tile: 5, leaf: 6, needle: 7, grass: 8, rock: 9, dark: 10, glass: 11, cloth: 12};
const NOISE = `float H(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x);}
float N(vec2 p){vec2 i=floor(p),q=fract(p);q=q*q*(3.-2.*q);return mix(mix(H(i),H(i+vec2(1,0)),q.x),mix(H(i+vec2(0,1)),H(i+vec2(1,1)),q.x),q.y);}`;
// light the pen sees: set by the hour in film.js
export const PEN = {sun: {value: new V3()}, uA: {value: .36}, uL: {value: 1}, sm: {value: null}, sM: {value: new T.Matrix4()}, lp: {value: [new V3(), new V3(), new V3(), new V3()]}, li: {value: [0, 0, 0, 0]}, uT: U.t, uSnow: U.snow, nt: {value: 0}, uE: {value: 0}, ht: {value: 1920 / 2 / Math.tan(24 * Math.PI / 180)}};

const VERT = `varying vec3 wp,wn,hn;varying vec2 vU;varying vec4 vI;uniform float uT;
#ifndef USE_INSTANCING
attribute float sid;
#endif
#if K==8
attribute vec4 rank;
#endif
float h1(vec3 p){return fract(sin(dot(p,vec3(12.9898,78.233,37.719)))*43758.5453);}
void main(){vec3 transformed=position,nm=normal;mat4 M=modelMatrix;
#ifdef USE_INSTANCING
 M=modelMatrix*instanceMatrix;vec3 ip=M[3].xyz;float ph=ip.x*.7+ip.z*.45;
#else
 vec3 ip=vec3(0.);float ph=0.;
#endif
#if K==8
 ${BLADE}
 float am=transformed.y*transformed.y*(.35+.3*sin(uT*.6+ph*.35));transformed.x+=sin(uT*2.3+ph+position.z*3.)*am;transformed.z+=cos(uT*1.9+ph)*am*.7;
#elif defined(WIND)
 ph+=position.x*1.7+position.z*2.3+position.y;transformed.x+=sin(uT*1.9+ph)*.035;transformed.y+=cos(uT*2.3+ph)*.02;transformed.z+=cos(uT*1.6+ph)*.03;
#endif
 mat3 R=mat3(M);vec3 q=vec3(dot(R[0],R[0]),dot(R[1],R[1]),dot(R[2],R[2]));wn=R*(nm/q);hn=wn;vec4 w=M*vec4(transformed,1.);wp=w.xyz;vU=uv;
 // vI: piece id, order of the stroke, tone of its own, size in metres
 vI=vec4(h1(floor(ip*50.+.5)),.5,1.,.3);
#ifndef USE_INSTANCING
 vI.x=sid;
#endif
#ifdef USE_COLOR
 vI.z=color.g;
#endif
#if K==5
 hn=R[1];vI.w=.24;
#elif K==8
 vI.y=fract(vI.x*7.3+rank.x*5.7);
#elif K==9
 vI.w=length(R[0]);
#elif K==7
 vI.y=fract(color.g*17.31+vI.x*3.);
#endif
 gl_Position=projectionMatrix*viewMatrix*w;}`;

const FRAG = `precision highp float;layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;
varying vec3 wp,wn,hn;varying vec2 vU;varying vec4 vI;uniform vec3 sun,lp[4];uniform float uA,uL,uSnow,nt,ht,uE,li[4];uniform sampler2D sm,map;uniform mat4 sM;
#include <packing>
#define TX(a,b) textureLod(a,b,0.)
${NOISE}
float shade(vec3 p,vec3 n){vec4 q=sM*vec4(p+n*.07,1.);vec3 c=q.xyz/q.w;if(any(lessThan(c.xy,vec2(.002)))||any(greaterThan(c.xy,vec2(.998)))||c.z>1.)return 1.;c.z-=.0006;vec2 g=c.xy*4096.-.5,f=fract(g);g=(floor(g)+.5)/4096.;float e=1./4096.;
 vec4 s;s.x=step(c.z,unpackRGBAToDepth(TX(sm,g)));s.y=step(c.z,unpackRGBAToDepth(TX(sm,g+vec2(e,0.))));s.z=step(c.z,unpackRGBAToDepth(TX(sm,g+vec2(0.,e))));s.w=step(c.z,unpackRGBAToDepth(TX(sm,g+vec2(e))));return mix(mix(s.x,s.y,f.x),mix(s.z,s.w,f.x),f.y);}
vec2 oct(vec3 n){n/=abs(n.x)+abs(n.y)+abs(n.z);return n.y>=0.?n.xz:(1.-abs(n.zx))*vec2(n.x>=0.?1.:-1.,n.z>=0.?1.:-1.);}
void main(){vec3 n=normalize(wn),h=normalize(hn);float own=vI.z,fill=0.,sub=vI.x,dist=distance(cameraPosition,wp),px=ht/dist;
#if K==9
 if(vI.w<.09&&vI.x<.72)discard;
#endif
#if K==6||K==7
 if(texture2D(map,vU).g<.45)discard;
#elif K!=8
 if(!gl_FrontFacing){n=-n;}
#endif
 // light: one sun, an even sky, a few lamps. Light only, no colour: texture is drawn, not shaded
 float s=shade(wp,n),l=s*smoothstep(-.04,.30,dot(n,sun)),A=uA*(.72+.38*n.y),lm=0.;
#if K==6||K==7
 A*=mix(.55,1.15,smoothstep(.45,1.05,own));
#endif
 for(int i=0;i<4;i++){if(li[i]>0.){vec3 d=lp[i]-wp;float r=dot(d,d);lm+=li[i]*max(dot(n,d)/sqrt(r)*.8+.2,0.)/(1.+.55*r);}}
 float t=A+(uL-A)*l+lm;
 float sn=uSnow*smoothstep(.25,.6,n.y+(N(wp.xz*1.3)-.5)*.3);t=mix(t,t*1.05+.24,sn);
#if K==1
 t*=mix(1.,smoothstep(.02,.16,own)*.35+.72,1.-sn);sub=0.;
#elif K==2
 {vec4 k=texture2D(map,vU);float d=k.r*24.,w=max(fwidth(d),1e-4),D=1.-t,hint=smoothstep(.44,.60,N(wp.xz*.55+wp.y*vec2(.9,1.3))+.55*smoothstep(.35,.75,D)+.30*smoothstep(26.,8.,dist));
  float j=1.-smoothstep(.9,2.1,d/w*1.0-.25*(k.g*2.));fill=j*mix(.12+.55*uE,1.,hint)*smoothstep(150.,40.,dist)*.9;sub=0.;
  t*=mix(1.,.80+.30*k.g,.8);t-=.16*step(.80,k.b)*smoothstep(60.,20.,dist);}
#elif K==4
 {vec2 g=vU*8.;float e=abs(fract(g.x)-.02),w=fwidth(g.x);fill=(1.-smoothstep(w*.6,w*1.6,e))*smoothstep(.45,.12,w)*.8;t*=.86;}
#elif K==5
 t*=mix(.97,.86+.26*vI.x,smoothstep(.45,.95,t));if(!gl_FrontFacing)t=0.;
#elif K==7
 {float D=clamp(1.-t,0.,1.);fill=step(vI.y,.10+D*1.05)*.92;}
#elif K==8
 {float D=clamp(1.-t,0.,1.),c=smoothstep(.50,.72,N(wp.xz*.33)+.10);fill=step(vI.y,(mix(.05,.42,c)+smoothstep(.2,.8,D)*.42)*mix(1.,.45,smoothstep(22.,75.,dist)));}
#elif K==10
 t*=.12;
#elif K==11
 {float e=texture2D(map,vU).r;t=mix(.10,.35+.75*e,nt);lm=nt*2.;}
#elif K==12
 t=t*.6+.42;
#endif
 o0=vec4(clamp(t,0.,1.),clamp(lm,0.,1.),fill,(float(K)*16.+8.)/255.);o1=vec4(oct(h),sub,vI.w);}`;

const cache = new Map();
export function penOf(m) {
  if (cache.has(m)) return cache.get(m);
  const o = m.userData.o || {}, k = KIND[o.k] || (m.emissive?.getHex() ? 11 : 12), map = {value: k === 2 ? tStoneP : k === 6 ? tClump : k === 7 ? tFrond : k === 11 ? (m.emissiveMap || tClump) : tWood};
  const q = new T.ShaderMaterial({glslVersion: T.GLSL3, defines: {K: k}, side: m.side, vertexColors: m.vertexColors, uniforms: {...PEN, map}, vertexShader: VERT, fragmentShader: FRAG});
  if (k === 6 || (o.wind === 1)) q.defines.WIND = 1; cache.set(m, q); return q;
}

// ---- laying the strokes
export const LAY = `precision highp float;varying vec2 u;uniform sampler2D A,B,D,O,F;uniform mat4 iv;uniform vec3 eye;uniform vec2 R,nf;uniform float k,w,f,t,nt,hz,pxw;
#define TX(a,b) textureLod(a,b,0.)
${NOISE}
float iz(vec2 q){float d=TX(D,q).r;return ((nf.y+nf.x)-(d*2.-1.)*(nf.y-nf.x))/(2.*nf.x*nf.y);}
vec3 ray(vec2 q){vec4 a=iv*vec4(q*2.-1.,1.,1.);return a.xyz/a.w-eye;}
vec3 unoct(vec2 e){vec3 n=vec3(e.x,1.-abs(e.x)-abs(e.y),e.y);if(n.y<0.)n.xz=(1.-abs(n.zx))*vec2(n.x>=0.?1.:-1.,n.z>=0.?1.:-1.);return normalize(n);}
// one family of strokes. s runs along them, v across, both in metres; g = metres per pixel across; c = how much of the paper they cover.
// Lines sit at powers of two: as the surface recedes every second line thins out and dies, nothing slides and nothing cross-fades
float hatch(float s,float v,float g,float c,float P,float sd){if(c<.015)return 0.;
 float l=log2(max(g*P,1e-6)),e=floor(l),fr=l-e,q=exp2(e);
 float wb=mix(N(vec2(s/(q*9.),v/(q*6.)+sd)),N(vec2(s/(q*18.),v/(q*12.)+sd)),fr)-.5;v+=wb*q*(1.+fr)*.6;
 float x=v/q,i=floor(x+.5),odd=mod(i,2.),am=odd>.5?1.-smoothstep(.12,.9,fr):1.;if(am<.02)return 0.;
 float id=H(vec2(i*q*3.17+sd,7.3)),a1=s/(q*34.)+id*9.,a2=s/(q*68.)+id*9.,u1=fract(a1),u2=fract(a2);
 float r1=H(vec2(floor(a1),id*91.)),r2=H(vec2(floor(a2),id*91.)),ed=.5-.42*smoothstep(.02,.30,c);
 float t1=smoothstep(0.,.16,u1-.02-r1*ed*.5)*smoothstep(1.,.74,u1+r1*ed*.5),t2=smoothstep(0.,.16,u2-.02-r2*ed*.5)*smoothstep(1.,.74,u2+r2*ed*.5);
 float tp=mix(t1,t2,fr);tp=mix(tp,1.,smoothstep(.42,.75,c));
 float hw=.5*c*P*(1.+.55*fr)*am*tp*(.72+.56*N(vec2(s/(q*5.),i*q*1.7+sd)));
 return smoothstep(-.55,.55,hw-abs(x-i)*q/g)*smoothstep(.12,.55,hw);}
void main(){vec2 e=1./R;vec4 a0=TX(A,u),b0=TX(B,u);float K=floor(a0.a*255./16.+.01),z=iz(u),dist=1./z;bool sky=K<.5;vec3 rd=ray(u),V=normalize(rd),p;
 {vec4 q=iv*vec4(u*2.-1.,TX(D,u).r*2.-1.,1.);p=q.xyz/q.w;}
 float eng=step(1.5,k),T=a0.r,warm=a0.g,ink=0.,line=0.,fog=0.;vec3 n=unoct(b0.xy);
 vec4 fx=TX(F,u);
 if(!sky){
  float ao=0.,aw=0.;for(int i=0;i<4;i++){vec2 q=u+(vec2(i&1,i>>1)-.5)*e*2.;vec2 o=TX(O,q).rg;float g=exp(-abs(o.g-z)/z*60.)+1e-3;ao+=o.r*g;aw+=g;}ao/=aw;if(K>7.5&&K<8.5)ao=mix(ao,1.,.6);
  T*=mix(.38,1.,ao);fog=1.-exp(-dist*hz);float far=1.-exp(-dist/210.);far=max(far,fog);T=mix(T,mix(1.,.10,eng),far*mix(.50,.72,eng));
  T=mix(T,max(T*mix(.80,(K<1.5||K>5.5?.60:.78),smoothstep(16.,90.,dist)),warm),eng*nt);float Dk=1.-T;
  // metres per pixel on the plane of this surface, exact, so spacing holds on slanted walls and rolling ground
  if(K<1.5)n=normalize(mix(n,vec3(0.,1.,0.),.85*smoothstep(.80,.96,n.y)*smoothstep(75.,35.,dist)));
  vec3 m=dot(n,V)>-.10?normalize(n-V*(.10+dot(n,V))*1.05):n;float pl=dot(m,p-eye);vec3 rx=ray(u+vec2(e.x,0.)),ry=ray(u+vec2(0.,e.y)),dx=rx*(pl/dot(m,rx))-rd*(pl/dot(m,rd)),dy=ry*(pl/dot(m,ry))-rd*(pl/dot(m,rd));
  // where the strokes run: along the slope of a roof, slanted on a wall, across the ground like the cuts of a map
  vec3 a1,a2,a3;if(K>4.5&&K<5.5){vec3 tg=normalize(vec3(-n.z,0.,n.x)+1e-5);vec3 ds=cross(n,tg);a1=tg;a2=normalize(ds+tg*.55);a3=ds;}
  else if(abs(n.y)<.5&&(K<1.5||K>1.5&&K<4.5||K>9.5)&&K>1.5){vec3 tg=normalize(vec3(-n.z,0.,n.x)+1e-5);a1=eng>.5?normalize(tg*.10+vec3(0.,1.,0.)):normalize(tg*.80-vec3(0.,.60,0.));a2=normalize(tg*.62+vec3(0.,.78,0.));a3=vec3(0.,1.,0.);}
  else if(K>5.5&&K<7.5){a1=normalize(vec3(.55,.75,.36));a2=normalize(vec3(-.62,.66,.42));a3=vec3(0.,1.,0.);}
  else if(K<1.5){a1=normalize(vec3(.20,.20,.96));a2=normalize(vec3(.80,.18,.56));a3=normalize(vec3(-.64,.18,.74));}
  else{a1=normalize(vec3(.20,.62,.76));a2=normalize(vec3(.74,.50,.45));a3=normalize(vec3(-.55,.5,.67));}
  #define ST(ax,cv,sd) hatch(dot(p,normalize(cross(n,ax)+1e-5)),dot(p,ax),length(vec2(dot(dx,ax),dot(dy,ax))),cv,pxw*mix(1.,.74,eng),sd)
  float g1=ST(a1,mix(smoothstep(.20,.70,Dk)*.46,smoothstep(.03,.60,T)*.84,eng),1.),g2=ST(a2,mix(smoothstep(.52,.86,Dk)*.46,smoothstep(.38,.72,T)*.70,eng),5.),g3=ST(a3,mix(smoothstep(.80,1.,Dk)*.60,smoothstep(.62,.9,T)*.9,eng),9.);
  float hatched=max(max(g1,g2),g3);if(eng<.5)hatched=max(hatched,smoothstep(.93,.99,Dk));else hatched=max(hatched,smoothstep(.60,.80,T));
  // pieces and depth around the point, on a ring as wide as the pen
  float press=.70+.60*N(p.xz*.9+p.y*1.3),rw=mix(2.1,.95,smoothstep(6.,130.,dist))*press*mix(.85,1.15,smoothstep(.2,.8,Dk)),cs=0.,ck=0.,cd=0.;
  float sz=b0.w*1920.*1.123/dist,leaf=K>5.5&&K<6.5?1.:0.,ndl=K>6.5&&K<7.5?1.:0.,gr=K>7.5&&K<8.5?1.:0.,thr=mix(1.5,.20,smoothstep(.25,.75,Dk));
  for(int i=0;i<4;i++){float an=float(i)*.7854+.3;vec2 o=vec2(cos(an),sin(an))*rw*e;vec2 q1=u+o,q2=u-o;vec4 A1=TX(A,q1),A2=TX(A,q2);float k1=floor(A1.a*255./16.+.01),k2=floor(A2.a*255./16.+.01);vec4 B1=TX(B,q1),B2=TX(B,q2);
   float z1=iz(q1),z2=iz(q2),dp=abs(z1+z2-2.*z)/z*dist;float g=step(7.5,k1)*step(k1,8.5)+step(7.5,k2)*step(k2,8.5)+gr;g=min(g,1.);
   ck+=(step(.5,abs(k1-K))+step(.5,abs(k2-K)))*(1.-g);cs+=step(.002,abs(B1.z-b0.z))*step(abs(k1-K),.5)+step(.002,abs(B2.z-b0.z))*step(abs(k2-K),.5);cs+=step(dot(unoct(B1.xy),n),.75)*step(abs(k1-K),.5)*step(K,4.5)+step(dot(unoct(B2.xy),n),.75)*step(abs(k2-K),.5)*step(K,4.5);
   cd+=2.*step(mix(.35+dist*.012,thr+dist*.010,max(leaf,ndl)),dp)*(1.-g);}
  float hint=smoothstep(.40,.60,N(p.xz*.42+p.y*.31)+.45*smoothstep(.3,.7,Dk)+.22*smoothstep(24.,8.,dist));
  float so=smoothstep(.4,2.6,max(ck,cd)),si=smoothstep(.9,3.,cs)*smoothstep(4.,13.,sz)*mix(.10,1.,hint);if(leaf+ndl+gr>.5)si=0.;so*=mix(1.,.55,ndl);
  line=max(so,si*.85)*mix(1.,.30,far);
  if(eng<.5){ink=max(hatched,a0.b);if(ndl+gr>.5)ink=a0.b;ink*=mix(1.,.42,far);ink=max(ink,line);}
  else{float cut=hatched*(1.-a0.b);if(ndl+gr>.5)cut=(1.-a0.b)*smoothstep(.04,.5,T)*mix(.75,1.,T);cut*=mix(1.,.55,far);
   // in the light a line is black, in the dark it is cut white
   cut=mix(max(cut,line*(.22+.5*T)),cut*(1.-line),smoothstep(.24,.42,T));ink=1.-cut;}
 }else{float h=V.y,cl=N(vec2(atan(V.x,V.z)*3.+t*.004,h*9.))*.6+N(vec2(atan(V.x,V.z)*8.,h*22.)+4.)*.4;vec2 co=vec2(atan(V.x,V.z),h)*60.;float g=60./(1920.*1.123);
  if(eng<.5){float c=smoothstep(.52,.85,cl)*.16*smoothstep(.02,.16,h)+nt*.30;ink=hatch(co.x,co.y+.25*sin(co.x*.12),g,c,pxw*1.15,3.)*mix(.5,.58,nt);T=1.-c*.9;}
  else{float c=mix(.62,.05+.34*smoothstep(.42,.02,h)+.16*smoothstep(.45,.75,cl),nt);ink=1.-hatch(co.x,co.y+.25*sin(co.x*.12),g,c,pxw*1.1,3.)*mix(.9,.62,nt);T=c*.5;}}
 // smoke wipes the strokes and leaves a few curls; snow is bare paper
 float sm=smoothstep(.05,.55,fx.a*fx.r);if(sm>.0){vec2 sq=u*R*vec2(.017,.0085)+vec2(-t*.10,-t*.42);float cf=(N(sq)+.45*N(sq*2.1+7.))*5.5+u.x*R.x*.006,cv=abs(fract(cf)-.5),wd=fwidth(cf),curl=(1.-smoothstep(wd*.5,wd*1.5,cv))*sm*(1.-smoothstep(.6,1.,sm)*.35)*step(.42,N(sq*1.7+20.));if(eng<.5)ink=mix(ink,0.,sm*.9)+curl*.30;else ink=mix(ink,mix(.10,.52,nt),sm*.85)+curl*.12;}
 float fl=smoothstep(.12,.5,fx.g);ink*=1.-fl;ink=clamp(ink,0.,1.);
 vec2 P=u*R;vec3 c;float gn=N(P*.35)*.5+N(P*.9)*.5;
 if(eng<.5){vec3 paper=vec3(.945,.915,.862)*(.955+.045*N(P*.012)+.035*(gn-.5));float ws=smoothstep(.22,.95,1.-T)*(1.-fl)*(1.-sm*.7);paper*=mix(vec3(1.),vec3(.70,.655,.60),ws*.62);paper=mix(paper,paper*vec3(1.06,.86,.55),smoothstep(.05,.7,warm)*nt*(1.-ws*.6));c=mix(paper,vec3(.085,.074,.070),ink*(.90+.10*gn));}
 else{vec3 cut=mix(vec3(.90,.885,.84),vec3(1.,.70,.32),smoothstep(.05,.42,warm)*nt);c=mix(cut,vec3(.045,.047,.056),clamp(ink,0.,1.)*(.97+.03*gn));c+=cut*(1.-ink)*0.+cut*T*T*.07*(sky?0.:1.);}
 vec2 v=(u-.5)*vec2(.95,1.05);c*=1.-mix(.26,.36,eng)*smoothstep(.14,.62,dot(v,v)*1.6);c+=(H(P+f)-.5)*.012;gl_FragColor=vec4(c*w,w);}`;
