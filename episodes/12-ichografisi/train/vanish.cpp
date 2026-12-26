// He goes to dust. Two plates of the same locked frame (vanish.py): with him, without him, and the depth of both.
// Every pixel of him is a few grains with a true place in the room. Each has its moment to let go; then air carries it, it falls, and turns from clay into the rust of the tape.
// vanish dir W H first last fps start seconds | rgb24 on stdout. needs dir/a.rgb b.rgb za.f32 zb.f32 cam.f32
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <string>
#include <thread>
#include <algorithm>
using namespace std; struct V{float x,y,z;}; static V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};} static V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};} static float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static float cl(float x){return x<0?0:x>1?1:x;} static float st(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}
static unsigned hs(unsigned a){a^=a>>16;a*=0x7feb352dU;a^=a>>15;a*=0x846ca68bU;a^=a>>16;return a;} static float rn(unsigned a){return hs(a)*2.3283064e-10f;}
static float vn(V p,unsigned s){int i=floorf(p.x),j=floorf(p.y),k=floorf(p.z);float u=p.x-i,v=p.y-j,w=p.z-k;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);auto h=[&](int a,int b,int c){return rn((i+a)*73856093u^(j+b)*19349663u^(k+c)*83492791u^s);};auto L=[](float a,float b,float t){return a+(b-a)*t;};return L(L(L(h(0,0,0),h(1,0,0),u),L(h(0,1,0),h(1,1,0),u),v),L(L(h(0,0,1),h(1,0,1),u),L(h(0,1,1),h(1,1,1),u),v),w);}
struct Wv{V k,a;float w,p;}; vector<Wv> WV; static V air(V p,float t){V o{0,0,0};for(auto&q:WV)o=o+q.a*cosf(dot(q.k,p)+q.w*t+q.p);return o;}      // swirling air: a sum of waves, each across its own direction, so it never gathers or thins
struct G{V p,v,c;float T,life,s;bool lit;};
int main(int c,char**v){string d=v[1];int W=atoi(v[2]),H=atoi(v[3]),f0=atoi(v[4]),f1=atoi(v[5]);float fps=atof(v[6]),t0=atof(v[7]),dur=atof(v[8]);int N=W*H;const int TH=4;
  auto rd=[&](string n,void*p,size_t b){FILE*f=fopen((d+n).c_str(),"rb");if(!f||fread(p,1,b,f)!=b){fprintf(stderr,"missing %s\n",n.c_str());exit(1);}fclose(f);};
  vector<unsigned char>ab(N*3),bb(N*3);vector<float>za(N),zb(N);float cm[13];rd("/a.rgb",ab.data(),N*3);rd("/b.rgb",bb.data(),N*3);rd("/za.f32",za.data(),N*4);rd("/zb.f32",zb.data(),N*4);rd("/cam.f32",cm,52);V O{cm[0],cm[1],cm[2]},R{cm[3],cm[4],cm[5]},U{cm[6],cm[7],cm[8]},F{cm[9],cm[10],cm[11]};float K=cm[12];
  vector<V>A(N),B(N);for(int i=0;i<N;i++){auto L=[](unsigned char x){return powf(x/255.f,2.2f);};A[i]={L(ab[i*3]),L(ab[i*3+1]),L(ab[i*3+2])};B[i]={L(bb[i*3]),L(bb[i*3+1]),L(bb[i*3+2])};}
  for(int i=0;i<30;i++){float r=rn(i*9+1),th=rn(i*9+2)*6.2832f,z=rn(i*9+3)*2-1,q=sqrtf(1-z*z),l=.05f*powf(12.f,r);V n{q*cosf(th),q*sinf(th),z},m=cross(n,{rn(i*9+4)-.5f,rn(i*9+5)-.5f,rn(i*9+6)-.5f});m=m*(1/sqrtf(dot(m,m)+1e-9f));WV.push_back({n*(6.2832f/l),m*(.085f*powf(l/.25f,.4f)),(rn(i*9+7)-.5f)*5,rn(i*9+8)*6.2832f});}
  // him: where the picture with him is nearer than the one without
  vector<char>M(N);for(int i=0;i<N;i++)M[i]=za[i]<zb[i]-.004f;
  auto pos=[&](float x,float y,float z){return O+F*z+R*((x-W*.5f)/K*z)+U*((H*.5f-y)/K*z);};
  V face{1.26f,1.92f,1.27f};float dmax=.62f;
  auto when=[&](V p){V q=p-face;q.z*=.8f;float r=sqrtf(dot(q,q));float n=.55f*vn(p*9.f,7)+.30f*vn(p*26.f,11)+.15f*vn(p*80.f,13);float w=(1-cl(r/dmax))*.62f+(n-.5f)*.75f+.20f;return t0+dur*cl(w)*.80f;};   // far from the face first, in patches; the face last
  vector<float>T(N,1e9f);vector<G>g;float gs=W/1080.f;int per=max(1,(int)lround(3.f/(gs*gs)));
  auto sun=[&](V p){float t=(2.88f-p.y)/.80f;float x=p.x-.42f*t,z=p.z+.42f*t,e=.012f+.020f*t;auto in=[&](float q,float a,float b){return st(a-e,a+e,q)*(1-st(b-e,b+e,q));};return in(z,.94f,1.31f)*max(in(x,.565f,1.335f),in(x,2.545f,3.315f))+in(z,1.37f,1.70f)*max(in(x,.565f,1.335f),in(x,2.545f,3.315f));};      // the beam through the panes: the edge is soft, as the sun is not a point
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){int m=j*W+i;if(!M[m])continue;V p=pos(i+.5f,j+.5f,za[m]);T[m]=when(p)+(rn(m*3+1)-.5f)*.16f;for(int k=0;k<per;k++){unsigned s=m*31u+k*7919u;bool in=k&1;G q;q.p=pos(i+rn(s),j+rn(s+1),za[m]+(in?rn(s+2)*.10f:0));q.T=T[m]+(in?rn(s+3)*.15f:0);q.v={(rn(s+4)-.5f)*.10f,(rn(s+5)-.5f)*.10f,(rn(s+6)-.35f)*.10f};q.c=A[m]*(in?.55f:1.f)*(.75f+.5f*rn(s+7));q.life=.8f+1.5f*powf(rn(s+8),1.6f);q.s=.35f+.75f*powf(rn(s+9),2.f);g.push_back(q);}}
  fprintf(stderr,"%zu grains\n",g.size());
  // the light he takes with him: the room goes from one plate to the other as he goes
  
  const int SUB=3;vector<V>o(N);vector<unsigned char>out(N*3);vector<vector<float>>acc(TH,vector<float>(N*4));V rust{.30f,.100f,.040f};
  for(int f=0;f<f1;f++){float t=f/fps;bool draw=f>=f0;for(auto&a:acc)if(draw)fill(a.begin(),a.end(),0.f);
    vector<thread>th;for(int h=0;h<TH;h++)th.emplace_back([&,h]{auto&a=acc[h];size_t n=g.size();for(size_t e=n*h/TH;e<n*(h+1)/TH;e++){G&q=g[e];float dt=1/fps/SUB;for(int s=0;s<SUB;s++){float ts=t+s*dt,ag=ts-q.T;if(ag<0||ag>q.life)continue;
          float free=st(0,.45f,ag);V want=air(q.p,ts)*(.35f+free*1.25f)+V{.05f*free,-.03f*free,-(.05f+.42f*st(.12f,1.1f,ag))*(.6f+.6f*q.s)};q.v=q.v+(want-q.v)*min(1.f,dt*7.f);q.p=q.p+q.v*dt;if(!draw)continue;
          V r=q.p-O;float z=dot(r,F);if(z<.05f)continue;float x=W*.5f+dot(r,R)/z*K,y=H*.5f-dot(r,U)/z*K;int X=floorf(x-.5f),Y=floorf(y-.5f);if(X<1||Y<1||X>=W-2||Y>=H-2)continue;if(zb[(int)y*W+(int)x]<z-.004f)continue;      // behind the table, a cup
          float turn=st(.15f,1.5f,ag);V cc=q.c*(1-turn)+(rust*(.26f+.80f*sun(q.p)))*(.7f+.6f*q.s)*turn;float al=q.s*(1-st(.55f,1.f,ag/q.life))/SUB*6.f/per;      // six layers of dust per pixel of him, at any size
          
          float rad=max(.55f,q.s*.0011f*K/z*.5f+fabsf(.0040f*K*(1/z-1/1.10f)));float u=x-.5f-X,w=y-.5f-Y;int rr=(int)ceilf(rad);rr=min(rr,3);float sum=0,wt[49];int c=0;for(int b=-rr;b<=rr+(0);b++)for(int l=-rr;l<=rr;l++){float dx=l-u,dy=b-w,k=expf(-(dx*dx+dy*dy)/(rad*rad));wt[c++]=k;sum+=k;}c=0;
          for(int b=-rr;b<=rr;b++)for(int l=-rr;l<=rr;l++){float k=wt[c++]/sum*al;int XX=X+l,YY=Y+b;if(XX<0||YY<0||XX>=W||YY>=H)continue;float*z4=&a[(YY*W+XX)*4];z4[0]+=cc.x*k;z4[1]+=cc.y*k;z4[2]+=cc.z*k;z4[3]+=k;}}}});
    for(auto&q:th)q.join();if(!draw)continue;
    float room=st(t0+.12f*dur,t0+.80f*dur,t);
    for(int i=0;i<N;i++){V b;if(M[i]){float k=st(-.02f,.02f,t-T[i]);float dk=1-.45f*st(-.30f,0,t-T[i]);b=A[i]*((1-k)*dk)+B[i]*k;}else b=A[i]*(1-room)+B[i]*room;float x=0,y=0,z=0,w=0;for(int h=0;h<TH;h++){x+=acc[h][i*4];y+=acc[h][i*4+1];z+=acc[h][i*4+2];w+=acc[h][i*4+3];}if(w>1e-5f){float al=1-expf(-w);b=b*(1-al)+V{x,y,z}*(al/w);}o[i]=b;}
    for(int i=0;i<N;i++){auto Q=[&](float x,int s){return (unsigned char)min(255.f,powf(max(0.f,min(1.f,x)),1/2.2f)*255+rn(i*3+s+f*77777)) ;};out[i*3]=Q(o[i].x,0);out[i*3+1]=Q(o[i].y,1);out[i*3+2]=Q(o[i].z,2);}
    fwrite(out.data(),1,out.size(),stdout);}
}
