// one frame: ray/heightfield with art-mip levels. out: ink, wash, mist, paper noise, (0..1) + ground x,y + depth at pixel centre
#include <stdint.h>
#include <math.h>
#include <stdlib.h>
#define NL 13
typedef struct{const uint8_t*ink[NL],*wash[NL];const uint16_t*h[NL];double x0[NL],y1[NL],g[NL];int n;const float*noise;int nn;}World;
static World Wd;
void set_level(int k,const uint8_t*i,const uint8_t*w,const uint16_t*h,double x0,double y1,double g,int n){Wd.ink[k]=i;Wd.wash[k]=w;Wd.h[k]=h;Wd.x0[k]=x0;Wd.y1[k]=y1;Wd.g[k]=g;Wd.n=n;}
void set_noise(const float*n,int nn){Wd.noise=n;Wd.nn=nn;}
static inline float b8(const uint8_t*a,int n,float x,float y,int*ok){if(!(x>=0&&y>=0&&x<n-1&&y<n-1)){*ok=0;return 0;}int i=x,j=y;float u=x-i,v=y-j;const uint8_t*p=a+(size_t)j*n+i;*ok=1;return((p[0]*(1-u)+p[1]*u)*(1-v)+(p[n]*(1-u)+p[n+1]*u)*v)*(1/255.f);}
static inline float b16(const uint16_t*a,int n,float x,float y,int*ok){if(!(x>=0&&y>=0&&x<n-1&&y<n-1)){*ok=0;return 0;}int i=x,j=y;float u=x-i,v=y-j;const uint16_t*p=a+(size_t)j*n+i;*ok=1;return((p[0]*(1-u)+p[1]*u)*(1-v)+(p[n]*(1-u)+p[n+1]*u)*v)*.125f;}
static inline float nz(double x,double y,double g){double a=x/g,b=y/g;int n=Wd.nn;long i=(long)floor(a),j=(long)floor(b);float u=a-i,v=b-j;int m=n-1;const float*N=Wd.noise;
  #define T(I,J) N[(size_t)((J)&m)*n+((I)&m)]
  return (T(i,j)*(1-u)+T(i+1,j)*u)*(1-v)+(T(i,j+1)*(1-u)+T(i+1,j+1)*u)*v;}
static inline float hk(int k,double x,double y,int*ok){double g=Wd.g[k]*2;return b16(Wd.h[k],Wd.n/2,(x-Wd.x0[k])/g-.5,(Wd.y1[k]-y)/g-.5,ok);}
static float height(double x,double y,float l){int k=l;if(k>NL-2)k=NL-2;if(k<0)k=0;float f=l-k;if(f<0)f=0;if(f>1)f=1;int o1,o2;float b=hk(k,x,y,&o1),a;while(!o1&&k>0){k--;f=0;b=hk(k,x,y,&o1);}if(!o1)return 0;if(f<=0)return b;a=hk(k+1,x,y,&o2);return o2?b*(1-f)+a*f:b;}
double ground(double x,double y,double l){return height(x,y,l);}
// C: camera xyz; r,u,f: basis; F focal px; two camera states (shutter open/close) are interpolated by sample
void frame(const double*c0,const double*c1,int W,int H,float ex0,float zmax,float fogD,float haze,float*ink,float*wash,float*mist,float*pap,int ns){
  const float JX[6]={-.33f,.0f,.33f,-.17f,.17f,.0f},JY[6]={-.42f,-.25f,-.08f,.08f,.25f,.42f};
  #pragma omp parallel for schedule(dynamic,8)
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){float si=0,sw=0,sm=0,sp=0;
    for(int s=0;s<ns;s++){double q=(s*5%ns+.5)/ns;double c[13];for(int k=0;k<13;k++)c[k]=c0[k]*(1-q)+c1[k]*q;
      double sx=(i+.5+JX[s]-W/2.)/c[12],sy=(H/2.-(j+.5+JY[s]))/c[12];
      double d[3];for(int k=0;k<3;k++)d[k]=c[9+k]+sx*c[3+k]+sy*c[6+k];double L=sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]);for(int k=0;k<3;k++)d[k]/=L;
      float m=1,I=0,Wa=.35f,P=.5f;
      if(d[2]<-1e-4){double tg=-c[2]/d[2],ta=(zmax-c[2])/d[2];if(ta<0)ta=0;double tmax=fogD*3.2;if(ta<tmax){double tb=tg<tmax?tg:tmax;int n=tg>ta*1.0001?28:1;double t=tb,pt=ta;float pf=1e9;
          float lg=log2(Wd.g[0]*c[12]/(.5*(ta+tb)));int hit=(tg<=tmax);
          for(int k=0;k<=n;k++){double w=(double)k/n;double tt=ta+(tb-ta)*w;float f=c[2]+d[2]*tt-ex0*height(c[0]+d[0]*tt,c[1]+d[1]*tt,lg);if(f<=0){double a=pt,b=tt;for(int z=0;z<5;z++){double mi=.5*(a+b);float fm=c[2]+d[2]*mi-ex0*height(c[0]+d[0]*mi,c[1]+d[1]*mi,lg);if(fm<=0)b=mi;else a=mi;}t=b;hit=1;break;}pt=tt;pf=f;}
          if(hit){double x=c[0]+d[0]*t,y=c[1]+d[1]*t;double fp=t/c[12];double cz=-d[2];if(cz<.12)cz=.12;double fa=fp/pow(cz,.45);
            float l=log2(Wd.g[0]/fa);if(l<0)l=0;if(l>NL-1.001f)l=NL-1.001f;int k=l;float f=l-k;f=f*f*(3-2*f);
            // taps along the view direction where the ground is foreshortened
            double hx=d[0],hy=d[1],hn=sqrt(hx*hx+hy*hy)+1e-9;hx/=hn;hy/=hn;double st=fp/cz*.30;int nt=cz<.75?(cz<.35?4:2):1;float ai=0,aw=0;
            for(int z=0;z<nt;z++){double o=(z-(nt-1)*.5)*st;double X=x+hx*o,Y=y+hy*o;float v[2],w2[2];int ok;int kk=k;for(int e=0;e<2;e++){kk=k+e;ok=0;while(1){float a=(X-Wd.x0[kk])/Wd.g[kk]-.5f,b=(Wd.y1[kk]-Y)/Wd.g[kk]-.5f;v[e]=b8(Wd.ink[kk],Wd.n,a,b,&ok);if(ok){int o2;w2[e]=b8(Wd.wash[kk],Wd.n,a,b,&o2);break;}if(kk==0){v[e]=0;w2[e]=.35f;break;}kk--;}}
              ai+=v[0]*(1-f)+v[1]*f;aw+=w2[0]*(1-f)+w2[1]*f;}
            I=ai/nt;Wa=aw/nt;double g=Wd.g[0]/pow(2,floor(log2(Wd.g[0]/fp)));float fr=log2(g/fp);P=nz(x,y,g)*(1-fr)+nz(x,y,g*.5)*fr;
            m=1-expf(-haze*(float)pow(t/fogD,2.2));}}}
      si+=I*(1-m);sw+=(Wa-.35f)*(1-m);sm+=m;sp+=P;}
    size_t q=(size_t)j*W+i;ink[q]=si/ns;wash[q]=sw/ns;mist[q]=sm/ns;pap[q]=sp/ns;}
}
