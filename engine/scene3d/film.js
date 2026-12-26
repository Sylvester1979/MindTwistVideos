// The camera department: sky, sun by the hour, weather, the two looks, and a recorder that writes MP4 frame by frame.
import {T, V3, U, rnd, rr, ss, mix, tex, mat} from './kit.js';
export const W = 1080, H = 1920, FPS = 30;
export function film(canvas, s, o) {
  // o: DUR, drone(t, cam) -> focus distance, smokes [V3], lamps [PointLight], baseY
  const r = new T.WebGLRenderer({canvas, antialias: false, powerPreference: 'high-performance'}); r.setSize(W, H, false); r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap; r.toneMapping = T.NoToneMapping; r.info.autoReset = false; r.shadowMap.autoUpdate = false;
  const cam = new T.PerspectiveCamera(o.fov || 48, W / H, .4, 1600), st = {look: 0, wx: 0, hour: 17, free: false, blur: 1, dof: 1}; s.fog = new T.FogExp2(0xffffff, .002);
  const sky=new T.Mesh(new T.SphereGeometry(1400,32,20),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,fog:false,uniforms:{z:{value:new T.Color()},h:{value:new T.Color()},g:{value:new T.Color()},sun:{value:new V3()},cl:{value:.5},t:U.t},vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:`varying vec3 d;uniform vec3 z,h,g,sun;uniform float cl,t;float H(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float N(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(H(i),H(i+vec2(1,0)),f.x),mix(H(i+vec2(0,1)),H(i+vec2(1,1)),f.x),f.y);}float F(vec2 p){float a=0.,w=.5;for(int i=0;i<5;i++){a+=w*N(p);p=p*2.03+9.;w*=.5;}return a;}
 void main(){vec3 n=normalize(d);float y=max(n.y,0.);vec3 c=mix(h,z,pow(y,.55));float s=max(dot(n,sun),0.);c+=g*(pow(s,6.)*.35+pow(s,90.)*.9);if(n.y>.01){vec2 p=n.xz/(n.y+.12)*1.4+t*.01;float k=smoothstep(.62-cl*.3,.95-cl*.2,F(p)+.12*F(p*3.));c=mix(c,mix(h*1.05,g*.6+h*.75,pow(s,3.)),k*.75*smoothstep(.01,.2,n.y));}gl_FragColor=vec4(c,1.);}`}));sky.frustumCulled=false;s.add(sky);
const sun=new T.DirectionalLight(0xffffff,3);sun.castShadow=true;sun.shadow.mapSize.set(4096,4096);Object.assign(sun.shadow.camera,{left:-62,right:62,top:62,bottom:-62,near:10,far:420});sun.shadow.bias=-.0004;sun.shadow.normalBias=.05;sun.shadow.radius=3;s.add(sun,sun.target);const hemi=new T.HemisphereLight(0xffffff,0x7a6a50,1);s.add(hemi);
  const puff=tex(64,64,g=>{const q=g.createRadialGradient(32,32,2,32,32,32);q.addColorStop(0,'rgba(255,255,255,.5)');q.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=q;g.fillRect(0,0,64,64)});
const pts=(n,f,vs,o)=>{const g=new T.BufferGeometry(),a=new Float32Array(n*4),p=new Float32Array(n*3);for(let i=0;i<n;i++)f(i,p,a);g.setAttribute('position',new T.BufferAttribute(p,3));g.setAttribute('a',new T.BufferAttribute(a,4));const m=new T.Points(g,new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{t:U.t,map:{value:puff},c:{value:new T.Color()},o:{value:1},eye:{value:new V3()}},vertexShader:'attribute vec4 a;uniform float t;uniform vec3 eye;varying float v;'+vs,fragmentShader:'uniform sampler2D map;uniform vec3 c;uniform float o;varying float v;void main(){float k=texture2D(map,gl_PointCoord).a*v*o;if(k<.004)discard;gl_FragColor=vec4(c,k);}'}));m.frustumCulled=false;s.add(m);return m};
  const smoke=pts(150,(i,p,a)=>{const q=o.smokes[i%o.smokes.length];p.set([q.x,q.y,q.z],i*3);a.set([rnd(),rr(-1,1),rr(-1,1),rnd()],i*4)},'void main(){float k=fract(a.x+t*.085);vec3 p=position;p.y+=k*8.5;p.x+=k*k*6.5+a.y*k*1.1+sin(t*.7+k*5.+a.w*3.)*.4*k;p.z+=a.z*k*1.1-k*1.5;v=smoothstep(0.,.08,k)*(1.-k)*.24;vec4 e=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*e;gl_PointSize=(.7+k*3.6)*2150./-e.z;}');
