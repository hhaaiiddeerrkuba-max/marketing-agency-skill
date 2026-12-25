import * as THREE from 'three';
import {make,pose,J,v3,D,Q} from './rig.js';
import {mkFace as mkPic,setFace as setPic} from './face.js';
import {mkLed,setLed} from './led.js';
const mkFace=(d,n)=>d.led?mkLed(d,n):mkPic(d,n),setFace=(F,...a)=>(F.led?setLed:setPic)(F,...a);   // pictures of a face, or a face of light
import {unpackPose} from './play.js';
window.go=async(d,o)=>{const W=o.w,H=o.h,n=o.cells.length,rows=Math.ceil(n/o.cols),R=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.outputColorSpace=THREE.LinearSRGBColorSpace;R.setSize(W*o.cols,H*rows);document.body.append(R.domElement);
 const S=new THREE.Scene();S.background=new THREE.Color('#9aa9c0');const G=await make(d,{}),F=await mkFace(d.face);G.U.fc.value=F.rt.texture;S.add(G.root);
 const fl=new THREE.Mesh(new THREE.PlaneGeometry(4000,4000).rotateX(-Math.PI/2),new THREE.ShaderMaterial({uniforms:{},vertexShader:`varying vec3 w;void main(){w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`,fragmentShader:`varying vec3 w;void main(){vec2 q=abs(fract(w.xz/100.)-.5);float l=step(.485,max(q.x,q.y));gl_FragColor=vec4(mix(vec3(.55,.60,.68),vec3(.40,.45,.55),l),1.);}`}));fl.position.y=-391.5;S.add(fl);
 const sm=new THREE.WebGLRenderTarget(1024,1024,{type:THREE.FloatType,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter});const lc=new THREE.OrthographicCamera(-300,300,300,-300,10,1400);const ms=[[G.body,G.bodyD],[G.hand.R.mesh,G.hand.R.dm],[G.hand.L.mesh,G.hand.L.dm]];R.setScissorTest(true);
 o.cells.forEach((c,i)=>{const P=unpackPose(c.pose,c.f||{});pose(G,P);const jw=setFace(F,R,c.up||{},c.lo||{});G.U.jaw.value.set(jw[0],jw[1],0,0);const [yaw,pit,fh,cy]=c.cam,px=P.pel.p.x,pz=P.pel.p.z;const cam=new THREE.PerspectiveCamera(22,W/H,10,6000),dist=fh/2/Math.tan(11*D);cam.position.set(px+Math.sin(yaw*D)*Math.cos(pit*D)*dist,cy+Math.sin(pit*D)*dist,pz+Math.cos(yaw*D)*Math.cos(pit*D)*dist);cam.lookAt(px,cy,pz);
  const L=v3(.45,.62,.64).applyAxisAngle(v3(0,1,0),yaw*D).normalize();G.U.Lk.value.copy(L);lc.position.copy(L).multiplyScalar(700).add(v3(px,-200,pz));lc.lookAt(px,-200,pz);lc.updateMatrixWorld();lc.updateProjectionMatrix();G.U.lightM.value.multiplyMatrices(lc.projectionMatrix,lc.matrixWorldInverse);
  G.U.shm.value=null;fl.visible=false;const keep=ms.map(m=>m[0].material);ms.forEach(m=>m[0].material=m[1]);const bg=S.background;S.background=null;R.setRenderTarget(sm);R.setScissorTest(false);R.setClearColor('#ffffff',1);R.clear();R.render(S,lc);R.setRenderTarget(null);ms.forEach((m,k)=>m[0].material=keep[k]);S.background=bg;fl.visible=true;G.U.shm.value=sm.texture;R.setScissorTest(true);
  const x=(i%o.cols)*W,y=(rows-1-Math.floor(i/o.cols))*H;R.setViewport(x,y,W,H);R.setScissor(x,y,W,H);R.render(S,cam)});return n};
