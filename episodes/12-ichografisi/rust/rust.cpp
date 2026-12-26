// "Rust": everything is iron oxide dust, the stuff a tape is made of. The recorded voice moves it.
// Own CPU renderer: opaque lit grains with a z-buffer, 8 jittered passes a frame (lens, shutter), additive dust, reel-shaped sun with light shafts.
// usage: rust from to step NS out   (raw rgb24 frames to stdout) | rust count t...
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
#include <vector>
#include <algorithm>
#include <cstdint>
using namespace std; typedef uint32_t u32;
const int W=1080,H=1920; const float PI=3.14159265f;
struct V{float x,y,z;}; 
static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};} static inline V operator*(V a,V b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline V norm(V a){return a*(1/sqrtf(dot(a,a)+1e-20f));} static inline V mix(V a,V b,float t){return a+(b-a)*t;}
static inline float mix(float a,float b,float t){return a+(b-a)*t;}
static inline float clamp(float x,float a=0,float b=1){return x<a?a:x>b?b:x;}
static inline float ss(float a,float b,float x){x=clamp((x-a)/(b-a));return x*x*(3-2*x);}
static inline u32 hs(u32 x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
static inline float uf(u32 h){return (h>>8)*(1.f/16777216.f);}
static inline float h1(u32 a,u32 b=0){return uf(hs(a*0x9E3779B1u+b*0x85EBCA6Bu+77));}
static inline float vn(float x,float z){int i=(int)floorf(x),j=(int)floorf(z);float u=x-i,v=z-j;u=u*u*(3-2*u);v=v*v*(3-2*v);
  auto q=[&](int a,int b){return h1((u32)(i+a)*73856093u^(u32)(j+b)*19349663u);};return mix(mix(q(0,0),q(1,0),u),mix(q(0,1),q(1,1),u),v)-.5f;}

// ---------- keyed values over time ----------
struct K{float t,v;};
template<int N> float key(const K(&k)[N],float t){ if(t<=k[0].t)return k[0].v; for(int i=1;i<N;i++)if(t<k[i].t){float u=(t-k[i-1].t)/(k[i].t-k[i-1].t);
   // cubic hermite with finite differences: no stops at the keys
   float d=k[i].t-k[i-1].t,m0=i>1?(k[i].v-k[i-2].v)/(k[i].t-k[i-2].t):0,m1=i<N-1?(k[i+1].v-k[i-1].v)/(k[i+1].t-k[i-1].t):0;
   if((k[i].v-k[i-1].v)==0)m0=m1=0; float u2=u*u,u3=u2*u; return (2*u3-3*u2+1)*k[i-1].v+(u3-2*u2+u)*d*m0+(-2*u3+3*u2)*k[i].v+(u3-u2)*d*m1;} return k[N-1].v;}
const K cy[]={{0,3.4},{3,2.6},{5.6,2.2},{7.6,1.35},{9.9,1.5},{11.6,5.6},{15,5.6},{18.2,5.0},{19.6,2.0},{20.4,1.25},{22.6,1.5},{23.6,4.0},{25.2,24},{27.2,46},{30,76},{32.4,84},{34.6,44},{36.2,24},{38.2,15},{40.5,8}};
const K cz[]={{0,-6},{5.6,2},{8,4},{9.9,5},{11.6,0},{13.6,1.8},{15.6,.7},{18,-.4},{19.6,2},{20.4,6.2},{22.8,3.6},{25,-6},{30,-40},{33,-36},{36,0},{40.5,60}};
const K cx[]={{0,-1.2},{5.6,.8},{8,0},{11.2,-3.4},{14.4,.6},{18,1.5},{20.4,-2.3},{22.8,-2.9},{25,-1},{28,0},{40,0}};
const K cp[]={{0,.05},{5.6,.03},{7.6,-.17},{9.8,-.15},{11.6,0},{18,.0},{20.4,.06},{22.6,.03},{24.4,-.10},{27.2,-.17},{32,-.20},{34.6,-.02},{36.6,.12},{38.6,.08},{40.5,.0}};
const K cw[]={{0,.02},{5.6,-.02},{8,0},{11.2,.30},{14.4,-.02},{18,-.10},{20.4,.24},{22.8,.27},{25,.05},{28,0},{40,0}};
const K cf[]={{0,1500},{5.6,1600},{8,1750},{11.4,1844},{18,1844},{20.4,1500},{25,1420},{40,1420}};
const K cfo[]={{0,24},{5.6,18},{7.8,5.5},{9.9,6},{11.5,11},{15.5,11.5},{16.5,4.4},{17.2,4.35},{18.2,4.8},{19.6,9},{20.4,9.2},{22.8,11},{25,60},{27,300},{40,500}};
const K cap[]={{0,.05},{5.6,.05},{7.8,.05},{11.5,.075},{18,.075},{20.4,.026},{23,.022},{25,.03},{40,.03}};
// light: sun colour (r,g,b), sky strength, reel elevation, reel radius, sun height
const K sr[]={{0,1.0},{6,1.0},{8.3,.74},{18,.74},{20.4,1.0},{33,1.0},{36,.78},{40,.70}},sg[]={{0,.20},{5.5,.22},{8.3,.72},{18,.72},{20.4,.40},{27,.45},{33,.50},{36,.74},{40,.76}},sb[]={{0,.035},{5.5,.04},{8.3,.80},{18,.80},{20.4,.13},{27,.16},{33,.22},{36,.76},{40,.88}};
const K si[]={{0,1.25},{5.4,1.1},{7,.42},{9.6,.38},{11.2,.10},{18,.10},{20,.75},{23,.95},{27,1.1},{33,.9},{36,.6},{38.5,.5},{40.5,.26}};
const K re[]={{0,.16},{5.5,.13},{8,.20},{18,.2},{20.4,.17},{24,.17},{28,.05},{33,.10},{36,.2},{40.5,.24}},rr[]={{0,.20},{8,.16},{18,.16},{20.4,.19},{25,.17},{40,.17}};
const K sh_[]={{0,.30},{8,.14},{18,.2},{20.4,.30},{26,.34},{40,.34}};

float T; V C; float yaw,pit,F,Zf,Ap; V cX,cY,cZ; V sun,Ls; float skyI,rel,rad,rot; int SUB,NS; float lensx[1024],lensy[1024];
void setcam(float t){T=t;C={key(cx,t),key(cy,t),key(cz,t)};yaw=key(cw,t);pit=key(cp,t);F=key(cf,t);Zf=key(cfo,t);Ap=key(cap,t);
  float sy=sinf(yaw),cyw=cosf(yaw),sp=sinf(pit),cpp=cosf(pit);cZ={sy*cpp,sp,cyw*cpp};cX={cyw,0,-sy};cY=cross(cZ,cX);
  sun={key(sr,t),key(sg,t),key(sb,t)};skyI=key(si,t);rel=key(re,t);rad=key(rr,t);Ls=norm({.10f,key(sh_,t),1});rot=t*.55f;}
vector<float> zb(W*H),cov(W*H); vector<V> col(W*H),acc(W*H),add_(W*H);

static V fogc(V d){ // d unit direction from the camera
  float el=d.y, az=atan2f(d.x,d.z); float g=expf(-fabsf(el)*5.5f), s=expf(-(az*az+(el-rel)*(el-rel))*7.f);
  return sun*(skyI*(.030f*g+.18f*s*g+.030f*s))+V{.003f,.0028f,.0035f};}
static inline V fog(V c,V p,float k=1){V d=p-C;float D=sqrtf(dot(d,d));float f=1-expf(-D*.0011f*k*(1+ (20.f/(20+fabsf(C.y)))*1.6f));return mix(c,fogc(d*(1/D)),f);}

static inline bool proj(V p,u32 h,float&sx,float&sy,float&z){V d=p-C;z=dot(d,cZ);if(z<.12f)return false;float iz=1/z;float coc=Ap*F*(iz-1/Zf);int l=(h*2654435761u+SUB*389u)>>22;
  sx=W*.5f+dot(d,cX)*iz*F+lensx[l]*coc;sy=H*.5f-dot(d,cY)*iz*F+lensy[l]*coc;return true;}
static void pt(V p,V c,float r,u32 h){float sx,sy,z;if(!proj(p,h,sx,sy,z))return;float rp=r*F/z;
  if(rp<.72f){int x=(int)floorf(sx),y=(int)floorf(sy);if((unsigned)x>=W||(unsigned)y>=H)return;int i=y*W+x;if(z<zb[i]){zb[i]=z;col[i]=c;}return;}
  if(rp>26)rp=26;int x0=max(0,(int)ceilf(sx-rp-.5f)),x1=min(W-1,(int)floorf(sx+rp-.5f)),y0=max(0,(int)ceilf(sy-rp-.5f)),y1=min(H-1,(int)floorf(sy+rp-.5f));
  if(rp<2.2f){for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){int i=y*W+x;if(z<zb[i]){zb[i]=z;col[i]=c;}}return;}
  float q=1/rp;for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float u=(x+.5f-sx)*q,v=(y+.5f-sy)*q,k=u*u+v*v;if(k>1)continue;int i=y*W+x;float zz=z-r*(1-k);if(zz<zb[i]){zb[i]=zz;col[i]=c*(.62f-.75f*v+.35f*k);}}}