const flakes=pts(9000,(i,p,a)=>{p.set([rnd(),rnd(),rnd()],i*3);a.set([rnd(),rnd(),rnd(),rnd()],i*4)},'void main(){vec3 b=vec3(46.,30.,46.);vec3 p=position*b;p.y-=t*(1.5+a.x);p.x+=t*.7+sin(t*1.3+a.y*6.3)*.5;p.z+=cos(t+a.z*6.3)*.5;p=mod(p-eye+b*.5,b)-b*.5+eye;v=1.6;vec4 e=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*e;gl_PointSize=clamp(.075*2150./max(.5,-e.z),1.5,26.);}');
  // ---- light by the hour
  const C=x=>new T.Color(x),K=[{e:-14,z:C(0x0b1222),h:C(0x24304a),g:C(0x202a3c),s:C(0x8fa9d8),i:1.1,a:.95},{e:-3,z:C(0x2b3c66),h:C(0x7d7488),g:C(0xc06a4c),s:C(0xa9b4dc),i:1.7,a:2.7},{e:5,z:C(0x466596),h:C(0xeeb07c),g:C(0xffa050),s:C(0xffa55e),i:3.6,a:1.35},{e:22,z:C(0x3f76b8),h:C(0xbcd2de),g:C(0xffe0b0),s:C(0xffe2bb),i:3.5,a:1.15},{e:60,z:C(0x2f69b0),h:C(0xb5cfe0),g:C(0xfff2d8),s:C(0xfff4e4),i:3.8,a:1.25}];
