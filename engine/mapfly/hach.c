// hachures: line-integral noise down the slope, thresholded by shade. in: h (float n*n, already in slope units per texel) out: ink, wash
#include <stdint.h>
#include <stdlib.h>
#include <math.h>
static inline float bil(const float*a,int n,float x,float y){ if(x<0)x=0;if(y<0)y=0;if(x>n-1.001f)x=n-1.001f;if(y>n-1.001f)y=n-1.001f;int i=(int)x,j=(int)y;float u=x-i,v=y-j;const float*p=a+(size_t)j*n+i;return (p[0]*(1-u)+p[1]*u)*(1-v)+(p[n]*(1-u)+p[n+1]*u)*v;}
static inline float ss(float a,float b,float x){x=(x-a)/(b-a);if(x<0)x=0;if(x>1)x=1;return x*x*(3-2*x);}
void hach(const float*h,const float*noise,const uint8_t*land,int n,float*ink,float*wash){
  float *gx=malloc(4L*n*n),*gy=malloc(4L*n*n);
  for(int j=0;j<n;j++)for(int i=0;i<n;i++){int a=i?i-1:0,b=i<n-1?i+1:i,c=j?j-1:0,d=j<n-1?j+1:j;size_t q=(size_t)j*n;gx[q+i]=(h[q+b]-h[q+a])*.5f;gy[q+i]=(h[(size_t)d*n+i]-h[(size_t)c*n+i])*.5f;}
  for(int j=0;j<n;j++)for(int i=0;i<n;i++){size_t q=(size_t)j*n+i;float X=gx[q],Y=gy[q],s=sqrtf(X*X+Y*Y);
    float nz=1/sqrtf(1+X*X+Y*Y); float lit=(X*.50f+Y*.50f)*nz+ .707f*nz; // light from the north-west (image y down)
    float sh=.707f-lit;                                        // >0 in shadow
    wash[q]=sh; ink[q]=0; if(!land[q]||s<.035f)continue;
    float d=ss(.03f,.62f,sh)*.74f+ss(.05f,.9f,s)*.20f; if(d<.03f)continue;
    float acc=0,w=0; for(int sg=-1;sg<=1;sg+=2){float x=i,y=j;for(int k=0;k<9;k++){if(!(sg==1&&k==0)){float wt=1-k/9.5f;acc+=wt*bil(noise,n,x,y);w+=wt;}
        float a=bil(gx,n,x,y),b=bil(gy,n,x,y),l=sqrtf(a*a+b*b)+1e-6f;x+=sg*a/l;y+=sg*b/l;}}
    float v=acc/w;                                           // ~N(0,sigma)
    float u=.5f*(1+erff(v*.7071f/.305f));                    // rank 0..1
    ink[q]=ss(-.10f,.10f,d-u)*(.55f+.45f*ss(.05f,.5f,d));}
  free(gx);free(gy);}