static void ad(V p,V c,float r,u32 h,float maxr=30){float sx,sy,z;if(!proj(p,h,sx,sy,z))return;float rp=r*F/z;float e=1;if(rp<.6f){e=rp*rp/.36f;int x=(int)floorf(sx),y=(int)floorf(sy);if((unsigned)x>=W||(unsigned)y>=H)return;int i=y*W+x;if(z<zb[i])add_[i]=add_[i]+c*e;return;}
  if(rp>maxr)rp=maxr;int x0=max(0,(int)ceilf(sx-rp-.5f)),x1=min(W-1,(int)floorf(sx+rp-.5f)),y0=max(0,(int)ceilf(sy-rp-.5f)),y1=min(H-1,(int)floorf(sy+rp-.5f));float q=1/rp;
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float u=(x+.5f-sx)*q,v=(y+.5f-sy)*q;if(u*u+v*v>1.1f)continue;int i=y*W+x;if(z<zb[i])add_[i]=add_[i]+c;}}

// ---------- the voice ----------
const int NB=48; vector<float> S; int SN;
static inline float voice(float t,float b){float k=t*100;if(k<0||k>=SN-2)return 0;b=fabsf(b);b=fmodf(b,2*(NB-1));if(b>NB-1)b=2*(NB-1)-b;if(b>NB-1.001f)b=NB-1.001f;int i=(int)k,j=(int)b;float u=k-i,v=b-j;const float*p=&S[i*NB+j];return mix(mix(p[0],p[1],v),mix(p[NB],p[NB+1],v),u);}
const float Z1=74,C1=36; const float Z2=11.2f,C2=5.2f; float TE; // TE: when "tease" starts
static inline float wave1(float x,float z,float t){ // the shout: mountains that run at us
  float dx=x-0,dz=Z1-z,r=sqrtf(dx*dx+dz*dz);float ta=t+1.25f-r/C1;if(ta<-.3f||ta>5.7f)return 0;float th=atan2f(dx,dz);
  float b=20+fabsf(th)*48+vn(x*.09f,z*.09f)*8.f;float a=voice(ta,b);float D=hypotf(x-C.x,z-C.z);
  float n=.72f+.75f*vn(x*.33f,z*.33f)+.42f*vn(x*1.1f,z*1.1f)+.20f*vn(x*3.3f,z*3.3f)+.09f*vn(x*9,z*9);return a*n*27.f*(ss(4,30,D)+.16f*ss(1.5f,7,D)*(1-ss(10,30,D)))*mix(.34f,.9f,ss(1.5f,9,fabsf(x-C.x*.5f)))*ss(2,16,r);}
static inline float wave2(float x,float z,float t){float dz=Z2-z,r=sqrtf(x*x+dz*dz);float ta=t+.10f-r/C2;if(ta<TE-.02f||ta>TE+1.2f)return 0;float th=atan2f(x,dz);
  float a=(voice(ta,4)+voice(ta,9)+voice(ta,15)+voice(ta,22))*.25f*(.8f+.4f*voice(ta,3+fabsf(th)*9));return a*.62f/(1+r*.13f)*sinf(r*8.2f-t*26);}
static inline float base(float x,float z,float s){float h=.55f*vn(x*.045f,z*.045f)+.14f*vn(x*.31f,z*.31f);if(s<.5f)h+=.022f*vn(x*2.3f,z*2.3f);if(s<.05f)h+=.012f*sinf(z*7.5f+x*.8f+5*vn(x*.6f,z*.6f))+.006f*vn(x*19,z*19);return h;}
static float ground(float x,float z,float t,float s){float h=base(x,z,s);if(t<7.4f)h+=wave1(x,z,t);if(t>TE-.2f&&t<TE+4)h+=wave2(x,z,t);return h;}