function light(){const a=(st.hour-6)/12.6*Math.PI,e=Math.sin(a)*56;let i=0;while(i<K.length-2&&e>K[i+1].e)i++;const A=K[i],B=K[i+1],u=ss(0,1,(e-A.e)/(B.e-A.e)),ov=st.wx?(st.wx===2?.75:.85):0;const L=k=>A[k].clone().lerp(B[k],u),grey=C(0xb9c0c6).multiplyScalar(mix(.08,1,ss(-8,20,e)));
 const el=Math.max(6,e>-3?Math.max(e,6):34)*Math.PI/180,az=Math.PI*.95-a*.92+(e>-3?0:1.6),d=new V3(Math.cos(az)*Math.cos(el),Math.sin(el),Math.sin(az)*Math.cos(el)*.8+.12).normalize();
 sun.position.copy(d).multiplyScalar(200);sun.color.copy(L('s'));sun.intensity=mix(A.i,B.i,u)*(1-.8*ov);const h=L('h').lerp(grey,ov*.85),z=L('z').lerp(grey,ov*.8);hemi.color.copy(z).lerp(h,.55);hemi.groundColor.set(0x7d6c52).multiplyScalar(mix(.34,1,ss(-8,15,e)));hemi.intensity=mix(A.a,B.a,u)*(1+.7*ov)*1.7;
 const q=sky.material.uniforms;q.z.value.copy(z);q.h.value.copy(h);q.g.value.copy(L('g')).multiplyScalar(1-ov);q.sun.value.copy(d);q.cl.value=st.wx?1:.45;s.fog.color.copy(h);s.fog.density=st.wx===1?.0065:st.wx===2?.0075:.0011;
 const n=1-ss(0,11,e);mat.glass.emissiveIntensity=Math.max(n,ov*.35)*3.1;mat.flame.emissiveIntensity=n*5;for(const l of o.lamps)l.intensity=n*(l.userData.i||15);U.snow.value=st.wx===2?1:0;flakes.visible=st.wx===2;const w=new T.Color(1,1,1).lerp(h,.5).multiplyScalar(mix(.1,.9,ss(-8,16,e)));smoke.material.uniforms.c.value.copy(w);flakes.material.uniforms.c.value.copy(w).multiplyScalar(1.15);smoke.material.uniforms.o.value=st.wx?1:.8;const P=post.uniforms;P.sun.value.copy(d);P.sc.value.copy(L('g')).multiplyScalar(mix(.05,1,ss(-6,10,e))*(1-ov));P.hz.value.copy(h);P.nt.value=n;P.ex.value=mix(2.2,1.22,ss(-9,10,e));P.mist.value=st.wx===1?.011:st.wx===2?.010:mix(.0065,.0009,ss(6,30,e));P.cs.value=st.wx?0:ss(8,24,e)}
  // ---- the film stock. Scene -> RT (light, depth); a quarter-size glow; then tone and grain, or ink on paper built from depth, relief and light
  const RT = new T.WebGLRenderTarget(W, H, {type: T.HalfFloatType, samples: 4, depthTexture: new T.DepthTexture(W, H, T.UnsignedIntType)}), HF = {type: T.HalfFloatType, depthBuffer: false}, ACC = new T.WebGLRenderTarget(W, H, HF), AIR = new T.WebGLRenderTarget(W, H, HF), B1 = new T.WebGLRenderTarget(W / 4, H / 4, HF), B2 = B1.clone();
  const fs = new T.Mesh(new T.PlaneGeometry(2, 2)), ocam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), fsS = new T.Scene(), VS = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}'; fs.frustumCulled = false; fsS.add(fs);
  const pass = (f, u) => new T.ShaderMaterial({depthTest: false, depthWrite: false, uniforms: u, vertexShader: VS, fragmentShader: 'precision highp float;varying vec2 u;uniform sampler2D C;' + f}), draw = (m, t) => { fs.material = m; r.setRenderTarget(t); r.render(fsS, ocam) };
  const bright = pass('void main(){vec3 c=vec3(0.);for(int i=0;i<4;i++)c+=min(texture2D(C,u+(vec2(i&1,i>>1)*2.-1.)/vec2(1080.,1920.)).rgb,vec3(12.));c*=.25;float l=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c*smoothstep(.9,2.4,l),1.);}', {C: {value: RT.texture}}),
    blur = pass('uniform vec2 d;void main(){vec3 c=vec3(0.);float w=0.;for(int i=-8;i<=8;i++){float g=exp(-float(i*i)/26.);c+=texture2D(C,u+d*float(i)).rgb*g;w+=g;}gl_FragColor=vec4(c/w,1.);}', {C: {value: null}, d: {value: new T.Vector2()}}), copy = pass('void main(){gl_FragColor=vec4(texture2D(C,u).rgb,1.);}', {C: {value: ACC.texture}});
  const post = new T.ShaderMaterial({depthTest: false, depthWrite: false, transparent: true, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor,
    uniforms: {C: {value: RT.texture}, D: {value: RT.depthTexture}, G: {value: B1.texture}, X: {value: AIR.texture}, sq: {value: 0}, ex: {value: 1.22}, nt: {value: 0}, iv: {value: new T.Matrix4()}, eye: {value: new V3()}, k: {value: 0}, w: {value: 1}, nf: {value: new T.Vector2(.4, 1600)}, f: {value: 0}, snow: U.snow, foc: {value: 30}, dof: {value: 1}, sun: {value: new V3()}, sc: {value: new T.Color()}, hz: {value: new T.Color()}, mist: {value: 0}, by: {value: o.baseY || 0}, cs: {value: 0}, t: U.t, tn: {value: Math.tan((o.fov || 48) * Math.PI / 360)}},
    vertexShader: VS, fragmentShader: `precision highp float;varying vec2 u;uniform sampler2D C,D,G,X;uniform float sq,ex,nt;uniform mat4 iv;uniform vec3 eye,sun,sc,hz;uniform float k,w,f,snow,foc,dof,mist,by,cs,t,tn;uniform vec2 nf;const vec2 R=vec2(${W}.,${H}.);
float H(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}float N(vec2 p){vec2 i=floor(p),q=fract(p);q=q*q*(3.-2.*q);return mix(mix(H(i),H(i+vec2(1,0)),q.x),mix(H(i+vec2(0,1)),H(i+vec2(1,1)),q.x),q.y);}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}vec3 enc(vec3 c){return mix(c*12.92,1.055*pow(max(c,1e-5),vec3(1./2.4))-.055,step(.0031308,c));}
float iz(vec2 q){float d=texture2D(D,q).r;return ((nf.y+nf.x)-(d*2.-1.)*(nf.y-nf.x))/(2.*nf.x*nf.y);}
vec3 P(vec2 q){vec4 p=iv*vec4(q*2.-1.,texture2D(D,q).r*2.-1.,1.);return p.xyz/p.w;}float Lm(vec2 q){return dot(enc(aces(texture2D(C,q).rgb*(ex/1.22))),vec3(.3,.6,.1));}
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
// contact shadow: how much of the sky does the neighbourhood hide
float occ(vec3 p,vec3 n,float dist,float R1){float pr=min(R1/(dist*tn*2.),.075),a0=6.2832*fract(ign(gl_FragCoord.xy)+sq),s=0.;for(int i=0;i<16;i++){float q=sqrt((float(i)+.5)/16.)*pr,a=a0+float(i)*2.39996;vec3 v=P(u+vec2(cos(a)*R.y/R.x,sin(a))*q)-p;float l=dot(v,v);s+=max(0.,dot(n,v)-.02-dist*.0011)/(l+.03*R1)*smoothstep(R1*R1*2.2,R1*R1*.3,l);}return 1./(1.+s*R1*.17);}
vec3 lens(float z){float co=clamp(abs(z-1./foc)*foc*2.6-.35,0.,3.4)*dof*min(1.,26./foc);if(co<.35)return texture2D(X,u).rgb;vec3 c=vec3(0.);float a0=6.2832*fract(ign(gl_FragCoord.xy)+sq),sw=0.;for(int i=0;i<18;i++){float q=sqrt((float(i)+.5)/18.)*co*2.1,a=a0+float(i)*2.39996;vec2 uv=u+vec2(cos(a),sin(a))*q/R;float cz=clamp(abs(iz(uv)-1./foc)*foc*2.6-.35,0.,3.4),g=(iz(uv)>z?1.:clamp(cz+.15,0.,1.));c+=min(texture2D(X,uv).rgb,vec3(9.))*g;sw+=g;}return c/max(sw,1e-3);}
float hat(vec2 c,float sp,float th){float l=log2(sp),o=floor(l),fr=l-o,a=0.;for(int i=0;i<2;i++){float g=exp2(o+float(i));vec2 q=c/g;q.y+=(N(q*vec2(.12,.5))-.5)*.9;float v=abs(fract(q.y)-.5)*2.,wd=th*(.62+.76*N(q*vec2(.35,1.)));a+=(1.-smoothstep(wd-.22,wd+.22,v))*(i==0?1.-fr:fr);}return a;}
void main(){vec3 c;vec2 e=1./R;
#ifndef AIR
 if(k<.5)c=lens(iz(u));
#endif
float d=texture2D(D,u).r;bool sky=d>.99999;float z=iz(u),dist=1./z;vec3 p=P(u),V=normalize(p-eye);vec2 x=vec2(e.x*1.25,0.),y=vec2(0.,e.y*1.25);
 vec3 q1=P(u+x)-p,q2=p-P(u-x),r1=P(u+y)-p,r2=p-P(u-y),n=normalize(cross(dot(q1,q1)<dot(q2,q2)?q1:q2,dot(r1,r1)<dot(r2,r2)?r1:r2));if(dot(n,V)>0.)n=-n;
 float A=texture2D(C,u).a,ao=sky?1.:occ(p,n,dist,1.0)*mix(1.,occ(p,n,dist,3.6),.75);ao=mix(ao,1.,smoothstep(90.,260.,dist));

#ifdef AIR
 {c=texture2D(C,u).rgb;if(!sky){c*=mix(vec3(1.),mix(vec3(.30,.31,.35),vec3(1.),ao),.92);c*=1.-cs*.38*smoothstep(.46,.62,N(p.xz*.0105+t*.012)*.7+N(p.xz*.031)*.3)*smoothstep(45.,120.,dist);
   float b=.075,h0=eye.y-by,h1=p.y-by,m=mist*dist*(abs(h1-h0)<.05?exp(-b*h0):(exp(-b*max(h1,-4.))-exp(-b*h0))/(b*(h0-h1)));m=1.-exp(-max(m,0.));c=mix(c,hz+sc*pow(max(dot(V,sun),0.),5.)*.3,m*.92);}gl_FragColor=vec4(c,1.);return;}
#endif
 if(k<.5){c+=texture2D(G,u).rgb*.42;float l0=dot(c,vec3(.3,.6,.1));c=mix(c,l0*vec3(.80,.97,1.34),.6*(1.-smoothstep(.015,.16,l0)));c=aces(c*ex);float l=dot(c,vec3(.3,.6,.1));c=mix(vec3(l),c,.93);c=mix(c*vec3(.98,1.,1.03),c*vec3(1.05,1.,.93),smoothstep(.05,.6,l));c=enc(c);c=mix(c,c*c*(3.-2.*c),.22);}
 else if(k>1.5){
  // wood engraving: a black block, the light is cut out of it. Lamplight keeps its colour
  float L=Lm(u),a=0.,soft=smoothstep(.62,.96,A);vec3 raw=texture2D(C,u).rgb;
  if(!sky){vec2 j=(vec2(N(u*R*.045),N(u*R*.045+40.))-.5)*e*3.,us=u+j;float z1=iz(us),lw=mix(1.5,1.,smoothstep(12.,90.,dist));vec2 xx=x*lw,yy=y*lw;
   float ed=(abs(iz(us+xx)+iz(us-xx)-2.*z1)+abs(iz(us+yy)+iz(us-yy)-2.*z1))/z1,sil=smoothstep(.03,.12,ed)*soft*(1.-smoothstep(50.,190.,dist));
   float g=abs(Lm(us+x)-Lm(us-x))+abs(Lm(us+y)-Lm(us-y)),tx=smoothstep(.06,.26,g)*(1.-smoothstep(18.,80.,dist))*mix(.25,1.,soft);
   vec2 tg=normalize(vec2(-n.z,n.x)+1e-4);bool fl=abs(n.y)>.72;vec2 co=fl?p.xz:vec2(dot(p.xz,tg),p.y);if(A<.9)co=vec2(dot(p.xz,normalize(vec2(-V.z,V.x))),p.y);
   float sp=dist*.0054,T1=pow(L,.86)*1.42-.02-(1.-ao)*mix(.18,.34,soft);if(A<.7)T1*=.92;T1*=1.-tx*.7;
   float h1=hat(mat2(.82,-.57,.57,.82)*co,sp,clamp(T1*1.05,0.,.86))*step(.05,T1),h2=hat(mat2(.5,.866,-.866,.5)*co,sp*.95,clamp((T1-.42)*1.4,0.,.9))*step(.42,T1);
   a=max(h1,h2)*(.62+.38*smoothstep(.05,.5,T1));if(A<.7)a=mix(a,clamp(T1*T1*1.15,0.,.95),.8);a=max(a,smoothstep(.74,.92,L)*(1.-tx*.6));a=max(a,sil*(.18+.5*L));a*=mix(1.,.62,smoothstep(70.,420.,dist));}
  else{vec2 co=vec2(atan(V.x,V.z),V.y)*100.;a=hat(co,.36,clamp(L*1.05-.05,0.,.7))*.55;}
  float wm=smoothstep(.42,.80,1.-raw.b/max(raw.r,1e-3))*smoothstep(.10,.42,L)*nt;vec3 cut=mix(vec3(.86,.85,.81),vec3(1.,.72,.34),wm);
  c=mix(vec3(.040,.043,.055),cut,clamp(a,0.,1.)*(.86+.14*N(u*R*.03)));c+=cut*L*L*.10+texture2D(G,u).rgb*vec3(.20,.17,.13)*nt;}
 else{vec2 uo=u;float L=Lm(u);vec3 paper=vec3(.925,.888,.84)*(.95+.06*N(u*R*.35)+.04*N(u*R*.05)+.02*N(u*R*vec2(.02,.9))),ink=vec3(.075,.066,.062);float a=0.;
  if(!sky){vec2 j=(vec2(N(u*R*.045),N(u*R*.045+40.))-.5)*e*3.4,us=u+j;float z1=iz(us),lw=mix(1.7,1.,smoothstep(12.,90.,dist))*(.75+.6*N(u*R*.02+9.));vec2 xx=x*lw,yy=y*lw;
   float ed=(abs(iz(us+xx)+iz(us-xx)-2.*z1)+abs(iz(us+yy)+iz(us-yy)-2.*z1))/z1,soft=smoothstep(.62,.96,A),sil=smoothstep(.022,.10,ed)*mix(1.,.28,smoothstep(25.,170.,dist))*mix(.16,1.,soft);
   float g=abs(Lm(us+x)-Lm(us-x))+abs(Lm(us+y)-Lm(us-y)),tx=smoothstep(.10,.34,g)*.60*(1.-smoothstep(18.,75.,dist))*mix(.12,1.,soft);
   vec2 tg=normalize(vec2(-n.z,n.x)+1e-4);bool fl=abs(n.y)>.72;vec2 co=fl?p.xz:vec2(dot(p.xz,tg),p.y);if(A<.9)co=vec2(dot(p.xz,normalize(vec2(-V.z,V.x))),p.y);
   float sp=dist*.0058;mat2 m1=mat2(.82,-.57,.57,.82),m2=mat2(.5,.866,-.866,.5);float far=smoothstep(70.,420.,dist),T1=mix(L*1.5+.10,1.,snow*.12);if(fl)T1+=.07;T1-=(1.-ao)*mix(.24,.50,soft);if(A<.7)T1+=.16;
   float h1=hat(m1*co,sp,clamp((.80-T1)*.95,0.,.78))*step(.02,.80-T1),h2=hat(m2*co,sp*.95,clamp((.44-T1)*1.3,0.,.8))*step(.01,.44-T1);
   a=max(h1*.74,h2*.84);a=1.-(1.-a)*(1.-tx);a*=mix(1.,.34,far);a=1.-(1.-a)*(1.-sil*.95);a=max(a,smoothstep(.14,.02,L)*.88);a*=1.-min(mist*40.,1.2)*smoothstep(30.,240.,dist)*.35;}
  else a=.10*smoothstep(.75,.25,L)+.16*(1.-smoothstep(.0,.5,L));
  float wash=(1.-smoothstep(.0,.62,L))*.28+(1.-ao)*.16;c=mix(paper*(1.-wash),ink,clamp(a,0.,1.)*(.84+.16*N(u*R*.02)));}
 vec2 v=(u-.5)*vec2(.95,1.05);c*=1.-(k<.5?.34:.42)*smoothstep(.12,.62,dot(v,v)*1.6);c+=(H(u*R+f)-.5)*.024;gl_FragColor=vec4(c*w,w);}`}); 
  const air = new T.ShaderMaterial({depthTest: false, depthWrite: false, blending: T.NoBlending, defines: {AIR: 1}, uniforms: post.uniforms, vertexShader: VS, fragmentShader: post.fragmentShader});
  // ---- one moment: everything is a function of t, so a frame is the same live or recorded
  let focus = 30;
  function shot(t, w, target, jx, jy, i = 0) {
    U.t.value = t + 20; if (!st.free) focus = o.drone(t, cam) || focus; else focus = st.focus || 25;
    if (jx || jy) cam.setViewOffset(W, H, jx, jy, W, H); else cam.clearViewOffset(); cam.updateMatrixWorld(); flakes.material.uniforms.eye.value.copy(cam.position);
    r.setRenderTarget(RT); r.render(s, cam); const q = post.uniforms; q.iv.value.multiplyMatrices(cam.matrixWorld, cam.projectionMatrixInverse); q.eye.value.copy(cam.position); q.k.value = st.look; q.w.value = w; q.f.value = (t * 97) % 61; q.sq.value = ((Math.round(t * FPS) * 5 + i) * .618034) % 1; q.foc.value = focus; q.dof.value = st.dof;
    if (st.look !== 1) { if (!st.look) draw(air, AIR); draw(bright, B1); for (const m of [1, 2.6]) { blur.uniforms.C.value = B1.texture; blur.uniforms.d.value.set(m * 4 / W, 0); draw(blur, B2); blur.uniforms.C.value = B2.texture; blur.uniforms.d.value.set(0, m * 4 / H); draw(blur, B1) } }
    r.autoClear = false; draw(post, target); r.autoClear = true; r.info.reset();
  }
  function frame(t, n = 1) { const clr = x => { r.setRenderTarget(x); r.setClearColor(0, 0); r.clear() }; if (n === 1) { clr(null); shot(t, 1, null, 0, 0) } else { clr(ACC); for (let i = 0; i < n; i++) shot(t + (i / n - .5) * .5 / FPS, 1 / n, ACC, ((i * 2 + 1) % n) / n - .5, (i + .5) / n - .5, i); draw(copy, null) } }
  const relight = () => { light(); r.shadowMap.needsUpdate = true }; relight();
  // ---- recording: the clock stops, every frame is drawn and handed to the encoder
