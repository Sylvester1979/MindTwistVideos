// frames between rendered keys: each pixel is found in the key before and the key after (by depth) and blended; then lens blur by depth.
// warp dir W H STEP NF focus.f32 aperture | writes rgb24 to stdout (with DEPTH=1 the depth of every pixel after it, float metres). needs dir/kNNNN.rgb, dir/kNNNN.z (raw), dir/cam.f32
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <string>
#include <algorithm>
using namespace std; struct V{float x,y,z;}; static V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};} static V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};} static float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
int W,H; struct Cam{V o,r,u,f;float k;}; struct Key{int n=-1;vector<V>c;vector<float>z;vector<char>bad;Cam cam;};
static bool proj(const Cam&c,V p,float&x,float&y,float&z){V d=p-c.o;z=dot(d,c.f);if(z<.02f)return false;x=W*.5f+dot(d,c.r)/z*c.k;y=H*.5f-dot(d,c.u)/z*c.k;return true;}
static V unproj(const Cam&c,float x,float y,float z){return c.o+c.f*z+c.r*((x-W*.5f)/c.k*z)+c.u*((H*.5f-y)/c.k*z);}
string dir; vector<Cam> cams; void load(Key&k,int n){if(k.n==n)return;char b[300];k.n=n;k.cam=cams[n];k.c.resize(W*H);k.z.resize(W*H);snprintf(b,300,"%s/k%04d.rgb",dir.c_str(),n);FILE*f=fopen(b,"rb");vector<unsigned char>t(W*H*3);if(!f||!fread(t.data(),1,t.size(),f)){fprintf(stderr,"no %s\n",b);exit(1);}fclose(f);for(int i=0;i<W*H;i++)k.c[i]={powf(t[i*3]/255.f,2.2f),powf(t[i*3+1]/255.f,2.2f),powf(t[i*3+2]/255.f,2.2f)};snprintf(b,300,"%s/k%04d.z",dir.c_str(),n);f=fopen(b,"rb");if(!fread(k.z.data(),4,W*H,f))exit(1);fclose(f);for(auto&z:k.z)if(!(z<60))z=60;
  // pixels just behind a nearer edge carry some of its colour: use them only when nothing else sees the point
  k.bad.assign(W*H,0);for(int j=2;j<H-2;j++)for(int i=2;i<W-2;i++){float z=k.z[j*W+i]*.93f;for(int e=-2;e<=2;e++)for(int g=-2;g<=2;g++)if(k.z[(j+e)*W+i+g]<z)k.bad[j*W+i]=1;}}