struct Ring{int nx,nz,i0,j0;float sx,sz;vector<float>h0,h1,sh;}; vector<Ring> R;
float flatten=0;
void buildground(float t0,float t1){R.clear();float hc=max(.25f,C.y);float D=.9f;const float far=3600;float tanx=W*.5f/F+.05f;
  while(D<far){float D2=D*2;float z1=D>hc?sqrtf(D*D-hc*hc):-1e9,z2=D2>hc?sqrtf(D2*D2-hc*hc):-1e9;if(z2<-1e8){D=D2;continue;}if(z1<-1e8)z1=-min(1.f,hc);
    Ring r;r.sx=2.1f*D/F;float an=clamp(D/hc*.28f,1,6);r.sz=r.sx*an;float hw=tanx*(D2+hc*.2f)*1.02f+fabsf(sinf(yaw))*0;float xm=C.x+tanf(yaw)*(z1+z2)*.5f,slack=fabsf(tanf(yaw))*(z2-z1)*.5f;
    r.i0=(int)floorf((xm-hw-slack)/r.sx);r.nx=(int)((2*(hw+slack))/r.sx)+2;r.j0=(int)floorf((C.z+z1)/r.sz)-1;r.nz=(int)((z2-z1)/r.sz)+3;
    r.h0.resize((size_t)r.nx*r.nz);r.h1.resize(r.h0.size());r.sh.resize(r.h0.size());bool mv=(t0<7.4f)||(t0>TE-.2f&&t0<TE+4);
    for(int j=0;j<r.nz;j++){float z=(r.j0+j+.5f)*r.sz;for(int i=0;i<r.nx;i++){float x=(r.i0+i+.5f)*r.sx;size_t k=(size_t)j*r.nx+i;r.h0[k]=ground(x,z,t0,r.sx);r.h1[k]=mv?ground(x,z,t1,r.sx):r.h0[k];}}
    R.push_back(move(r));D=D2;}
  float tl=Ls.y/Ls.z,txz=Ls.x/Ls.z; // shadows: sweep from the sun towards us
  for(int q=(int)R.size()-1;q>=0;q--){Ring&r=R[q];vector<float> line(r.nx,-1e9f),nl(r.nx);
    if(q+1<(int)R.size()){Ring&f=R[q+1];for(int i=0;i<r.nx;i++){int k=(int)floorf((r.i0+i+.5f)*r.sx/f.sx)-f.i0;if(k>=0&&k<f.nx)line[i]=max(f.sh[k],f.h0[k]);}}
    for(int j=r.nz-1;j>=0;j--){float off=txz*r.sz/r.sx;int o=(int)floorf(off);float fr=off-o;for(int i=0;i<r.nx;i++){int a=i+o,b=a+1;float v=a>=0&&b<r.nx?mix(line[a],line[b],fr):-1e9f;r.sh[(size_t)j*r.nx+i]=v-tl*r.sz;}
      for(int i=0;i<r.nx;i++){size_t k=(size_t)j*r.nx+i;line[i]=max(r.sh[k],r.h0[k]);}}}}
// lattice of the tanks
const int TX=125,TZ=280; const float SX=6.2f,SZ=10.5f,TZ0=13.5f; const int MX=310,MZ=525; vector<float> smap; float smL=-1;
struct P{V p,n;float a;}; vector<P> tank; int NT;
static float tborn(int i,int j){int c=abs(i-TX/2);if(j==0&&c==0)return 20.35f;float u=(j+ .9f*c*SX/SZ)/ (float)TZ;return 23.0f+3.3f*powf(clamp(u),.62f)+.12f*h1(i,j);}
static float rise(int i,int j,float t){float d=(i==TX/2&&j==0)?1.5f:.55f;float u=clamp((t-tborn(i,j))/d);return 1-powf(1-u,3);}
static float tgone(int i,int j){return 36.5f+1.5f*(j/(float)TZ)*.8f+.5f*h1(i*7+3,j);}
static float shT(V p,float s){if(s<=0)return 1;float gx=p.x-p.y*Ls.x/Ls.y,gz=p.z-p.y*Ls.z/Ls.y;float u=(gx+SX*.5f)/SX,v=(gz-TZ0+SZ*.5f)/SZ;u-=floorf(u);v-=floorf(v);float m=smap[(int)(v*MZ*.9999f)*MX+(int)(u*MX*.9999f)]*s;return 1-clamp((m-p.y-.05f)*9);}
static inline V shade(V p,V n,V al,float s,u32 h){V v=norm(C-p);float d=max(0.f,dot(n,Ls)),nv=max(0.f,dot(n,v));float rim=powf(1-nv,4)*(.25f+.75f*clamp(dot(n,Ls)+.35f));float a=.5f+.5f*n.y;
  V c=al*(sun*(skyI*(2.6f*d*s+.05f*a))+V{.010f,.012f,.016f}*a);c=c+sun*(skyI*1.1f*rim*s*.6f);if((h&511)==7)c=c+sun*(skyI*4.f*uf(hs(h+1))*s*(d+.15f));return c;}
