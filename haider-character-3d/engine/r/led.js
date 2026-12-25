import * as THREE from 'three';
// A face made of light on a dark screen. It takes the same expressions and the same weights as the picture face (face.js),
// so every move works with both. All shapes are drawn in head units: x to his left, y down from the top of the head.
const K=['neutral','ah','ee','oh','smile','shut','wow'];
const M={neutral:[9,.8,.8,1.2],ah:[11.5,4.4,4.8,.2],ee:[15,1.8,2.3,1.],oh:[7.4,3.8,4.2,0],smile:[16.5,.8,3.8,3.2],shut:[9.5,.75,.75,.1],wow:[9.5,5.6,6.,0]};   // mouth: width, up, down, curve
export function mkLed(d,size=512){const c=document.createElement('canvas');c.width=c.height=size;const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.NoColorSpace;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;
 return{led:d.led,g:c.getContext('2d'),S:size,K,chin:Object.fromEntries(K.map(k=>[k,0])),chinw:Object.fromEntries(K.map(k=>[k,1])),rt:{texture:t}}}
export function setLed(F,R,up,lo,gz=[0,0]){const g=F.g,k=F.S/128,u=q=>Math.min(1,Math.max(0,up[q]||0));g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,F.S,F.S);g.setTransform(k,0,0,k,64*k,16*k);g.fillStyle=g.strokeStyle=F.led.color;g.shadowColor=F.led.color;g.lineCap='round';
 const bl=u('shut'),sm=u('smile')*(1-bl),wow=u('wow'),ee=u('ee'),gx=gz[0]*1.5,gy=-gz[1]*1.5,eh=Math.max(1.5,11.6*(1+.26*wow-.16*ee)*(1-.93*bl)),ew=7.8*(1+.12*wow+.18*bl),ey=33.6+bl*1.6;
 for(const s of[-1,1]){const x=s*9.3+gx,y=ey+gy;g.save();g.beginPath();if(sm>.04){g.rect(-64,-16,128,128);g.ellipse(x,y+eh*.5+8.2-eh*.62*sm,ew*.98,8.2,0,0,Math.PI*2);g.clip('evenodd')}
  g.shadowBlur=2.4*k;g.beginPath();g.roundRect(x-ew/2,y-eh/2,ew,eh,Math.min(ew,eh)/2);g.fill();g.restore();
  g.save();g.shadowBlur=1.6*k;g.lineWidth=1.7;g.translate(x,24.2-3.*wow+2.*ee+gy*.6);g.rotate(s*(.10+.24*ee-.10*wow));g.beginPath();g.moveTo(-3.8,0);g.lineTo(3.8,0);g.stroke();g.restore()}
 let t=0;const m=[0,0,0,0];for(const q of K.slice(1))t+=lo[q]||0;const nu=Math.max(0,1-t),T=nu+t;for(const q of K){const w=(q==='neutral'?nu:(lo[q]||0))/T;for(let i=0;i<4;i++)m[i]+=w*M[q][i]}
 const [w,a,b,c]=m,y0=47.6+gy*.4;g.shadowBlur=2.4*k;g.beginPath();for(let i=0;i<=64;i++){const q=i/64*Math.PI*2,cx=Math.cos(q),sy=Math.sin(q),x=w/2*Math.sign(cx)*Math.pow(Math.abs(cx),.86),y=y0+(sy<0?a:b)*sy+c*(1-cx*cx)-c*.5;i?g.lineTo(x+gx*.35,y):g.moveTo(x+gx*.35,y)}g.closePath();g.fill();
 F.rt.texture.needsUpdate=true;return[0,0]}
