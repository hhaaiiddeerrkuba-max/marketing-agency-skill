// SDF ray renderer: extruded 2D-SDF solids + spheres, clay/gloss shading, soft shadows, floor reflection
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct{float x,y,z;}V;
static inline V v(float x,float y,float z){V r={x,y,z};return r;}
static inline V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
static inline V sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);}
static inline V mulv(V a,V b){return v(a.x*b.x,a.y*b.y,a.z*b.z);}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V nrm(V a){return mul(a,1.f/sqrtf(dot(a,a)+1e-20f));}
static inline V cross(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline float cl(float x,float a,float b){return x<a?a:(x>b?b:x);}
static inline float sst(float a,float b,float x){x=cl((x-a)/(b-a),0,1);return x*x*(3-2*x);}
typedef struct{ // 40 floats
 float type,px,py,pz, r[9], sc, hw,hh,dep,rnd, cr,cg,cb, gloss, ta,tb,mix, alb, emi, noshadow, brad, side_r,side_g,side_b, pad[8];
}P;
typedef struct{int w,h;const float*d;}Tex;     // sdf in units of half-height-normalised local coords
typedef struct{int w,h;const float*d;}Alb;     // rgba 0..1 linear-ish
static Tex T[256];static Alb A[256];
void set_tex(int i,int w,int h,const float*d){float*c=malloc(4L*w*h);memcpy(c,d,4L*w*h);T[i]=(Tex){w,h,c};}
void set_alb(int i,int w,int h,const float*d){float*c=malloc(16L*w*h);memcpy(c,d,16L*w*h);A[i]=(Alb){w,h,c};}
static inline float bil(const Tex*t,float u,float w){
 float x=cl(u*t->w-.5f,0,t->w-1.001f),y=cl(w*t->h-.5f,0,t->h-1.001f);int i=(int)x,j=(int)y;x-=i;y-=j;const float*d=t->d+j*t->w+i;
 return (d[0]*(1-x)+d[1]*x)*(1-y)+(d[t->w]*(1-x)+d[t->w+1]*x)*y;}
static inline float sdL(const P*p,V q){
 if(p->type>0.5f) return sqrtf(dot(q,q))-p->hw;
 float ax=fabsf(q.x)-p->hw, ay=fabsf(q.y)-p->hh;
 float ox=ax>0?ax:0, oy=ay>0?ay:0;
 float u=(q.x/p->hw+1)*.5f, w=(1-q.y/p->hh)*.5f;
 float d=bil(&T[(int)p->ta],u,w); if(p->mix>0.001f) d+=(bil(&T[(int)p->tb],u,w)-d)*p->mix;
 float out=sqrtf(ox*ox+oy*oy); if(out>0) d=sqrtf(out*out+(d>0?d*d:0));
 float a=d+p->rnd,b=fabsf(q.z)-p->dep+p->rnd; float m=a>b?a:b; a=a>0?a:0;b=b>0?b:0;
 return (m<0?m:0)+sqrtf(a*a+b*b)-p->rnd;}
static inline V toL(const P*p,V w){V d=sub(w,v(p->px,p->py,p->pz));const float*r=p->r;float s=1/p->sc;return v((r[0]*d.x+r[3]*d.y+r[6]*d.z)*s,(r[1]*d.x+r[4]*d.y+r[7]*d.z)*s,(r[2]*d.x+r[5]*d.y+r[8]*d.z)*s);}
static inline V dirL(const P*p,V d){const float*r=p->r;return v(r[0]*d.x+r[3]*d.y+r[6]*d.z,r[1]*d.x+r[4]*d.y+r[7]*d.z,r[2]*d.x+r[5]*d.y+r[8]*d.z);}
static inline V dirW(const P*p,V d){const float*r=p->r;return v(r[0]*d.x+r[1]*d.y+r[2]*d.z,r[3]*d.x+r[4]*d.y+r[5]*d.z,r[6]*d.x+r[7]*d.y+r[8]*d.z);}
static int sph(V o,V d,V c,float R,float*t0,float*t1){V m=sub(o,c);float b=dot(m,d),q=dot(m,m)-R*R,h=b*b-q;if(h<0)return 0;h=sqrtf(h);*t0=-b-h;*t1=-b+h;return *t1>0;}
static int hit(const P*ps,int n,V o,V d,float tmax,float*tb,int skip){int id=-1;float best=tmax;
 for(int k=0;k<n;k++){if(k==skip)continue;const P*p=ps+k;if(p->sc<.004f)continue;float t0,t1;if(!sph(o,d,v(p->px,p->py,p->pz),p->brad*p->sc,&t0,&t1))continue;if(t0<0)t0=0;if(t0>=best)continue;
  V lo=toL(p,o),ld=dirL(p,d);float s=1/p->sc;float t=t0*s,te=(t1<best?t1:best)*s;
  // slab clip in z/x/y
  if(p->type<.5f){float lo3[3]={lo.x,lo.y,lo.z},ld3[3]={ld.x,ld.y,ld.z},b3[3]={p->hw,p->hh,p->dep};int miss=0;
   for(int i=0;i<3;i++){float iv=1.f/(fabsf(ld3[i])<1e-7f?1e-7f:ld3[i]);float a=(-b3[i]-lo3[i])*iv,b=(b3[i]-lo3[i])*iv;if(a>b){float q=a;a=b;b=q;}if(a>t)t=a;if(b<te)te=b;if(t>te){miss=1;break;}}if(miss)continue;}
  for(int i=0;i<90&&t<te+.01f;i++){V q=add(lo,mul(ld,t));float h=sdL(p,q);if(h<.0007f*(1+t*.12f)){float tw=t*p->sc;if(tw<best){best=tw;id=k;}break;}t+=h*.9f;}
 }*tb=best;return id;}
static float shadow(const P*ps,int n,V o,V d,float k,int self){float res=1;
 for(int j=0;j<n;j++){const P*p=ps+j;if(p->sc<.004f||p->noshadow>.5f)continue;float t0,t1;float R=p->brad*p->sc;V c=v(p->px,p->py,p->pz);float ex=1.12f;if(!sph(o,d,c,R*ex+.12f,&t0,&t1))continue;if(t0<0)t0=0;
  V lo=toL(p,o),ld=dirL(p,d);float s=1/p->sc;float t=t0*s+(j==self?.05f:.012f),te=t1*s;float r=1;
  for(int i=0;i<26&&t<te;i++){float h=sdL(p,add(lo,mul(ld,t)));if(h<.0015f){r=0;break;}float q=k*h/(t+.15f);if(q<r)r=q;t+=cl(h,.03f,.5f);}
  r=cl(r,0,1);r=r*r*(3-2*r);if(r<res)res=r;if(res<.005f)return 0;}
 return res;}
static V KEY={-.42f,.72f,-.68f};
static V env(V r,V sky,V gnd){ // studio: gradient + two softboxes
 float t=r.y*.5f+.5f;V c=add(mul(gnd,1-t),mul(sky,t));
 V k=nrm(v(-.55f,.62f,-.56f));V a=nrm(cross(v(0,1,0),k)),b=cross(k,a);float f=dot(r,k);
 if(f>.05f){float x=dot(r,a)/f,y=dot(r,b)/f;float m=sst(.42f,.34f,fabsf(x))*sst(.30f,.22f,fabsf(y));c=add(c,mul(v(1,1,1),2.6f*m));}
 V k2=nrm(v(.9f,.35f,-.25f));V a2=nrm(cross(v(0,1,0),k2)),b2=cross(k2,a2);f=dot(r,k2);
 if(f>.05f){float x=dot(r,a2)/f,y=dot(r,b2)/f;c=add(c,mul(v(.75f,.85f,1),1.1f*sst(.16f,.1f,fabsf(x))*sst(.9f,.6f,fabsf(y))));}
 return c;}
static V albedo(const P*p,V q,V nl){V c=v(p->cr,p->cg,p->cb);
 if(p->type<.5f){float s=sst(.75f,.25f,fabsf(nl.z));c=add(mul(c,1-s),mul(v(p->side_r,p->side_g,p->side_b),s));}
 if(p->alb>=0&&nl.z<-.55f){const Alb*a=&A[(int)p->alb];float x=cl((q.x/p->hw+1)*.5f*a->w-.5f,0,a->w-1.001f),y=cl((1-q.y/p->hh)*.5f*a->h-.5f,0,a->h-1.001f);int i=x,j=y;x-=i;y-=j;const float*d=a->d+4*(j*a->w+i),*e=d+4*a->w;float o[4];
  for(int k=0;k<4;k++)o[k]=(d[k]*(1-x)+d[4+k]*x)*(1-y)+(e[k]*(1-x)+e[4+k]*x)*y;
  c=add(mul(c,1-o[3]),v(o[0],o[1],o[2]));}
 return c;}
static V shade(const P*ps,int n,int id,V o,V d,float t,int cheap,V bgc){const P*p=ps+id;V w=add(o,mul(d,t));V q=toL(p,w);
 V nl;if(p->type>.5f)nl=nrm(q);else{float e=.010f;float a=sdL(p,add(q,v(e,-e,-e))),b=sdL(p,add(q,v(-e,-e,e))),c=sdL(p,add(q,v(-e,e,-e))),g=sdL(p,add(q,v(e,e,e)));nl=nrm(v(a-b-c+g,-a-b+c+g,-a+b-c+g));}
 V N=nrm(dirW(p,nl));V al=albedo(p,q,nl);float nd=dot(N,KEY);float sh=nd>0?(cheap?1:shadow(ps,n,add(w,mul(N,.012f)),KEY,9,id)):0;
 float wrap=cl((nd+.28f)/1.28f,0,1);float dif=cl(nd,0,1)*sh*.82f+wrap*.18f*(.4f+.6f*sh);
 float ao=1;if(!cheap){float s=0;for(int i=1;i<=3;i++){float h=.05f*i;s+=(h-cl(sdL(p,add(q,mul(nl,h))),0,h))/h;}ao=1-.22f*s;
  for(int j=0;j<n;j++)if(j!=id){const P*z=ps+j;V m=sub(w,v(z->px,z->py,z->pz));float R=z->brad*z->sc+.45f;if(z->sc<.004f||dot(m,m)>R*R)continue;float h=sdL(z,toL(z,w))*z->sc;ao*=1-.42f*expf(-cl(h,0,9)*5.5f);}}
 ao*=.62f+.38f*sst(-.02f,.55f,w.y+.12f*N.y);
 V sky=v(.93f,.95f,1.08f),gnd=mul(bgc,.62f);float up=N.y*.5f+.5f;V amb=add(mul(gnd,1-up),mul(sky,up));
 V col=mulv(al,add(mul(v(1.16f,1.10f,1.0f),dif*1.05f),mul(amb,.60f*ao)));
 // cheap subsurface: saturated lift at the terminator
 col=add(col,mul(mulv(al,al),.10f*(1-fabsf(nd))*ao));
 V r=sub(d,mul(N,2*dot(d,N)));float fr=.04f+.96f*powf(1-cl(-dot(N,d),0,1),5);V e=env(r,v(.85f,.9f,1.05f),mul(bgc,.6f));
 col=add(col,mul(e,(fr*.8f+.055f)*p->gloss*(.35f+.65f*ao)*(.5f+.5f*sh)));
 col=add(mul(col,.765f),mul(al,p->emi));return col;}
static inline float tm(float x){x=x<0?0:x;return x<.92f?x:.92f+.08f*(1-expf(-(x-.92f)*12.5f));}
static V pix(const P*ps,int n,V o,V d,V bgc,int*idp,float*tp,float reflk){float t;int id=hit(ps,n,o,d,1e9f,&t,-1);float tf=d.y<-1e-4f?-o.y/d.y:1e9f;
 if(id>=0&&t<tf){*idp=id;*tp=t;return shade(ps,n,id,o,d,t,0,bgc);}
 *idp=-1;*tp=tf;if(tf>70)return bgc;
 V w=add(o,mul(d,tf));float fade=sst(60,18,tf);float sh=shadow(ps,n,add(w,v(0,.004f,0)),KEY,5.5f,-1);float ao=1;
 for(int j=0;j<n;j++){const P*z=ps+j;V m=sub(w,v(z->px,z->py,z->pz));float R=z->brad*z->sc+.9f;if(z->sc<.004f||z->noshadow>.5f||dot(m,m)>R*R)continue;float h=sdL(z,toL(z,w))*z->sc;float u=sst(R,R-.7f,sqrtf(dot(m,m)));ao*=1-.5f*u*expf(-cl(h,0,9)*3.2f);}
 float s=(1-fade*.34f*(1-sh))*(1-fade*(1-ao)*.8f);V tint=v(s,s*1.0f+.0f,s+(1-s)*.16f);tint=v(tint.x+(1-s)*.03f,tint.y,tint.z);V c=mulv(bgc,tint);
 if(reflk>0){V rd=v(d.x,-d.y,d.z);float t2;int k=hit(ps,n,add(w,v(0,.002f,0)),rd,6,&t2,-1);if(k>=0){float fr=reflk*(.35f+1.9f*powf(1-cl(-d.y,0,1),3))*expf(-t2*.55f);fr=cl(fr,0,.5f)*fade;V rc=shade(ps,n,k,add(w,v(0,.002f,0)),rd,t2,1,bgc);c=add(mul(c,1-fr),mul(rc,fr));}}
 return c;}
// cam: pos3 right3 down3 fwd3 foc ; bg = W*H*3 float
void render(const P*ps,int n,const float*cam,int W,int H,const float*bg,float*out,float reflk,int aa){
 KEY=nrm(KEY);V o=v(cam[0],cam[1],cam[2]),r=v(cam[3],cam[4],cam[5]),dn=v(cam[6],cam[7],cam[8]),f=v(cam[9],cam[10],cam[11]);float foc=cam[12]*H;
 int*id=malloc(4L*W*H);float*dp=malloc(4L*W*H);
 #define RAY(X,Y) nrm(add(f,add(mul(r,((X)-W*.5f)/foc),mul(dn,((Y)-H*.5f)/foc))))
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){long i=(long)y*W+x;V b=v(bg[3*i],bg[3*i+1],bg[3*i+2]);V c=pix(ps,n,o,RAY(x+.5f,y+.5f),b,id+i,dp+i,reflk);out[3*i]=c.x;out[3*i+1]=c.y;out[3*i+2]=c.z;}
 if(aa>0){unsigned char*ed=calloc(W*(long)H,1);
  for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){long i=(long)y*W+x;int e=0;long nb[4]={i-1,i+1,i-W,i+W};float l=out[3*i]+out[3*i+1]+out[3*i+2];for(int k=0;k<4;k++){long j=nb[k];if(id[j]!=id[i])e=1;else if(id[i]>=0&&fabsf(out[3*j]+out[3*j+1]+out[3*j+2]-l)>.16f)e=1;}ed[i]=e;}
  for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){long i=(long)y*W+x;if(!ed[i])continue;V b=v(bg[3*i],bg[3*i+1],bg[3*i+2]);V s=v(0,0,0);int I;float D;
   for(int a=0;a<aa;a++)for(int c=0;c<aa;c++){V q=pix(ps,n,o,RAY(x+(a+.5f)/aa,y+(c+.5f)/aa),b,&I,&D,reflk);s=add(s,v(tm(q.x),tm(q.y),tm(q.z)));}
   s=mul(s,1.f/(aa*aa));out[3*i]=-s.x-1;out[3*i+1]=-s.y-1;out[3*i+2]=-s.z-1;}
  free(ed);}
 for(long i=0;i<3L*W*H;i++)out[i]=out[i]<=-1?-out[i]-1:tm(out[i]);
 free(id);free(dp);}