void drawground(){for(size_t q=0;q<R.size();q++){Ring&r=R[q];bool tk=T>20.3f&&T<39.5f;for(int j=1;j<r.nz-1;j++){float z0=(r.j0+j+.5f)*r.sz;for(int i=1;i<r.nx-1;i++){
   u32 h=hs((u32)(r.i0+i)*2246822519u^(u32)(r.j0+j)*3266489917u^(u32)(q*77777));size_t k=(size_t)j*r.nx+i;float a=(SUB+uf(h))/NS;float y=mix(r.h0[k],r.h1[k],a);
   float x=(r.i0+i+.5f+(uf(hs(h+31))-.5f)*.8f)*r.sx,z=z0+(uf(hs(h+57))-.5f)*.8f*r.sz;
   V n=norm({(r.h0[k-1]-r.h0[k+1])/(2*r.sx),1,(r.h0[k-r.nx]-r.h0[k+r.nx])/(2*r.sz)});n=norm(n+V{uf(hs(h+3))-.5f,(uf(hs(h+5))-.5f)*.6f,uf(hs(h+7))-.5f}*.75f);
   float s=clamp(1-(r.sh[k]-r.h0[k])*3.f/(.06f+r.sz));V p{x,y,z};
   if(tk){int ti=(int)floorf(x/SX+.5f)+TX/2,tj=(int)floorf((z-TZ0)/SZ+.5f);float sg=0;if(ti>=0&&ti<TX&&tj>=-1&&tj<TZ){sg=rise(ti,max(0,tj),T);if(T>36)sg*=1-ss(0,1.2f,T-tgone(ti,max(0,tj)));}V q2=p;q2.y=0;s*=mix(1,shT(q2,sg),.92f);}
   float g=.55f+.75f*uf(hs(h+11));V al=V{.40f,.19f,.105f}*g;if((h>>20&15)==3)al=V{.16f,.10f,.08f};V c=fog(shade(p,n,al,s,h),p);
   float rr=r.sx*.62f;pt(p,c,rr,h);
   // close the gaps on steep slopes that face us
   float dy=y-mix(r.h0[k-r.nx],r.h1[k-r.nx],a);if(dy>r.sx*1.2f){int m=min(90,(int)(dy/(r.sx*1.1f))+1);V cs=fog(shade(p,norm({n.x*.6f,.25f,-1}),al,0,1)*1.6f+c*.05f,p);for(int w=1;w<m;w++){float f=w/(float)m;pt({x,y-dy*f,z-r.sz*f},cs*(.55f+.9f*h1(h,w)),rr*1.45f,h+w);}}
  }}}}
// ---------- tank (T-34, simplified), points on surfaces ----------
struct Tri{V a,b,c;float al;}; vector<Tri> tris;
void quad(V a,V b,V c,V d,float al){tris.push_back({a,b,c,al});tris.push_back({a,c,d,al});}
void hexa(V lo[4],V hi[4],float al){for(int i=0;i<4;i++){int j=(i+1)%4;quad(lo[i],lo[j],hi[j],hi[i],al);}quad(hi[0],hi[1],hi[2],hi[3],al);quad(lo[3],lo[2],lo[1],lo[0],al);}
void box(float x0,float x1,float y0,float y1,float z0,float z1,float al){V lo[4]={{x0,y0,z0},{x1,y0,z0},{x1,y0,z1},{x0,y0,z1}},hi[4]={{x0,y1,z0},{x1,y1,z0},{x1,y1,z1},{x0,y1,z1}};hexa(lo,hi,al);}
void cyl(V a,V b,float r0,float r1,int n,float al){V d=norm(b-a),u=norm(cross(d,fabsf(d.y)<.9f?V{0,1,0}:V{1,0,0})),v=cross(d,u);for(int i=0;i<n;i++){float p=2*PI*i/n,q=2*PI*(i+1)/n;V e=u*cosf(p)+v*sinf(p),f=u*cosf(q)+v*sinf(q);quad(a+e*r0,a+f*r0,b+f*r1,b+e*r1,al);tris.push_back({a,a+f*r0,a+e*r0,al});tris.push_back({b,b+e*r1,b+f*r1,al});}}
void sample(vector<P>&out,int n){vector<float> ar;float s=0;for(auto&t:tris){V c=cross(t.b-t.a,t.c-t.a);s+=.5f*sqrtf(dot(c,c));ar.push_back(s);}for(int i=0;i<n;i++){float r=h1(i,1)*s;int k=lower_bound(ar.begin(),ar.end(),r)-ar.begin();Tri&t=tris[min(k,(int)tris.size()-1)];float u=h1(i,2),v=h1(i,3);if(u+v>1){u=1-u;v=1-v;}out.push_back({t.a+(t.b-t.a)*u+(t.c-t.a)*v,norm(cross(t.b-t.a,t.c-t.a)),t.al});}}
void maketank(){tris.clear();box(-1,1,.42f,1.02f,-2.7f,2.75f,.5f);{V lo[4]={{-1.5f,1.0f,-2.85f},{1.5f,1.0f,-2.85f},{1.5f,1.0f,2.95f},{-1.5f,1.0f,2.95f}},hi[4]={{-1.08f,1.62f,-1.72f},{1.08f,1.62f,-1.72f},{1.08f,1.62f,2.35f},{-1.08f,1.62f,2.35f}};hexa(lo,hi,1);}
  {V lo[4]={{-1,.55f,-2.7f},{1,.55f,-2.7f},{1.5f,1.0f,-2.85f},{-1.5f,1.0f,-2.85f}};quad(lo[0],lo[1],lo[2],lo[3],.8f);}
  for(int s=-1;s<=1;s+=2){box(min(s*1.0f,s*1.55f),max(s*1.0f,s*1.55f),1.0f,1.05f,-3.05f,3.05f,.9f);
    for(int i=0;i<5;i++){float z=-1.95f+i*.98f;cyl({s*1.02f,.46f,z},{s*1.44f,.46f,z},.41f,.41f,22,.75f);cyl({s*1.44f,.46f,z},{s*1.50f,.46f,z},.17f,.13f,14,1.f);}
    cyl({s*1.02f,.62f,-2.62f},{s*1.44f,.62f,-2.62f},.31f,.31f,18,.75f);cyl({s*1.02f,.62f,2.66f},{s*1.44f,.62f,2.66f},.34f,.34f,18,.75f);
    // track: closed loop around the wheels, with link bars
    vector<V> L;for(int i=0;i<=26;i++)L.push_back({0,.02f,-2.1f+4.2f*i/26});for(int i=0;i<=8;i++){float a=-PI*.38f+PI*.88f*i/8;L.push_back({0,.62f+.40f*sinf(a),2.66f+.40f*cosf(a)});}for(int i=0;i<=26;i++)L.push_back({0,.95f-.03f*sinf(i*.75f),2.5f-5.0f*i/26});for(int i=0;i<=8;i++){float a=PI*.5f+PI*.88f*i/8;L.push_back({0,.62f+.37f*sinf(a),-2.62f+.37f*cosf(a)});}
    for(size_t i=0;i<L.size();i++){V a=L[i],b=L[(i+1)%L.size()];float x0=s*1.0f,x1=s*1.52f;if(s>0)swap(x0,x1);quad({x1,a.y,a.z},{x0,a.y,a.z},{x0,b.y,b.z},{x1,b.y,b.z},i%2?.95f:.45f);}
    cyl({s*1.33f,1.32f,.8f},{s*1.33f,1.32f,2.0f},.17f,.17f,14,1.f);}
  float px[8]={-.55f,.55f,.98f,.98f,.62f,-.62f,-.98f,-.98f},pz[8]={-1.62f,-1.62f,-.75f,.25f,.95f,.95f,.25f,-.75f};
  for(int i=0;i<8;i++){int j=(i+1)%8;V a{px[i],1.62f,pz[i]},b{px[j],1.62f,pz[j]},c{px[j]*.74f,2.28f,pz[j]*.78f-.05f},d{px[i]*.74f,2.28f,pz[i]*.78f-.05f};quad(a,b,c,d,1);tris.push_back({V{0,2.30f,-.3f},d,c,1});}
  box(-.27f,.27f,1.74f,2.12f,-1.88f,-1.35f,1);cyl({0,1.93f,-1.8f},{0,1.98f,-4.05f},.105f,.075f,16,1);cyl({0,1.98f,-4.05f},{0,1.985f,-4.22f},.10f,.10f,14,.6f);cyl({0,2.26f,.1f},{0,2.36f,.1f},.42f,.38f,20,1);cyl({-.55f,1.42f,-2.15f},{-.55f,1.42f,-2.32f},.1f,.1f,12,1.2f);
  box(-.3f,.3f,1.2f,1.24f,-2.35f,-2.1f,.7f);
  sample(tank,2600000);NT=tank.size();for(auto&q:tank){if(q.n.y<-.9f&&q.p.y>.3f)q.a*=.4f;if(fabsf(q.p.x)<1&&q.p.y<.9f)q.a*=.45f;}}
