import * as THREE from 'three';
const bin=(s,T)=>new T(Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer),im=s=>new Promise(r=>{const i=new Image();i.onload=()=>r(i);i.src=s});
// face made of the 478 points of every expression: shapes mix by moving the points, colours follow them
export async function mkFace(d,size=512){const F={K:d.K,n:d.n,L:{},chin:d.chin,chinw:d.chinw};for(const k of d.K)F.L[k]=bin(d.L[k],Float32Array);F.low=bin(d.low,Float32Array);F.al=bin(d.al,Float32Array);const tri=bin(d.tri,Uint32Array);
 F.rt=new THREE.WebGLRenderTarget(size,size,{type:THREE.HalfFloatType,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter});F.sc=new THREE.Scene();F.cam=new THREE.OrthographicCamera(-64,64,16,-112,-10,10);F.pos=new THREE.BufferAttribute(new Float32Array(d.n*3),3);F.w={};F.m={};
 for(const k of d.K){const g=new THREE.BufferGeometry();g.setAttribute('position',F.pos);g.setAttribute('uv',new THREE.BufferAttribute(bin(d.uv[k],Float32Array),2));const w=F.w[k]=new THREE.BufferAttribute(new Float32Array(d.n),1);g.setAttribute('w',w);g.setIndex(new THREE.BufferAttribute(tri,1));
  const t=new THREE.Texture(await im(d.img[k]));t.colorSpace=THREE.NoColorSpace;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.needsUpdate=true;
  const m=new THREE.Mesh(g,new THREE.ShaderMaterial({uniforms:{t:{value:t}},depthTest:false,depthWrite:false,transparent:true,side:THREE.BackSide,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,blendSrcAlpha:THREE.OneFactor,blendDstAlpha:THREE.OneFactor,vertexShader:`attribute float w;varying vec2 u;varying float a;void main(){u=uv;a=w;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,fragmentShader:`uniform sampler2D t;varying vec2 u;varying float a;void main(){gl_FragColor=vec4(texture2D(t,u).rgb*a,a);}`}));m.frustumCulled=false;F.m[k]=m;F.sc.add(m)}
 return F}
// up / lo: {expression: weight} for the eyes-and-brows half and the mouth half
export function setFace(F,R,up,lo,gaze=[0,0]){const n=F.n,K=F.K,P=F.pos.array,su=K.slice(1).reduce((s,k)=>s+(up[k]||0),0),sl=K.slice(1).reduce((s,k)=>s+(lo[k]||0),0),nu=Math.max(0,1-su),nl=Math.max(0,1-sl),tu=nu+su,tl=nl+sl,L0=F.L.neutral;
 for(let i=0;i<n;i++){P[3*i]=L0[2*i];P[3*i+1]=-L0[2*i+1]}
 for(const k of K){const a=(k=='neutral'?nu:(up[k]||0))/tu,b=(k=='neutral'?nl:(lo[k]||0))/tl,W=F.w[k].array,L=F.L[k];let any=0;for(let i=0;i<n;i++){const w=a+(b-a)*F.low[i];W[i]=w*F.al[i];any=Math.max(any,w);if(k!='neutral'){P[3*i]+=w*(L[2*i]-L0[2*i]);P[3*i+1]-=w*(L[2*i+1]-L0[2*i+1])}}F.m[k].visible=any>.002;F.w[k].needsUpdate=true}
 {const ex=1-Math.min(1,up.shut||0);for(let i=468;i<n;i++){P[3*i]+=gaze[0]*ex;P[3*i+1]+=gaze[1]*ex}}
 F.pos.needsUpdate=true;R.setRenderTarget(F.rt);R.setScissorTest(false);R.setClearColor(0,0);R.clear();R.render(F.sc,F.cam);R.setRenderTarget(null);
 let c=0,cw=0;for(const k of K.slice(1)){c+=(lo[k]||0)/tl*F.chin[k];cw+=(lo[k]||0)/tl*(F.chinw[k]-1)}return[c,cw]}