static bool samp(const Key&k,V p,V&c,float&w,bool any){float x,y,z;if(!proj(k.cam,p,x,y,z))return false;x-=.5f;y-=.5f;int i=(int)floorf(x),j=(int)floorf(y);if(i<0||j<0||i>=W-1||j>=H-1)return false;float u=x-i,v=y-j;V s{0,0,0};float ws=0,tol=.012f+z*.014f;for(int b=0;b<2;b++)for(int a=0;a<2;a++){int q=(j+b)*W+i+a;if(fabsf(k.z[q]-z)>tol||(!any&&k.bad[q]))continue;float g=(a?u:1-u)*(b?v:1-v);s=s+k.c[q]*g;ws+=g;}if(ws<.08f)return false;c=s*(1/ws);w=ws;return true;}
int main(int c,char**v){dir=v[1];W=atoi(v[2]);H=atoi(v[3]);int ST=atoi(v[4]),NF=atoi(v[5]);float ap=atof(v[7]);int f0=c>8?atoi(v[8]):0,f1=c>9?atoi(v[9]):NF;cams.resize(NF);FILE*f=fopen((dir+"/cam.f32").c_str(),"rb");if(!fread(cams.data(),sizeof(Cam),NF,f))return 1;fclose(f);vector<float>fo(NF);f=fopen(v[6],"rb");if(!fread(fo.data(),4,NF,f))return 1;fclose(f);
  Key A,B;vector<float>z(W*H),z2(W*H);vector<V>o(W*H),q(W*H);vector<unsigned char>out(W*H*3);
  for(int n=f0;n<f1;n++){int a=min(n/ST*ST,NF-1),b=min(a+ST,NF-1);if(A.n!=a){if(B.n==a)swap(A,B);load(A,a);}load(B,b);float t=b>a?(n-a)/(float)(b-a):0;const Cam&C=cams[n];
    fill(z.begin(),z.end(),1e9f);for(Key*k:{&A,&B})for(int j=0;j<H;j++)for(int i=0;i<W;i++){float zz=k->z[j*W+i];float x,y,d;if(!proj(C,unproj(k->cam,i+.5f,j+.5f,zz),x,y,d))continue;int X=(int)floorf(x-.5f),Y=(int)floorf(y-.5f);for(int e=0;e<2;e++)for(int g=0;g<2;g++){int I=X+g,J=Y+e;if((unsigned)I<(unsigned)W&&(unsigned)J<(unsigned)H){float&r=z[J*W+I];if(d<r)r=d;}}}
    for(int it=0;it<24;it++){z2=z;bool any=false;for(int j=0;j<H;j++)for(int i=0;i<W;i++)if(z[j*W+i]>1e8f){float m=0;for(int e=-1;e<=1;e++)for(int g=-1;g<=1;g++){int I=i+g,J=j+e;if(I<0||J<0||I>=W||J>=H)continue;float s=z[J*W+I];if(s<1e8f&&s>m)m=s;}if(m>0)z2[j*W+i]=m;else any=true;}z.swap(z2);if(!any)break;}
    for(int j=0;j<H;j++)for(int i=0;i<W;i++){int m=j*W+i;V p=unproj(C,i+.5f,j+.5f,z[m]),ca,cb;float wa=0,wb=0;bool ha=samp(A,p,ca,wa,false),hb=samp(B,p,cb,wb,false);if(!ha&&!hb){ha=samp(A,p,ca,wa,true);hb=samp(B,p,cb,wb,true);}if(ha&&hb){float s=(1-t)*wa,r=t*wb;o[m]=(ca*s+cb*r)*(1/(s+r+1e-9f));}else if(ha)o[m]=ca;else if(hb)o[m]=cb;else o[m]={-1,0,0};}
    // the hubs of the reels turn: their own small pictures of this very frame (previz.hubs) take the place of the still ones
    {char b[300];snprintf(b,300,"%s/h%04d.bin",dir.c_str(),n);if(FILE*f=fopen(b,"rb")){int k=0;if(fread(&k,4,1,f)!=1)k=0;while(k--){int r[4];if(fread(r,4,4,f)!=4)break;vector<unsigned char>t(r[2]*r[3]*3);if(fread(t.data(),1,t.size(),f)!=t.size())break;for(int j=0;j<r[3];j++)for(int i=0;i<r[2];i++){int m=(j+r[1])*W+i+r[0];V p=unproj(C,i+r[0]+.5f,j+r[1]+.5f,z[m]);float d=min(hypotf(p.x+.165f,p.y-.058f),hypotf(p.x-.165f,p.y-.058f));if(d>.0352f||p.z<.330f||p.z>.362f)continue;unsigned char*u=&t[(j*r[2]+i)*3];o[m]={powf(u[0]/255.f,2.2f),powf(u[1]/255.f,2.2f),powf(u[2]/255.f,2.2f)};}}fclose(f);}}
    for(int it=0;it<40;it++){bool any=false;q=o;for(int j=0;j<H;j++)for(int i=0;i<W;i++)if(o[j*W+i].x<0){V s{0,0,0};float w=0;for(int e=-1;e<=1;e++)for(int g=-1;g<=1;g++){int I=i+g,J=j+e;if(I<0||J<0||I>=W||J>=H||o[J*W+I].x<0)continue;s=s+o[J*W+I];w++;}if(w>0)q[j*W+i]=s*(1/w);else any=true;}o.swap(q);if(!any)break;}
    if(ap>0){float zf=fo[n];auto coc=[&](float d){return min(34.f,fabsf(ap*C.k*(1/d-1/zf)));};const int NS=72;
      for(int j=0;j<H;j++)for(int i=0;i<W;i++){int m=j*W+i;float d=z[m],r0=coc(d);V s=o[m];float w=1;float R=0;for(int k=0;k<8;k++){float an=k*.785f;int I=i+(int)(cosf(an)*20),J=j+(int)(sinf(an)*20);if((unsigned)I<(unsigned)W&&(unsigned)J<(unsigned)H&&z[J*W+I]<d)R=max(R,coc(z[J*W+I]));}R=max(R,r0);if(R<.6f){q[m]=s;continue;}
        for(int k=1;k<NS;k++){float r=sqrtf(k/(float)NS)*R,an=k*2.39996f+(i*7+j*13)%16*.02f;int I=(int)(i+.5f+r*cosf(an)),J=(int)(j+.5f+r*sinf(an));if((unsigned)I>=(unsigned)W||(unsigned)J>=(unsigned)H)continue;int e=J*W+I;float rs=coc(z[e]);if(z[e]>d+.05f)rs=min(rs,max(r0,.0f));float g=min(1.f,max(0.f,rs-r+1.f));if(g<=0)continue;g*=1/(1+rs*rs*.02f)*(1+r0*r0*.02f);g=min(g,4.f);s=s+o[e]*g;w+=g;}q[m]=s*(1/w);}
      o.swap(q);}
    for(int i=0;i<W*H;i++){auto G=[](float x){return (unsigned char)(powf(min(1.f,max(0.f,x)),1/2.2f)*255+.5f);};out[i*3]=G(o[i].x);out[i*3+1]=G(o[i].y);out[i*3+2]=G(o[i].z);}
    fwrite(out.data(),1,out.size(),stdout);if(getenv("DEPTH"))fwrite(z.data(),4,z.size(),stdout);}
}