void makesmap(){if(fabsf(smL-Ls.y)<1e-4)return;smL=Ls.y;smap.assign(MX*MZ,0);for(int i=0;i<500000;i++){V p=tank[i].p;float gx=p.x-p.y*Ls.x/Ls.y,gz=p.z-p.y*Ls.z/Ls.y;float u=(gx+SX*.5f)/SX,v=(gz+SZ*.5f)/SZ;u-=floorf(u);v-=floorf(v);float&m=smap[(int)(v*MZ*.9999f)*MX+(int)(u*MX*.9999f)];m=max(m,p.y);}}
void drawtanks(){if(T<20.3f||T>40.2f)return;float tx=W*.5f/F+.03f;for(int j=0;j<TZ;j++)for(int i=0;i<TX;i++){float s=rise(i,j,T);if(s<=0)continue;V o{(i-TX/2)*SX,0,TZ0+j*SZ};V d=o-C;float zz=dot(d,cZ);if(zz<-6)continue;float xx=dot(d,cX);if(fabsf(xx)>tx*max(zz,0.f)*1.05f+5)continue;float yy=dot(d,cY);if(zz>12&&fabsf(yy)>zz*(H*.5f/F)+5)continue;
   float D=max(3.2f,sqrtf(dot(d,d))-2.2f);float px=F/D;int n=(int)clamp(34*px*px*1.25f,26,NT);float r=.80f*sqrtf(78.f/n);r=max(r,.45f/px);float gone=T>36?T-tgone(i,j):-9;if(gone>2.6f)continue;u32 id=hs(i*1000+j);V al0=V{.36f,.225f,.14f}*(.8f+.4f*uf(id));float dy=(s-1)*3.0f;
   // one shading distance fog per tank when far
   V fc=fogc(norm(d));float fk=1-expf(-D*.0011f*(1+(20.f/(20+fabsf(C.y)))*1.6f));int st=(n<200)?(int)(id%5000):0;
   for(int k=0;k<n;k++){const P&q=tank[st+k];V p=q.p+o;p.y+=dy;u32 h=hs(k*3+id);if(s<1){float j2=(1-s);p=p+V{uf(h)-.5f,uf(hs(h+3))-.2f,uf(hs(h+5))-.5f}*(j2*.5f);}if(p.y<-.05f)continue;
     if(gone>0){float g=clamp((gone-uf(h)*1.1f)/1.3f);if(g>=1)continue;if(g>0){float w=g*g;p=p+V{9*w+1.5f*g*(uf(hs(h+7))-.5f),5*w*(uf(hs(h+9))-.15f),-4*w*uf(hs(h+13))}*(1+.4f*uf(hs(h+17)));if(uf(hs(h+19))<g*.8f)continue;}}
     V qn=dot(q.n,C-p)<0?q.n*-1:q.n;V nn=norm(qn+V{uf(hs(h+21))-.5f,uf(hs(h+23))-.5f,uf(hs(h+25))-.5f}*.35f);V al=al0*(q.a*(.75f+.5f*uf(hs(h+27))));if(px>40)al=al*(.72f+.9f*fabsf(vn(q.p.x*2.3f+q.p.y*3+id%97,q.p.z*2.3f-q.p.y))+.35f*vn(q.p.x*9,q.p.z*9+q.p.y*7));float sd=shT(p,s);V c=mix(shade(p,nn,al,sd,h)+al*V{.62f,.50f,.42f}*(skyI*.34f*powf(max(0.f,dot(nn,V{-.62f,.62f,-.48f})),1.5f)+.02f),fc,fk);pt(p,c,r,h);}}}
void drawghosts(){if(T<33.7f||T>40.4f)return;float tx=W*.5f/F+.03f;V cold{.42f,.62f,.85f};for(int L=1;L<=9;L++){float a=L==1?ss(33.75f,34.3f,T):ss(34.75f+.11f*L,35.35f+.11f*L,T);if(a<=0)continue;float up=(L==1?ss(33.75f,34.9f,T):ss(34.7f+.11f*L,36.6f+.1f*L,T));float hy=3.6f+(L-1)*15.f+(L>1?16:0);float out=1-ss(37.3f+.12f*(9-L),38.9f+.1f*(9-L),T);if(out<=0)continue;float I=a*out*(L==1?.16f:.10f);
   for(int j=0;j<TZ;j++)for(int i=0;i<TX;i++){V o{(i-TX/2)*SX+1.6f*(L&1?1:-1)*up,mix(0.f,hy,up)+.5f*sinf(T*1.4f+i*.7f+j*.33f+L),TZ0+j*SZ-3*up};V d=o-C;float zz=dot(d,cZ);if(zz<2)continue;if(fabsf(dot(d,cX))>tx*zz+4)continue;if(fabsf(dot(d,cY))>zz*(H*.5f/F)+4)continue;float D=sqrtf(dot(d,d));float px=F/D;int n=(int)clamp(34*px*px*.16f,5,40000);u32 id=hs(i*1000+j+L*99991);float fk=expf(-D*.0009f)*clamp(55/D,.05f,1);
     float e=I*fk*clamp(34*px*px*.16f/n,.15f,1)*(L>1?ss(1,10,fabsf(o.y-C.y)):1.f);int st=id%(NT-n);for(int k=0;k<n;k++){const P&q=tank[st+k];V p=q.p+o;u32 h=hs(k*3+id);if(out<1){float g=1-out;p=p+V{12*g*g*uf(h),8*g*g*(uf(hs(h+3))-.2f),3*g*(uf(hs(h+5))-.5f)};if(uf(hs(h+7))<g)continue;}float edge=.35f+1.3f*powf(1-fabsf(dot(q.n,norm(C-p))),2);ad(p,cold*(e*edge),.02f+.5f/px,h,3);}}}}