// Browsers differ in what the encoder hands back (Firefox may leave out decoderConfig), so the H.264 header is read from the stream itself.
const nals=d=>{const o1=[],n=d.length;if(d[0]===0&&d[1]===0&&(d[2]===1||(d[2]===0&&d[3]===1))){let i=0,st0=-1;while(i<n-2){if(d[i]===0&&d[i+1]===0&&d[i+2]===1){if(st0>=0)o1.push(d.subarray(st0,d[i-1]===0?i-1:i));st0=i+3;i+=3}else i++}if(st0>=0)o1.push(d.subarray(st0));return o1}
 for(let i=0;i+4<n;){const l=d[i]*16777216+(d[i+1]<<16)+(d[i+2]<<8)+d[i+3];if(l<=0||i+4+l>n)return[];o1.push(d.subarray(i+4,i+4+l));i+=4+l}return o1};
function pack(id,cfg,data,box){if(id!=='avc')return data;const u=nals(data),keep=[];for(const x of u){const k=x[0]&31;if(k===7)box.sps??=x.slice();else if(k===8)box.pps??=x.slice();else if(k!==9)keep.push(x)}if(!u.length)return data;const out=new Uint8Array(keep.reduce((q,x)=>q+4+x.length,0));let i=0;for(const x of keep){new DataView(out.buffer).setUint32(i,x.length);out.set(x,i+4);i+=4+x.length}return out}
const REC709={primaries:'bt709',transfer:'bt709',matrix:'bt709',fullRange:false};
function header(id,cfg,box){const g=box.dc||{};let description=g.description;if(id==='avc'&&!description){const {sps:a,pps:b}=box;if(!a||!b)return null;description=new Uint8Array([1,a[1],a[2],a[3],255,225,a.length>>8,a.length&255,...a,1,b.length>>8,b.length&255,...b])}
 if(id==='hevc'&&!description)return null;const c=g.colorSpace,full=c&&c.primaries&&c.transfer&&c.matrix;return {codec:g.codec||cfg.codec,codedWidth:W,codedHeight:H,description,colorSpace:full?{primaries:c.primaries,transfer:c.transfer,matrix:c.matrix,fullRange:!!c.fullRange}:REC709}}
