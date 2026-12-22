// Toma 8: átomo de magnesio. Nube de probabilidad electrónica (capas 1s/2s/2p/3s) por marcha de rayos + núcleo de 24 nucleones.
// g++ -O3 -march=native -ffast-math -fopenmp e8_atomo.cpp -o e8 ; ./e8 carpeta f0 f1 paso ancho nframes
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <string>
#include <vector>
#include <algorithm>
using namespace std; typedef float F;
struct V{F x,y,z; V(F a=0,F b=0,F c=0):x(a),y(b),z(c){} };
inline V operator+(V a,V b){return V(a.x+b.x,a.y+b.y,a.z+b.z);} inline V operator-(V a,V b){return V(a.x-b.x,a.y-b.y,a.z-b.z);} inline V operator*(V a,F s){return V(a.x*s,a.y*s,a.z*s);} inline V operator*(V a,V b){return V(a.x*b.x,a.y*b.y,a.z*b.z);}
inline F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} inline F len(V a){return sqrtf(dot(a,a));} inline V nor(V a){return a*(1/len(a));} inline V cross(V a,V b){return V(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
inline F sst(F a,F b,F x){F t=min(1.f,max(0.f,(x-a)/(b-a)));return t*t*(3-2*t);}
inline uint32_t H(int x,int y,int z){uint32_t n=x*374761393u+y*668265263u+z*2246822519u;n=(n^(n>>13))*1274126177u;return n^(n>>16);}
inline F h1(int x,int y,int z){return (H(x,y,z)&0xffffff)/16777215.f;}
inline F vn(V p){int x=floorf(p.x),y=floorf(p.y),z=floorf(p.z);F a=p.x-x,b=p.y-y,c=p.z-z;a=a*a*(3-2*a);b=b*b*(3-2*b);c=c*c*(3-2*c);
 auto L=[](F u,F v,F t){return u+(v-u)*t;};return L(L(L(h1(x,y,z),h1(x+1,y,z),a),L(h1(x,y+1,z),h1(x+1,y+1,z),a),b),L(L(h1(x,y,z+1),h1(x+1,y,z+1),a),L(h1(x,y+1,z+1),h1(x+1,y+1,z+1),a),b),c);}
inline F fb(V p,int o){F s=0,a=.5;for(int i=0;i<o;i++){s+=a*vn(p);p=V(p.y*2.03f+7.1f,p.z*2.03f+3.3f,p.x*2.03f+1.7f);a*=.5;}return s;}
static F T; static V ax1,ax2,ax3;
// densidad y color de emisión de la nube en p (radio atómico ~1)
inline V cloud(V p,F&den){
  F r=len(p); den=0; if(r>1.75f||r<.012f) return V();
  F tw=.55f*T+1.2f*(1-r); F c=cosf(tw*.5f),s=sinf(tw*.5f); V q(p.x*c-p.z*s,p.y,p.x*s+p.z*c);
  V sp=q*(1/r); F fl=fb(V(sp.x*2.6f+r*2.2f,sp.y*2.6f-T*.35f,sp.z*2.6f+T*.22f)+q*1.6f,4);
  F fil=1-fabsf(2*fb(q*5.2f+V(fl*2.4f,T*.30f,fl*1.7f),3)-1.0f*.92f); fil=powf(max(0.f,fil),7.f);
  auto sh=[&](F R,F w){F d=(r-R*(1+.10f*(fl-.45f)))/w;return expf(-d*d);};
  F m=sst(.36f,.62f,fl); m=m*m;
  F s3=sh(1.12f,.20f)*(.10f+.75f*m)+.16f*expf(-fabsf(r-1.1f)*3.2f)*m;
  F l1=dot(sp,ax1),l2=dot(sp,ax2),l3=dot(sp,ax3); F lob=l1*l1*l1*l1+l2*l2*l2*l2+l3*l3*l3*l3;
  F p2=sh(.50f,.115f)*(.18f+2.1f*lob*lob)*(.35f+1.0f*m); F s2=sh(.34f,.05f)*.35f*(.4f+m); F s1=sh(.125f,.035f)*(.7f+.8f*m);
  F fs=.16f+4.2f*fil; fs*=sst(1.72f,1.25f,r); den=(s3*.8f+p2*1.5f+s2+s1*1.4f)*fs;
  V col=V(.10f,.62f,.42f)*(s3*.8f)+V(.16f,.42f,1.0f)*(p2*1.5f)+V(.55f,.45f,1.0f)*s2+V(1.0f,.72f,.38f)*(s1*1.4f);
  return col*fs;
}
int main(int c,char**v){
  string out=v[1]; int f0=atoi(v[2]),f1=atoi(v[3]),st=atoi(v[4]),W=atoi(v[5]),NF=atoi(v[6]),HH=(W*16/9)/2*2;
  const F RN=.0135f; // radio de nucleón (núcleo exagerado para que sea visible)
  srand(7); auto R=[&]{return rand()/(F)RAND_MAX;}; vector<V> nu; vector<int> pr;
  for(int i=0;i<24;i++){F z=1-2*(i+.5f)/24,a=i*2.39996f,s=sqrtf(1-z*z);nu.push_back(V(cosf(a)*s,sinf(a)*s,z)*(i<4?.6f:2.2f));pr.push_back(i%2);}
  for(int it=0;it<900;it++) for(int i=0;i<24;i++){V f=nu[i]*-.03f;for(int j=0;j<24;j++)if(j!=i){V d=nu[i]-nu[j];F l=len(d)+1e-5f;if(l<1.86f)f=f+d*((1.86f-l)*.22f/l);}nu[i]=nu[i]+f;}
  // puntos: "mediciones" de electrones repartidas según la densidad
  int NP=90000; struct P{V p;F ph,fr;V c;}; vector<P> pt; T=0;ax1=V(1,0,0);ax2=V(0,1,0);ax3=V(0,0,1);
  while((int)pt.size()<NP){V p(R()*3.2f-1.6f,R()*3.2f-1.6f,R()*3.2f-1.6f);F s=pt.size()%3==0?.45f:1;p=p*s;F d;V k=cloud(p,d);if(d>R()*1.6f)pt.push_back({p,R()*6.28f,2+R()*7,k*(1/(d+1e-4f))});}
  vector<V> im(W*HH),bk(W*HH);
  for(int f=f0;f<min(f1,NF);f+=st){
    T=f/24.f; F a=.35f+.16f*T; ax1=V(cosf(a),.25f*sinf(a),sinf(a));ax1=nor(ax1);ax2=nor(cross(ax1,V(.2f,.1f,1)));ax3=cross(ax1,ax2);
    F lz=.62f*T+.075f*T*T; F D=5.2f*expf(-lz*1.0f); D=max(D,0.f)+.118f;  // termina junto al núcleo
    V pos(D*.22f*sinf(.5f*T+.4f),D*.16f*cosf(.6f*T),D); pos=pos+V(sinf(T*2.1f)+.5f*sinf(T*4.7f),cosf(T*1.7f)+.5f*sinf(T*5.3f),0)*(.0035f*D);
    V fw=nor(V()-pos),rt=nor(cross(fw,V(.05f*sinf(T),1,0))),up=cross(rt,fw); F fv=.5f; // mitad de la altura a distancia 1
    F amb=.13f+.87f*sst(.15f,1.3f,D); F nr=0; vector<V> N(24); F br=1+.03f*sinf(T*5); for(int i=0;i<24;i++){N[i]=(nu[i]*br+V(sinf(T*9+i*2.1f),cosf(T*8+i*1.7f),sinf(T*7+i*3.3f))*.07f)*RN;nr=max(nr,len(N[i])+RN);}
    #pragma omp parallel for schedule(dynamic,8)
    for(int y=0;y<HH;y++)for(int x=0;x<W;x++){
      auto ray=[&](F ox,F oy){F u=(x+ox-W*.5f)/(HH*.5f)*fv,w=-(y+oy-HH*.5f)/(HH*.5f)*fv;return nor(fw+rt*u+up*w);};
      V d=ray(.5f,.5f); V col; F tr=1;
      // núcleo, 2x2 muestras
      V nc; F cov=0,tn=1e9; F b0=dot(V()-pos,d); F mind=len(pos+d*b0);
      if(mind<nr*1.1f) for(int s=0;s<4;s++){V e=ray(.25f+.5f*(s&1),.25f+.5f*(s>>1));F best=1e9;int id=-1;for(int i=0;i<24;i++){V o=pos-N[i];F b=dot(o,e),q=b*b-dot(o,o)+RN*RN;if(q>0){F t=-b-sqrtf(q);if(t>0&&t<best){best=t;id=i;}}}
        if(id>=0){cov+=.25f;tn=min(tn,best);V p=pos+e*best,n=nor(p-N[id]);F oc=1;for(int j=0;j<24;j++)if(j!=id){V q=N[j]-p;F l=len(q);F k=max(0.f,dot(n,q*(1/l)));oc*=1-.92f*k*min(1.f,1.5f*RN*RN/(l*l));}
          V ln=(p-N[id])*(1/RN); F tx=fb(ln*2.3f+V(id*3.f,T*.5f,0),4),t2=fb(ln*6.5f+V(id*5.f,-T*.8f,1),3); V bump(fb(ln*5+V(9,id,T*.4f),3)-.45f,fb(ln*5+V(2,id,T*.4f),3)-.45f,fb(ln*5+V(5,id,T*.4f),3)-.45f); n=nor(n+bump*.38f);
          V base=pr[id]?V(1.0f,.17f,.035f):V(.24f,.42f,.85f); base=base*(.62f+.42f*tx); V L1=nor(V(-.5f,.7f,.55f)),L2=nor(V(.8f,-.3f,-.25f)); F di=max(0.f,dot(n,L1)*.75f+.25f),d2=max(0.f,dot(n,L2)*.6f+.4f); F fr=powf(1-max(0.f,-dot(n,e)),3.f); V h=nor(L1-e); F spx=powf(max(0.f,dot(n,h)),70.f);
          V k=base*V(1.0f,.93f,.8f)*(di*di*1.15f)+base*V(.35f,.6f,1)*(d2*.32f)+(pr[id]?V(1.f,.42f,.12f):V(.45f,.7f,1.f))*(fr*fr*.55f)+V(1,.95f,.85f)*(spx*.7f)+(pr[id]?V(1,.30f,.06f):V(.2f,.4f,1))*(powf(t2,4.f)*2.2f*sst(.35f,.65f,tx)+.10f); nc=nc+k*(oc*.25f);} }
      F tmax=cov>.5f?tn:1e9; V o=pos; F b=dot(o,d),q=b*b-dot(o,o)+1.75f*1.75f;
      if(q>0){F sq=sqrtf(q),t0=max(.004f,-b-sq),t1=min(tmax,-b+sq); int n=W>500?120:80; F ju=h1(x,y,f);
        // pasos más finos cerca del centro
        F tc=min(max(-b,t0),t1); F m0=max(.02f,mind); F A0=asinhf((t0-tc)/m0),A1=asinhf((t1-tc)/m0),pt_=t0;
        for(int i=0;i<n;i++){F t=tc+m0*sinhf(A0+(A1-A0)*(i+ju)/n);F dt=max(0.f,t-pt_);pt_=t;F de;V k=cloud(pos+d*t,de);F fa=sst(.03f,.45f,t);F s=fa;col=col+k*(tr*dt*s*.34f*amb);tr*=expf(-de*dt*s*.55f);}
      }
      F gl=mind/ (nr*1.0f); col=col+V(1.f,.55f,.22f)*(.42f*expf(-gl*1.8f)*(cov<1?1:.3f))+V(.5f,.5f,1.f)*(.05f/(1+gl*.5f));
      F un=fb(d*5+V(0,0,3),4); col=col+(V(.010f,.040f,.034f)*(.3f+1.8f*un*un)+V(.02f,.05f,.02f)*powf(un,4.f))*tr;
      im[y*W+x]=col*(1-cov)+(nc+col*.55f)*cov; }
    // electrones: puntos con desenfoque según profundidad
    fill(bk.begin(),bk.end(),V()); F foc=D*.92f; F ca=cosf(.28f*T),sa=sinf(.28f*T);
    for(auto&e:pt){V p(e.p.x*ca-e.p.z*sa,e.p.y,e.p.x*sa+e.p.z*ca);p=p+V(sinf(T*e.fr*.35f+e.ph),cosf(T*e.fr*.3f+2*e.ph),sinf(T*e.fr*.4f+3*e.ph))*.018f;V q=p-pos;F z=dot(q,fw);if(z<.035f)continue;F X=W*.5f+dot(q,rt)/z/fv*HH*.5f,Y=HH*.5f-dot(q,up)/z/fv*HH*.5f;
      F fk=powf(.5f+.5f*sinf(T*e.fr+e.ph),4.f); F r=max(.65f*W/720.f,min(26.f*W/720,.012f*HH*fabsf(z-foc)/z+.0009f*HH/z*.5f)); if(X<-r||Y<-r||X>=W+r||Y>=HH+r)continue; F I=fk*1.1f*W/720*W/720/(r*r+.6f)*min(1.f,z/.25f)*(1+.35f/z); V cc=(e.c*.6f+V(.4f,.45f,.45f))*I;
      int x0=max(0,(int)(X-r-1)),x1=min(W-1,(int)(X+r+1)),y0=max(0,(int)(Y-r-1)),y1=min(HH-1,(int)(Y+r+1));for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){F dd=hypotf(x+.5f-X,y+.5f-Y);F w=min(1.f,max(0.f,r+.5f-dd));if(w>0)bk[y*W+x]=bk[y*W+x]+cc*w;}}
    for(int i=0;i<W*HH;i++)im[i]=im[i]+bk[i]*(.42f*(.45f+.55f*amb));
    char nm[64];sprintf(nm,"/%04d.raw",f);FILE*o=fopen((out+nm).c_str(),"wb");int hd[2]={W,HH};fwrite(hd,4,2,o);fwrite(im.data(),12,W*HH,o);fclose(o);printf("e8 %d D=%.3f\n",f,D);fflush(stdout);
  }}