// ---------- the two men and the microphone ----------
const int PW=1800,PH=1266; vector<float> wag; vector<P> mic; const V O3{0,5.6f,0}; const float KD=9.3f;
void drawwagon(){if(T<9.7f||T>20.6f)return;float asp=PW/(float)PH;const float TN=.66f;const float U0=.285f,V0=.50f;V key_=norm({.8f,.55f,-.15f});
  for(int y=3;y<PH-3;y++)for(int x=3;x<PW-3;x++){size_t i=(size_t)y*PW+x;float g=wag[i*2],d=wag[i*2+1];if(g<=.004f)continue;u32 h=hs(i);float u=(x+.5f)/PW,v=(y+.5f)/PH;
    float dx=(wag[i*2+5]-wag[i*2-3]),dy=(wag[(i+2*PW)*2+1]-wag[(i-2*PW)*2+1]);if(fabsf(dx)+fabsf(dy)>.05f)continue;float Z=KD/(d+.30f);if(y%5>2||(h>>9&15)==0)continue;if(d<.10f&&(h&3))continue;{float ed=min(min(u,1-u)*asp,min(v,1-v));if(uf(hs(h+41))>ss(.0f,.13f,ed))continue;}
    float X=(u-U0)*asp*Z*TN*1.62f,Y=-(v-V0)*Z*TN*1.62f;V p{X,O3.y+Y,O3.z+Z};if(fabsf(X-C.x)>(Z-C.z+1)*.36f+.6f)continue;
    // form out of the ground, bottom first; leave with the wind
    float tb=10.0f+1.2f*(1-v)+.55f*uf(h);float a=clamp((T-tb)/1.0f);if(a<=0){continue;}a=1-powf(1-a,3);float b=clamp((T-18.35f-.5f*uf(h)-.55f*clamp((u-.05f)*2))/1.0f);if(b>=1)continue;
    if(a<1){float q=1-a;V s{p.x+(uf(hs(h+3))-.5f)*5,.1f,p.z+(uf(hs(h+5))-.5f)*5};p=mix(p,s,q);p.y+=1.6f*q*a*uf(hs(h+7));p.x+=q*a*1.8f*sinf(Y*2+T*3);}
    if(b>0){float w=b*b;p=p+V{-9*w*(0.5f+uf(hs(h+9))),-3.5f*w*uf(hs(h+11))+1.4f*b*(uf(hs(h+13))-.4f),-2.5f*w*uf(hs(h+15))};if(uf(hs(h+17))<b*.85f)continue;}
    V n=norm({-dx*26,dy*26,-1});float gx=wag[(i+2)*2]-wag[(i-2)*2],gy=wag[(i+2*PW)*2]-wag[(i-2*PW)*2];n=norm(n+V{-gx*1.4f,gy*1.4f,0});
    float k=clamp(dot(n,key_)*.95f+.36f,0.05f,1.5f);float kc=powf(max(0.f,dot(n,norm({.95f,.22f,.10f}))),2);float l=.10f+.90f*powf(g,1.25f);k=k*k*1.25f;float win=ss(.74f,.95f,g)*ss(.42f,.15f,d);V warm{.90f,.70f,.56f},hot{.62f,.82f,1.05f};
    V c=(warm*(l*k*1.75f)+hot*(kc*.55f*(.25f+g)))*(.75f+.5f*uf(hs(h+19)))+hot*(win*1.6f);c=c*(d>.8f?mix(1,.35f,clamp((d-.8f)*6)):1);if((h&1023)==5)c=c*3+warm*.3f;float r=Z*TN*1.62f/PH*.60f;pt(p,c,r,h);}
  // microphone, hanging head down from the luggage rack
  float in=ss(13.6f,15.6f,T);if(in<=0)return;V mo{1.95f,5.6f+.15f+3.4f*(1-in),4.3f};float br=1;for(size_t i=0;i<mic.size();i++){u32 h=hs(i*5+3);V p=mic[i].p+mo;float b=clamp((T-18.3f-.7f*uf(h))/.9f);if(b>=1)continue;if(b>0){p=p+V{-6*b*b,-3*b*b*uf(hs(h+3)),-2*b*b*uf(hs(h+5))};if(uf(hs(h+7))<b)continue;}
    V n=mic[i].n;V v=norm(C-p);float rim=powf(1-max(0.f,dot(n,v)),3);float k=max(0.f,dot(n,norm({-.75f,.25f,.62f})));float k2=max(0.f,dot(n,norm({.9f,.2f,-.35f})));V c=V{.86f,.80f,.76f}*(mic[i].a*(.05f+1.0f*k+.38f*k2)+.55f*rim*k)*(.7f+.6f*uf(hs(h+9)));if((h&255)==9)c=c*4;pt(p,c*br,.0032f,h);}}