// The hardware encoder starts a film stingy and catches up at the second keyframe, which shows as a pop. So it warms up on one second that is thrown away.
async function encode(id,cfg,frames,draw,step,warm=0){const got=[],box={};let bad=null;const en=new VideoEncoder({output:(c,m)=>{const d=new Uint8Array(c.byteLength);c.copyTo(d);if(m?.decoderConfig)box.dc??=m.decoderConfig;got.push({d:pack(id,cfg,d,box),key:c.type==='key',t:c.timestamp})},error:e=>bad=e});
 en.configure(cfg);for(let j=-warm;j<frames;j++){const i=Math.max(j,0);if(bad)throw bad;draw(j<0?-1-j:j,j<0);const f=new VideoFrame(canvas,{timestamp:Math.round((j+warm)*1e6/FPS),duration:Math.round(1e6/FPS)});en.encode(f,{keyFrame:j===-warm||(j>=0&&j%60===0)});f.close();while(en.encodeQueueSize>3&&!bad)await new Promise(q=>setTimeout(q,1));if(step&&j>=0)await step(i)}
 await en.flush();if(bad)throw bad;en.close();const cut=Math.round(warm*1e6/FPS)-1000;for(let i=got.length;i--;)if(got[i].t<cut)got.splice(i,1);const head=header(id,cfg,box);if(!head||!got.length||!got[0].key)throw Error('ελλιπής έξοδος '+cfg.codec);return {got,head}}
