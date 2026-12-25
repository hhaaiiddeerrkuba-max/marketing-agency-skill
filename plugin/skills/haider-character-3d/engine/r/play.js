import * as THREE from 'three';
import {make,pose,J,v3,D,Q} from './rig.js';
export const RELAX={i:[14,20,10],m:[18,24,12],r:[22,27,13],k:[26,30,14],s:.4,t:[6,8,12,12]};
export function unpackPose(a,f={}){let i=0;const V=()=>{const v=v3(a[i],a[i+1],a[i+2]);i+=3;return v},q=()=>{const v=new Q(a[i],a[i+1],a[i+2],a[i+3]);i+=4;return v};const pp=V(),sw=V();const P={sway:sw,pel:{p:pp,q:q()},sp:q(),ch:q(),hd:q()};
 for(const s of 'RL')P['arm'+s]={up:V(),fo:V(),F:V(),S:V(),P:V(),sh:V(),f:f[s]||RELAX};for(const s of 'RL'){P['leg'+s]={th:V(),sh:V(),ft:q(),toe:a[i]};i++}return P}