void makemic(){tris.clear();float s=.40f; // radius of the body in this giant scale; y=0 is the capsule centre, body goes up
  const int N=90;auto rev=[&](vector<pair<float,float>> pr,float al){for(size_t k=0;k+1<pr.size();k++)for(int i=0;i<N;i++){float a=2*PI*i/N,b=2*PI*(i+1)/N;V p{pr[k].first*cosf(a),pr[k].second,pr[k].first*sinf(a)},q{pr[k].first*cosf(b),pr[k].second,pr[k].first*sinf(b)},r{pr[k+1].first*cosf(b),pr[k+1].second,pr[k+1].first*sinf(b)},t{pr[k+1].first*cosf(a),pr[k+1].second,pr[k+1].first*sinf(a)};tris.push_back({p,r,q,al});tris.push_back({p,t,r,al});}};
  vector<pair<float,float>> head;for(int i=0;i<=24;i++){float a=-PI/2+PI*.86f*i/24;head.push_back({s*.60f*cosf(a)+.001f,s*.62f*sinf(a)});}rev(head,1);
  float y=s*.58f;rev({{s*.30f,y},{s*.30f,y+s*.35f},{s*.55f,y+s*.42f},{s*.60f,y+s*.55f},{s*.60f,y+s*.72f},{s*.95f,y+s*1.05f},{s,y+s*1.15f},{s,y+s*1.35f},{s*.96f,y+s*1.37f},{s*.96f,y+s*1.42f},{s,y+s*1.44f},{s,y+s*7.2f},{s*.94f,y+s*7.25f},{s*.94f,y+s*7.4f},{s,y+s*7.45f},{s,y+s*7.9f},{s*.5f,y+s*8.2f},{s*.16f,y+s*8.3f},{s*.13f,y+s*16.f}},.5f);
  sample(mic,2400000);for(auto&q:mic){if(q.p.y<s*.52f){float a=atan2f(q.p.z,q.p.x);float g1=sinf(a*20),g2=sinf(q.p.y/s*40);if(g1<.1f&&g2<.45f){q.a=.02f;q.p=q.p*.93f;}}}}
// ---------- dust in the air ----------
void drawdust(){for(int i=0;i<26000;i++){u32 h=hs(i*7+1);float bx=26,by=13,bz=34;float x=uf(h)*bx+T*.5f+.6f*sinf(T*.4f+i),y=uf(hs(h+3))*by+T*.10f+.4f*sinf(T*.33f+i*1.7f),z=uf(hs(h+5))*bz-T*.4f;x-=C.x;y-=C.y;z-=C.z;x-=floorf(x/bx)*bx;y-=floorf(y/by)*by;z-=floorf(z/bz)*bz;V p{C.x+x-bx/2,C.y+y-by/2,C.z+z};if(p.y<.02f)continue;float hi=1;if(C.y>16)hi=ss(70,16,C.y);
    ad(p,sun*(max(skyI,.30f)*.10f*hi*(.4f+uf(hs(h+9)))*ss(0,2.5f,z)),.0045f+.006f*uf(hs(h+11)),h,9);}
  if(T<7.2f){const float Pd=1.5f;for(int i=0;i<420000;i++){float ph=T/Pd+h1(i,5);int n=(int)floorf(ph);float ag=(ph-n)*Pd,tb=T-ag;u32 h=hs(i*13+n*7919);float x=(uf(h)-.5f)*60,z=6+uf(hs(h+3))*62;float hh=wave1(x,z,tb);if(hh<1.6f)continue;float v=1.5f+hh*1.15f*uf(hs(h+5));float y=hh+v*ag-4.5f*ag*ag;V p{x+(uf(hs(h+7))-.5f)*ag*3+ag*1.0f,y,z-ag*(3+5*uf(hs(h+9)))};if(y<0)continue;ad(p,sun*(skyI*.30f*(1-ag/Pd)*clamp(hh/5)),.012f+.012f*uf(hs(h+11)),h,5);}}
  // dust thrown up while the tanks break the surface
  if(T>20.3f&&T<28)for(int j=0;j<TZ;j++)for(int i=0;i<TX;i++){float a=T-tborn(i,j);if(a<0||a>1.8f)continue;V o{(i-TX/2)*SX,0,TZ0+j*SZ};V d=o-C;float zz=dot(d,cZ);if(zz<2||fabsf(dot(d,cX))>zz*.42f+4)continue;float px=F/zz;int n=(int)clamp(px*px*.9f,3,(j==0&&i==TX/2)?60000:9000);for(int k=0;k<n;k++){u32 h=hs(k*7+i*311+j*7177);float an=uf(h)*2*PI,rr=1.4f+uf(hs(h+3))*1.2f;float vy=1+3.4f*uf(hs(h+5))*uf(hs(h+7));V p{o.x+cosf(an)*(rr+a*1.4f*uf(hs(h+9))),vy*a-1.6f*a*a,o.z+sinf(an)*(1.9f*rr+a*1.2f*uf(hs(h+11)))};if(p.y<0)continue;ad(p,sun*(skyI*.16f*(1-a/1.8f)*expf(-zz*.0015f)*clamp(px*px*.9f/n,.3f,1)),.012f+.4f/px,h,4);}}}
// ---------- sky with the reel ----------
static float reelL(float u,float v,float w){float r=sqrtf(u*u+v*v);if(r>1.4f)return 0;auto st=[&](float e,float x){return clamp((x-e)/w+.5f);};float a=atan2f(v,u)+rot;float o=1-st(1,r);if(o<=0)return 0;
  float op=0;float s3=fmodf(a+20*PI,2*PI/5)-PI/5;float hw=PI/5-.052f/max(r,.2f);op=st(.34f,r)*(1-st(.80f,r))*clamp((hw-fabsf(s3))*r/w+.5f);float hub=(1-st(.075f,r));float s6=fmodf(a+20*PI+.3f,2*PI/3)-PI/3;hub=max(hub,st(.12f,r)*(1-st(.20f,r))*clamp((.16f-fabsf(s6))*r/w+.5f));
  return max(op,hub)*o;}
vector<V> sky(W*H); vector<float> reelm(W*H);
void drawsky(){for(int y=0;y<H;y++)for(int x=0;x<W;x++){float a=(x+.5f-W*.5f)/F,b=(H*.5f-y-.5f)/F;V d=norm(cZ+cX*a+cY*b);float az=atan2f(d.x,d.z),el=asinf(d.y);float u=az/rad,v=(el-rel)/rad;float r=sqrtf(u*u+v*v);float l=reelL(u,v,1.6f/(F*rad));float on=skyI>.12f?1:skyI/.12f*.0f;on=clamp((skyI-.11f)*6);
    float inside=r<1?1:0;V c=fogc(d);float ring=expf(-powf((r-1)*rad*F/5.f,2))*.55f;c=c*(inside?mix(1,.16f,on):1);float hz=clamp((el+.004f+max(0.f,C.y-3)*.00034f)*260);c=c+(sun+V{0,.05f,.10f})*(skyI*on*hz*(l*(2.6f*expf(-r*r*1.3f)+.5f)+ring));sky[y*W+x]=c;reelm[y*W+x]=l*on*hz+ring*.2f*on*hz;}}