async function record({n=4,frames=Math.round(o.DUR*FPS),say=()=>{},bar=()=>{}}={}){const M=await import('mp4-muxer');if(!self.VideoEncoder)throw Error('Ο browser δεν γράφει βίντεο. Δοκίμασε την τελευταία έκδοση του Chrome, του Edge ή του Firefox.');
 // try each encoder on three real frames first; the one that gives a complete stream does the film
 let pick=null,why='';say('Δοκιμάζω τον κωδικοποιητή…');for(const [codec,id] of[['avc1.640028','avc'],['avc1.4d0028','avc'],['avc1.42e028','avc'],['vp09.00.40.08','vp9'],['av01.0.08M.08','av1']]){for(const [hardwareAcceleration,bitrateMode] of[['prefer-hardware','constant'],['prefer-hardware','variable'],['no-preference','variable']]){const c={codec,width:W,height:H,bitrate:18e6,bitrateMode,framerate:FPS,hardwareAcceleration};if(id==='avc')c.avc={format:'annexb'};
  try{if(!(await VideoEncoder.isConfigSupported(c)).supported)continue;await encode(id,c,3,i=>frame(i/FPS));pick=[c,id];break}catch(e){why=e.message||String(e)}}if(pick)break}
 if(!pick)throw Error('Δεν βρήκα κωδικοποιητή βίντεο σε αυτόν τον browser. '+why);
 const t0=performance.now(),{got,head}=await encode(pick[1],pick[0],frames,(i,w)=>frame(i/FPS,w?1:n),async i=>{if(i%4===3){bar((i+1)/frames);say(`Γράφω καρέ ${i+1} από ${frames}`);await new Promise(q=>setTimeout(q))}},Math.min(30,frames));
 // chunks come in decoding order; if the encoder reorders frames, give each its own offset
 const pts=got.map(g=>g.t),ord=[...pts].sort((a,b)=>a-b),lag=Math.max(0,...pts.map((t,i)=>ord[i]-t)),target=new M.ArrayBufferTarget(),mx=new M.Muxer({target,video:{codec:pick[1],width:W,height:H,frameRate:FPS},fastStart:'in-memory',firstTimestampBehavior:'offset'}),fd=Math.round(1e6/FPS);
 got.forEach((g,i)=>mx.addVideoChunkRaw(g.d,g.key?'key':'delta',g.t,fd,i?undefined:{decoderConfig:head},lag?g.t-ord[i]+lag:undefined));mx.finalize();
 const s1=(performance.now()-t0)/1000;return {blob:new Blob([target.buffer],{type:'video/mp4'}),s1,frames:got.length,n,codec:pick[1]}}
  const gl = r.getContext(), gi = gl.getExtension('WEBGL_debug_renderer_info');
  return {st, cam, pose: t => o.drone(t, cam), frame, relight, record, renderer: r, gpu: gi ? gl.getParameter(gi.UNMASKED_RENDERER_WEBGL) : 'άγνωστη'};
}