void blur(vector<V>&b,int w,int h,int r){vector<V> t(w*h);for(int k=0;k<3;k++){for(int y=0;y<h;y++){V s{0,0,0};auto g=[&](int x){return b[y*w+min(max(x,0),w-1)];};for(int x=-r;x<=r;x++)s=s+g(x);for(int x=0;x<w;x++){t[y*w+x]=s*(1.f/(2*r+1));s=s+g(x+r+1)-g(x-r);}}
  for(int x=0;x<w;x++){V s{0,0,0};auto g=[&](int y){return t[min(max(y,0),h-1)*w+x];};for(int y=-r;y<=r;y++)s=s+g(y);for(int y=0;y<h;y++){b[y*w+x]=s*(1.f/(2*r+1));s=s+g(y+r+1)-g(y-r);}}}}
vector<uint8_t> out(W*H*3);
static inline float tm(float x){x*=.82f;return clamp((x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f));}
void frame(float t){float sh=.5f/30;fill(acc.begin(),acc.end(),V{0,0,0});fill(add_.begin(),add_.end(),V{0,0,0});fill(cov.begin(),cov.end(),0);
  setcam(t+sh*.5f);drawsky();makesmap();bool gr=true;if(gr)buildground(t,t+sh);
  for(SUB=0;SUB<NS;SUB++){setcam(t+sh*(SUB+.5f)/NS);fill(zb.begin(),zb.end(),1e9f);if(gr)drawground();drawtanks();drawwagon();drawghosts();drawdust();float q=1.f/NS;for(int i=0;i<W*H;i++)if(zb[i]<1e8f){acc[i]=acc[i]+col[i]*q;cov[i]+=q;}}
  setcam(t+sh*.5f);const int w=W/4,h=H/4;vector<V> bl(w*h,V{0,0,0});vector<float> m(w*h,0);float iq=1.f/NS;
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){int i=y*W+x;V ga=add_[i]*iq;float gl=max(ga.x,max(ga.y,ga.z));if(gl>.35f)ga=ga*((.35f+.35f*(1-expf((.35f-gl)/.35f)))/gl);acc[i]=acc[i]+sky[i]*(1-cov[i])+ga;int k=(y/4)*w+x/4;V c=acc[i];float L=max(c.x,max(c.y,c.z));float g=clamp((L-.55f)*.8f,0,1);if(L>6)c=c*(6/L);bl[k]=bl[k]+c*(g/16);m[k]+=reelm[i]*(1-cov[i])/16;}
  // light shafts through the reel
  V sd{sinf(0.f)*cosf(rel),sinf(rel),cosf(rel)};float sz=dot(sd,cZ);vector<float> g(w*h,0);if(sz>.1f&&skyI>.12f){float px=(W*.5f+dot(sd,cX)/sz*F)/4,py=(H*.5f-dot(sd,cY)/sz*F)/4;for(int pass=0;pass<2;pass++){float len=pass?.09f:.80f;const int n=pass?8:56;for(int y=0;y<h;y++)for(int x=0;x<w;x++){float s=0,wt=1,ws=0;float jx=pass?0:h1(y*w+x,3);for(int k=0;k<n;k++){float f=1-len*(k+jx)/n;int X=(int)(px+(x-px)*f),Y=(int)(py+(y-py)*f);if((unsigned)X<(unsigned)w&&(unsigned)Y<(unsigned)h)s+=m[Y*w+X]*wt;ws+=wt;wt*=pass?1:.982f;}g[y*w+x]=s/ws;}m=g;}
    }
  vector<V> b2=bl;blur(bl,w,h,3);blur(b2,w,h,22);u32 fr=(u32)lroundf(t*30);
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){float fx=clamp((x+.5f)/4-.5f,0,w-1.001f),fy=clamp((y+.5f)/4-.5f,0,h-1.001f);int a=(int)fx,b=(int)fy;float u=fx-a,v=fy-b;auto L=[&](auto&q){return mix(mix(q[b*w+a],q[b*w+a+1],u),mix(q[(b+1)*w+a],q[(b+1)*w+a+1],u),v);};
    V c=acc[y*W+x]+L(bl)*.5f+L(b2)*.42f+sun*(skyI*.60f*L(g));float vx=(x-W*.5f)/W,vy=(y-H*.5f)/H;float vg=1-.55f*(vx*vx+vy*vy*1.1f)*1.3f;u32 q=hs(y*W+x+fr*7919);float n=(uf(q)+uf(hs(q))-1)*.022f;
    float l=.3f*c.x+.6f*c.y+.1f*c.z;V o{tm(c.x*vg*1.35f),tm(c.y*vg*1.35f+.03f*c.x*c.x),tm(c.z*vg*1.35f+.012f*c.x*c.x)};uint8_t*p=&out[(y*W+x)*3];
    p[0]=clamp(powf(o.x,1/2.2f)+n)*255+.5f;p[1]=clamp(powf(o.y,1/2.2f)+n)*255+.5f;p[2]=clamp(powf(o.z,1/2.2f)+n)*255+.5f;}
  fwrite(out.data(),1,out.size(),stdout);}
int main(int c,char**v){TE=8.6667f;if(c>1&&!strcmp(v[1],"count")){int a=atoi(v[2]),b=atoi(v[3]);for(int f=a;f<b;f++){int n=0;for(int j=0;j<TZ;j++)for(int i=0;i<TX;i++)n+=tborn(i,j)<f/30.f;printf("%d %d\n",f,n);}return 0;}
  FILE*f=fopen("voice.f32","rb");fseek(f,0,SEEK_END);S.resize(ftell(f)/4);rewind(f);if(fread(S.data(),4,S.size(),f)==0)return 1;fclose(f);SN=S.size()/NB;wag.resize(PW*PH*2);f=fopen("wagon.f32","rb");if(fread(wag.data(),4,wag.size(),f)==0)return 1;fclose(f);
  for(int i=0;i<1024;i++){float r=sqrtf(h1(i,1)),a=h1(i,2)*2*PI;lensx[i]=r*cosf(a);lensy[i]=r*sinf(a);}maketank();makemic();NS=atoi(v[1]);
  if(!strcmp(v[2],"-"))for(int i=3;i<c;i++)frame(atof(v[i]));else for(int k=atoi(v[2]);k<atoi(v[3]);k++)frame(k/30.f);}
