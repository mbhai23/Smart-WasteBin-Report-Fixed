import heapq, math, os, random, tempfile, threading, time
import xml.etree.ElementTree as ET
import streamlit as st
import streamlit.components.v1 as components
import backend as B

st.set_page_config(page_title="Smart WasteBin | F-10", layout="wide")

HTML = r"""<!doctype html><meta charset="utf-8"><style>
body{margin:0;overflow:hidden;font:12px system-ui,sans-serif;background:#081426;color:#e6f1f5}
canvas{display:block;touch-action:none;cursor:grab}
#top,#p{position:fixed;background:#0d1f38ee;border:1px solid #1d4a5c;border-radius:10px}
#top{left:8px;top:8px;right:8px;display:flex;flex-wrap:wrap;gap:18px;padding:7px 14px}b{color:#3ee0c0}
#p{right:8px;top:58px;width:220px;max-height:calc(100% - 70px);overflow:auto;padding:8px}
#p.min{width:56px}#p.min>div{display:none}
button,select{width:100%;margin:3px 0;padding:6px;border-radius:6px;border:1px solid #2a6675;background:#12304c;color:#fff;cursor:pointer}
.tabs{display:flex;gap:3px}.on{background:#127c6e}table{border-collapse:collapse;width:100%;font-size:11px}td{border-bottom:1px solid #1d4a5c;padding:2px}
#msg{color:#ffd166;margin:5px 0;white-space:pre-line}#hint{position:fixed;left:10px;bottom:8px;background:#0d1f38cc;padding:5px 9px;border-radius:6px}
</style><script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script><div id="hint"></div><div id="top"></div><div id="p"><button id="min">☰</button><div>
<button id="snd">Sound: on</button><div class="tabs"><button data-t="0" class="on">Simulate</button><button data-t="1">Operate</button><button data-t="2">Report</button></div>
<div id="t0">Algorithm 1<select id="a1"></select>Algorithm 2<select id="a2"></select><button id="gen">Generate Route</button></div>
<div id="t1" hidden><button id="traffic">Start traffic</button><button id="jamb">Heavy traffic ahead</button><button id="block">Close a road ahead</button>Jam clears in<select id="wait"><option value="2">2 min</option><option value="5">5 min</option><option value="15" selected>15 min</option></select>Clicking a route road makes<select id="mode"><option value="jam">heavy traffic</option><option value="reroute">a closure</option></select><button id="go">Start / pause truck</button><button id="reset">Reset simulation</button><div class="tabs"><button id="zin">＋</button><button id="zout">－</button><button id="follow">Follow truck</button></div></div>
<div id="t2" hidden><button id="all">Compare all 12 combinations</button><div id="rep"></div></div>
<div id="msg">Choose algorithms, then generate.</div></div></div><script>
const $=id=>document.getElementById(id), post=(type,o)=>parent.postMessage({isStreamlitMessage:true,type,...o},"*");
let D,runs=[],sel=0,path=[],stops=[],pos=0,moving=false,blocked=[],old=null,traffic=false,cars=[],pend=0,comparisonRuns=[],note="No",V=[-230,-20,1090,660],A=-.3,T=.68,jams=[],timer=0,auto=false,last=0,ready=false;
const T3=window.THREE, K=100;                       // 1 km = 100 scene units
let scene,cam,ren,truck,wheels=[],gRoute,gJam,gPts,gCars,follow=false,target,R=285,th=.25,ph=.82,meshes=[];
const N=n=>D.nodes[n], V3=(p,h=0)=>new T3.Vector3(p[0]*K,h,p[1]*K);
const edge=(a,b)=>{const g=D.geo[a+"-"+b];return g||D.geo[b+"-"+a].slice().reverse()};
const elen=g=>g.slice(1).reduce((t,p,i)=>t+Math.hypot(p[0]-g[i][0],p[1]-g[i][1]),0);
function along(g,f){let d=f*elen(g);for(let i=1;i<g.length;i++){const a=g[i-1],b=g[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]);if(d<=l||i==g.length-1){const t=l?Math.min(1,d/l):0;return[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,Math.atan2(b[1]-a[1],b[0]-a[0])]}d-=l}}
const key=(a,b)=>[a,b].sort().join("-"), idx=()=>Math.floor(pos+1e-9);
const km=p=>p.slice(1).reduce((s,n,i)=>s+D.dist[key(p[i],n)],0);
let decision="No jam yet";
const jammed=(a,b)=>jams.some(e=>D.share[key(...e)].includes(key(a,b)));
const mins=p=>p.slice(1).reduce((t,n,i)=>{const k=key(p[i],n);return t+D.min[k]*(jammed(p[i],n)?D.factor:1)},0);
const got=()=>stops.filter(s=>s[0]<=pos+1e-9).map(s=>s[1]);
const done=()=>path.length&&pos>=path.length-1;
const say=t=>$("msg").textContent=t;

const mats={};const mat=c=>mats[c]||(mats[c]=new T3.MeshLambertMaterial({color:c}));
function put(geo,c,x,y,z,parent=scene,ry=0){const m=new T3.Mesh(geo,typeof c=="object"?c:mat(c));m.position.set(x,y,z);m.rotation.y=ry;parent.add(m);return m}
const cube=(w,h,d,c,x,y,z,p,ry)=>put(new T3.BoxGeometry(w,h,d),c,x,y,z,p,ry), cyl=(r1,r2,h,c,x,y,z,p,n=14)=>put(new T3.CylinderGeometry(r1,r2,h,n),c,x,y,z,p);
function canvasTex(w,h,f){const c=document.createElement("canvas");c.width=w;c.height=h;f(c.getContext("2d"));const t=new T3.CanvasTexture(c);return t}
function label(text,x,z,h=9,size=1,bg="#0d1f38"){const t=canvasTex(512,96,g=>{g.font="bold 44px system-ui";const w=g.measureText(text).width+36;g.fillStyle=bg;g.globalAlpha=.85;g.fillRect(256-w/2,14,w,68);g.globalAlpha=1;g.fillStyle="#fff";g.textAlign="center";g.fillText(text,256,63)});
 const s=new T3.Sprite(new T3.SpriteMaterial({map:t,depthTest:false,sizeAttenuation:false}));s.position.set(x,h,z);s.scale.set(.2*size,.0375*size,1);s.renderOrder=9;return s}
function ribbon(g,w,color,h,parent=scene){return ribbons([g],w,color,h,parent)}
// Many road lines (with rounded joints) merged into one mesh, so the browser stays fast
function ribbons(list,w,color,h,parent=scene){const v=[];const tri=(...p)=>{for(const q of p)v.push(q[0],h,q[1])};
 for(const g of list){for(let i=1;i<g.length;i++){const a=[g[i-1][0]*K,g[i-1][1]*K],b=[g[i][0]*K,g[i][1]*K],l=Math.hypot(b[0]-a[0],b[1]-a[1])||1,nx=-(b[1]-a[1])/l*w/2,nz=(b[0]-a[0])/l*w/2;
   tri([a[0]+nx,a[1]+nz],[b[0]+nx,b[1]+nz],[a[0]-nx,a[1]-nz]);tri([a[0]-nx,a[1]-nz],[b[0]+nx,b[1]+nz],[b[0]-nx,b[1]-nz])}
  for(const p of g){const x=p[0]*K,z=p[1]*K;for(let k=0;k<8;k++){const a=k*Math.PI/4,c=a+Math.PI/4;tri([x,z],[x+Math.cos(c)*w/2,z+Math.sin(c)*w/2],[x+Math.cos(a)*w/2,z+Math.sin(a)*w/2])}}}
 const q=new T3.BufferGeometry();q.setAttribute("position",new T3.Float32BufferAttribute(v,3));const n=new Float32Array(v.length);for(let i=1;i<n.length;i+=3)n[i]=1;q.setAttribute("normal",new T3.BufferAttribute(n,3));
 const m=new T3.Mesh(q,new T3.MeshLambertMaterial({color,side:T3.DoubleSide}));parent.add(m);return m}
function flatPoly(pts,color,h){const sh=new T3.Shape(pts.map(p=>new T3.Vector2(p[0]*K,-p[1]*K)));const m=put(new T3.ShapeGeometry(sh),new T3.MeshLambertMaterial({color,side:T3.DoubleSide}),0,h,0);m.rotation.x=-Math.PI/2;return m}
function inside(p,poly){let c=false;for(let i=0,j=poly.length-1;i<poly.length;j=i++){const a=poly[i],b=poly[j];if((a[1]>p[1])!=(b[1]>p[1])&&p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])c=!c}return c}
function instanced(geo,list,m){const im=new T3.InstancedMesh(geo,m||new T3.MeshLambertMaterial(),list.length),o=new T3.Object3D(),c=new T3.Color();
 list.forEach((e,i)=>{o.position.set(e.x,e.y,e.z);o.rotation.set(0,e.r||0,0);o.scale.set(e.sx||1,e.sy||1,e.sz||1);o.updateMatrix();im.setMatrixAt(i,o.matrix);if(e.c!=null)im.setColorAt(i,c.set(e.c))});scene.add(im);return im}

function town(){let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
 const used=new Map(),cell=(x,z)=>Math.round(x/3)+","+Math.round(z/3);
 const block=(x,z)=>used.set(cell(x,z),1), busy=(x,z)=>used.has(cell(x,z));
 for(const st of D.streets)for(let f=0,n=Math.ceil(elen(st.pts)*120);f<=n;f++){const p=along(st.pts,f/(n||1));block(p[0]*K,p[1]*K)}
 for(const pk of D.parks){flatPoly(pk,0x4f9a57,.12);const xs=pk.map(p=>p[0]),ys=pk.map(p=>p[1]),x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys),cx=(x0+x1)/2,cy=(y0+y1)/2;
  ribbon([[x0+(x1-x0)*.08,cy],[cx,cy-(y1-y0)*.18],[x1-(x1-x0)*.08,cy]],.8,0xd9c9a3,.16);ribbon([[cx,y0+(y1-y0)*.08],[cx,y1-(y1-y0)*.08]],.8,0xd9c9a3,.17);
  const pond=put(new T3.CircleGeometry(Math.min(x1-x0,y1-y0)*K*.13,24),0x3fa7d6,(cx+(x1-x0)*.2)*K,.2,(cy+(y1-y0)*.18)*K);pond.rotation.x=-Math.PI/2;
  for(let i=-1;i<2;i+=2){cube(1.6,.25,.5,0x8b5a2b,cx*K+i*2.5,.7,cy*K-1.4);cube(1.6,.7,.15,0x8b5a2b,cx*K+i*2.5,1.1,cy*K-1.65)}}
 const trunks=[],leaves=[],tree=(x,z,s=1)=>{trunks.push({x,y:.6*s,z,sy:s});leaves.push({x,y:1.9*s,z,sx:s,sy:s*(1+rnd()*.5),sz:s,c:[0x2f7d3b,0x3f9648,0x57a85a,0x276a34][rnd()*4|0]})};
 for(const pk of D.parks){const xs=pk.map(p=>p[0]),ys=pk.map(p=>p[1]);for(let i=0;i<90;i++){const p=[Math.min(...xs)+rnd()*(Math.max(...xs)-Math.min(...xs)),Math.min(...ys)+rnd()*(Math.max(...ys)-Math.min(...ys))];if(inside(p,pk)&&!busy(p[0]*K,p[1]*K))tree(p[0]*K,p[1]*K,.8+rnd()*.7)}}
 const walls=[],roofs=[],doors=[],flats=[];
 const free=(x,z)=>!busy(x,z)&&!busy(x+1.4,z)&&!busy(x-1.4,z)&&!busy(x,z+1.4)&&!busy(x,z-1.4)&&!D.parks.some(p=>inside([x/K,z/K],p));
 for(const b of D.buildings){const sh=new T3.Shape(b.map(p=>new T3.Vector2(p[0]*K,-p[1]*K)));const h=1.4+rnd()*2.2;const m=put(new T3.ExtrudeGeometry(sh,{depth:h,bevelEnabled:false}),[0xe8dcc4,0xd9c3a5,0xc9d3dc,0xe3b7a0][rnd()*4|0],0,0,0);m.rotation.x=-Math.PI/2;for(const p of b)block(p[0]*K,p[1]*K)}
 for(const st of D.streets){const L=elen(st.pts),in10=Math.abs(st.pts[0][0])<1.05&&Math.abs(st.pts[0][1])<1.05;
  for(let d=.03;d<L;d+=.052)for(const side of [-1,1]){const p=along(st.pts,d/L),off=(st.main?4.6:3.3),x=p[0]*K-Math.sin(p[2])*off*side,z=p[1]*K+Math.cos(p[2])*off*side;
   if(Math.abs(x)>395||Math.abs(z)>395||!free(x,z))continue;if(rnd()<.14){tree(x,z);block(x,z);continue}
   const markaz=Math.hypot(x,z)<D.markaz*K, h=markaz?5+rnd()*9:1.5+rnd()*1.3, w=markaz?3.6:2.8+rnd()*.8, dp=markaz?3.4:2.4+rnd()*.6, r=-p[2], fade=in10?0:1;
   if(markaz){flats.push({x,y:h/2,z,r,sx:w,sy:h,sz:dp,c:[0xf2efe6,0xbfd4e6,0xe7c9a9,0xcfd8c0][rnd()*4|0]});cube(w*.5,.7,dp*.5,0x777f88,x,h+.35,z,scene,r)}
   else{walls.push({x,y:h/2,z,r,sx:w,sy:h,sz:dp,c:fade?0x8d9aa8:[0xf4ead5,0xe9d3b4,0xdfe6ea,0xf0c9ae,0xfdf6e8][rnd()*5|0]});
    roofs.push({x,y:h+.55,z,r:r+Math.PI/4,sx:w*.75,sy:1.1,sz:dp*.75,c:fade?0x55606e:[0xb5523b,0x8c3f31,0x5b6b7a,0xa9682f,0x7d4a3a][rnd()*5|0]});
    doors.push({x:x+Math.sin(p[2])*side*(dp/2+.02),y:.45,z:z-Math.cos(p[2])*side*(dp/2+.02),r,c:0x5a3a22})}
   block(x,z);if(rnd()<.35)tree(x+Math.cos(p[2])*1.6,z+Math.sin(p[2])*1.6,.6)}}
 const win=canvasTex(64,64,g=>{g.fillStyle="#fff";g.fillRect(0,0,64,64);g.fillStyle="#4a6f8f";for(let i=0;i<3;i++)for(let j=0;j<3;j++)g.fillRect(8+i*19,8+j*19,11,11)});
 const unit=new T3.BoxGeometry(1,1,1),top=new T3.MeshLambertMaterial(),side=new T3.MeshLambertMaterial({map:win});
 if(flats.length)instanced(unit,flats,[side,side,top,top,side,side]);
 if(walls.length){instanced(unit,walls,[side,side,top,top,side,side]);instanced(new T3.ConeGeometry(1,1,4),roofs);instanced(new T3.BoxGeometry(.55,.9,.12),doors)}
 for(let i=0;i<1400;i++){const x=(rnd()-.5)*760,z=(rnd()-.5)*760;if(free(x,z))tree(x,z,.7+rnd()*.6)}
 instanced(new T3.CylinderGeometry(.18,.25,1.2,6),trunks,mat(0x6b4a2f));instanced(new T3.SphereGeometry(1,8,6),leaves);
}
function makeTruck(){const g=new T3.Group(),b=(w,h,d,c,x,y,z)=>cube(w,h,d,c,x,y,z,g);
 b(6.6,.5,2.2,0x222831,0,1.1,0);b(2,2.1,2.5,0xf4f6f8,2.4,2.4,0);b(.12,.9,2.2,0x6ec6ff,3.45,2.8,0);b(1,.8,2.56,0x6ec6ff,2.7,2.8,0);
 b(4,2.4,2.8,0x17a673,-.9,2.6,0);b(4.1,.25,2.9,0x0f6e4d,-.9,3.9,0);for(let x=-2.4;x<1;x+=.8)b(.14,2.2,2.9,0x0f6e4d,x,2.6,0);
 b(.9,2,2.7,0x0f6e4d,-3.2,2.3,0);b(.3,.4,2.6,0x333a44,3.6,1.3,0);b(.12,.3,.4,0xfff3a0,3.77,1.6,.8);b(.12,.3,.4,0xfff3a0,3.77,1.6,-.8);b(.12,.3,.4,0xff3b4e,-3.68,1.6,.9);b(.12,.3,.4,0xff3b4e,-3.68,1.6,-.9);b(.5,.25,.9,0xffb000,2.4,3.6,0);
 for(const x of [2.5,-.9,-2.6])for(const z of [-1.3,1.3]){const w=new T3.Group();w.position.set(x,.8,z);const t=cyl(.8,.8,.55,0x111111,0,0,0,w,18);t.rotation.x=Math.PI/2;const h=cyl(.34,.34,.6,0xc9ced6,0,0,0,w,8);h.rotation.x=Math.PI/2;b(0,0,0,0,0,0,0);g.add(w);wheels.push(w)}
 g.scale.setScalar(1.15);g.userData.truck=true;return g}
function makeCar(c){const g=new T3.Group();cube(2.4,.7,1.3,c,0,.8,0,g);cube(1.2,.6,1.2,0xbfe3ff,-.2,1.4,0,g);for(const x of [-.75,.75])for(const z of [-.65,.65]){const w=cyl(.35,.35,.2,0x111111,x,.45,z,g,10);w.rotation.x=Math.PI/2}return g}

function base(){scene=new T3.Scene();scene.background=new T3.Color(0x9fc4dd);scene.fog=new T3.Fog(0x9fc4dd,600,1300);
 cam=new T3.PerspectiveCamera(42,innerWidth/innerHeight,1,3000);target=new T3.Vector3(0,0,0);
 ren=new T3.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});ren.setPixelRatio(Math.min(2,devicePixelRatio));ren.setSize(innerWidth,innerHeight);document.body.prepend(ren.domElement);
 scene.add(new T3.HemisphereLight(0xffffff,0x6b7d5a,.75));const sun=new T3.DirectionalLight(0xfff1d6,.6);sun.position.set(150,300,100);scene.add(sun);
 const gr=put(new T3.PlaneGeometry(1400,1400),0x7f9a6c,0,-.1,0);gr.rotation.x=-Math.PI/2;
 flatPoly([[-1.04,-1.04],[1.04,-1.04],[1.04,1.04],[-1.04,1.04]],0xa9bd8a,.02);
 const big=D.streets.filter(x=>x.main).map(x=>x.pts),small=D.streets.filter(x=>!x.main).map(x=>x.pts);
 ribbons(small,2.4,0xd8d3c4,.2);ribbons(big,4,0xd8d3c4,.22);ribbons(small,1.7,0x4a4f57,.26);ribbons(big,3,0x4a4f57,.3);ribbons(big,.18,0xf5d76e,.34);
 ribbon([[-1.04,-1.04],[1.04,-1.04],[1.04,1.04],[-1.04,1.04],[-1.04,-1.04]],.7,0x10b981,.6);
 town();
 const mz=D.markaz*K*.45;cyl(3,3,3,0xf7f3e8,mz,1.5,-mz);put(new T3.SphereGeometry(3.2,20,12,0,7,0,Math.PI/2),0x1f8f6a,mz,3,-mz);for(const d of [-4.5,4.5]){cyl(.45,.55,11,0xf7f3e8,mz+d,5.5,-mz);put(new T3.ConeGeometry(.8,2,10),0x1f8f6a,mz+d,12,-mz)}
 for(const l of D.labels)scene.add(label(l[0],l[1]*K,l[2]*K,l[3],l[4]));
 for(const [n,c,t] of [[D.depot,0x2563eb,"DEPOT"],[D.end,0x9333ea,"TRANSFER STATION"]]){const p=V3(N(n).p);cube(8,3.6,5,0xdfe4ea,p.x,1.8,p.z-6);cube(8.6,.5,5.6,c,p.x,3.85,p.z-6);for(const d of [-2.3,0,2.3])cube(1.6,2.2,.15,0x445063,p.x+d,1.1,p.z-3.45);if(n==D.end){cyl(.8,1,9,0x99a1ad,p.x+5.5,4.5,p.z-6)}scene.add(label(t,p.x,p.z-6,9,1,n==D.depot?"#1d4ed8":"#7e22ce"))}
 gRoute=new T3.Group();gJam=new T3.Group();gPts=new T3.Group();gCars=new T3.Group();truck=makeTruck();scene.add(gRoute,gJam,gPts,gCars,truck);
 $("hint").textContent=D.source+" · Drag: move · Right-drag or Ctrl-drag: rotate · Wheel: zoom";view();controls()}
function view(){cam.position.set(target.x+R*Math.cos(ph)*Math.sin(th),target.y+R*Math.sin(ph),target.z+R*Math.cos(ph)*Math.cos(th));cam.lookAt(target)}
function controls(){const c=ren.domElement;let d=null;c.oncontextmenu=e=>e.preventDefault();
 c.onpointerdown=e=>{d={x:e.clientX,y:e.clientY,sx:e.clientX,sy:e.clientY,rot:e.button==2||e.ctrlKey||e.shiftKey};c.setPointerCapture(e.pointerId)};
 c.onpointermove=e=>{if(!d){const ray=new T3.Raycaster();ray.setFromCamera({x:e.clientX/innerWidth*2-1,y:-e.clientY/innerHeight*2+1},cam);c.style.cursor=ray.intersectObject(truck,true).length?"pointer":"grab";return}
  const dx=e.clientX-d.x,dy=e.clientY-d.y;d.x=e.clientX;d.y=e.clientY;if(d.rot){th-=dx*.006;ph=Math.max(.18,Math.min(1.5,ph+dy*.005))}
  else{follow=false;const k=R/innerHeight*.9;target.x-=(dx*Math.cos(th)+dy*Math.sin(th))*k;target.z-=(-dx*Math.sin(th)+dy*Math.cos(th))*k;target.x=Math.max(-300,Math.min(300,target.x));target.z=Math.max(-300,Math.min(300,target.z))}view()};
 c.onpointerleave=()=>{if(!d)c.style.cursor="grab"};
 c.onpointerup=e=>{const click=d&&Math.hypot(e.clientX-d.sx,e.clientY-d.sy)<5;d=null;if(!click)return;
  const ray=new T3.Raycaster();ray.setFromCamera({x:e.clientX/innerWidth*2-1,y:-e.clientY/innerHeight*2+1},cam);
  for(const h of ray.intersectObjects([truck,gPts,gRoute],true)){let o=h.object;while(o){if(o.userData.truck)return go();if(o.userData.tip)return say(o.userData.tip);if(o.userData.i)return block(o.userData.i,$("mode").value);o=o.parent}}};
 c.onwheel=e=>{e.preventDefault();R=Math.max(35,Math.min(800,R*(e.deltaY>0?1.12:.89)));view()};
 addEventListener("resize",()=>{cam.aspect=innerWidth/innerHeight;cam.updateProjectionMatrix();ren.setSize(innerWidth,innerHeight)})}
const wipe=g=>{g.traverse(o=>{if(o.geometry)o.geometry.dispose()});while(g.children.length)g.remove(g.children[0])};
function draw(){wipe(gRoute);wipe(gJam);wipe(gPts);
 if(old)for(let i=1;i<old.length;i++)ribbon(edge(old[i-1],old[i]),.6,0xb9a7ff,.8,gRoute);
 for(let i=1;i<path.length;i++){const g=new T3.Group();g.userData.i=i;gRoute.add(g);ribbon(edge(path[i-1],path[i]),i<=pos?1:1.5,i<=pos?0x94a3b8:0x00f5d4,i<=pos?.9:1,g)}
 for(const e of jams){const q=edge(e[0],e[1]);ribbon(q,2.6,0xff8c00,.7,gJam);for(let f=.1;f<1;f+=Math.max(.06,.035/elen(q))){const p=along(q,f),c=makeCar([0xef4444,0xf59e0b,0xe5e7eb,0x3b82f6][(f*40|0)%4]);c.position.set(p[0]*K,.3,p[1]*K);c.rotation.y=-p[2];gJam.add(c)}}
 for(const e of blocked){const q=edge(e[0],e[1]);ribbon(q,2.6,0xff1f3d,.75,gJam);for(const f of [.4,.5,.6]){const p=along(q,f),b=new T3.Group();b.position.set(p[0]*K,0,p[1]*K);b.rotation.y=-p[2];cube(.4,1,4,0xffffff,0,1.6,0,b);for(const z of [-1.3,0,1.3])cube(.45,1,.6,0xff1f3d,0,1.6,z,b);for(const z of [-1.7,1.7])cube(.3,1.4,.3,0x333333,0,.7,z,b);gJam.add(b)}const m=along(q,.5);gJam.add(label("ROAD CLOSED",m[0]*K,m[1]*K,6,.8,"#b91c1c"))}
 const got_=got();for(const [id,b] of Object.entries(D.bins)){const k=stops.findIndex(x=>x[1]==id),c=got_.includes(id),p=V3(N(b.node).p),g=new T3.Group();g.userData.tip=`${id} at ${b.node}: ${b.waste} kg, ${b.sub_sector}${k<0?"":", stop "+(k+1)}${c?", collected":""}`;
  g.position.set(p.x+2.6,0,p.z+2.6);cyl(1.3,1,2.8,c?0x16a34a:0xe0701b,0,1.4,0,g);cyl(1.45,1.45,.35,c?0x0f6e35:0x8a3f0c,0,2.95,0,g);gPts.add(g);const l=label((c?"✓ ":"")+id,p.x+2.6,p.z+2.6,6.5,.55,c?"#15803d":"#b45309");l.userData.tip=g.userData.tip;gPts.add(l)}
 info()}

function info(){const g=got(),i=idx(),node=path[i]||D.depot,load=done()?0:g.reduce((s,b)=>s+D.bins[b].waste,0);
 const status=!path.length?"At depot":done()?"Complete":moving?"Moving":pos?"Paused":"Route ready";
 $("top").innerHTML=[["Bins",Object.keys(D.bins).length],["Intersections",Object.keys(D.nodes).length],["Total waste",D.waste+" kg"],["Capacity",D.cap+" kg"],["Truck load",load+" kg"],["Truck node",node],["Status",status]].map(x=>`<span>${x[0]} <b>${x[1]}</b></span>`).join("");
 const R=runs[sel];let h="";
 if(runs.length>1)h+=runs.map((r,k)=>`<button data-run="${k}" class="${k==sel?"on":""}">Show ${r.label}: ${r.distance.toFixed(2)} km</button>`).join("");
 if(R){const rows=[["Selected",R.label],["Execution type",R.execution_type||"Route execution"],["Planned (start order)",R.planned.toFixed(2)+" km"],["Optimized",R.optimized==null?"not used":R.optimized.toFixed(2)+" km"],["Improvement",R.optimized==null?"–":(R.planned>0?((R.planned-R.optimized)/R.planned*100).toFixed(2)+"%":"0.00%")],["Nodes expanded (13 legs)",R.expanded],["Calculation time",R.ms.toFixed(1)+" ms"],["Current / final route",km(path).toFixed(2)+" km"],["Driven",km(path.slice(0,i+1)).toFixed(2)+" km"],["Collected",g.length+" / "+stops.length],["Truck position",node],["Time left (simulated)",path.length&&!done()?mins(path.slice(i)).toFixed(1)+" min":"–"],["Traffic decision",decision],["Rerouted",note],["Capacity",D.waste<=D.cap?"PASS":"FAIL"],["All bins once",R.valid?"PASS":"FAIL"],["Ends at station",path.at(-1)==D.end?"PASS":"FAIL"],["Blocked road ahead",path.slice(i).some((n,j,a)=>j&&blocked.some(e=>key(...e)==key(a[j-1],n)))?"FAIL":"Avoided"]];
  h+="<table>"+rows.map(x=>`<tr><td>${x[0]}<td><b>${x[1]}</b>`).join("")+"</table><p>Sequence: "+[D.depot,...stops.map(x=>x[1]),D.end].join(" → ")+"</p>"}
 if(comparisonRuns.length)h+="<h4>All-combinations comparison ("+comparisonRuns.length+" unique runs)</h4><table><tr><td>Run<td>km<td>Nodes<td>ms"+comparisonRuns.map(r=>`<tr><td>${r.label}<td>${r.distance.toFixed(2)}<td>${r.expanded}<td>${r.ms.toFixed(1)}`).join("")+"</table><small>Unblocked network. Each pathfinder + route optimizer pair is recorded once. Shortest distance and fewest nodes can be different rows.</small>";
 $("rep").innerHTML=h}

function load(k){clearTimeout(timer);timer=0;jams=[];decision="No jam yet";auto=false;sel=k;const R=runs[k];path=R.path.slice();stops=R.stops;pos=0;moving=false;blocked=[];old=null;note="No";draw()}
function ask(o){if(pend)return;pend=Date.now();say("Calculating…");post("streamlit:setComponentValue",{value:{...o,id:pend},dataType:"json"})}
function go(){if(timer)return;if(!path.length)return say("Generate a route first.");if(done())return say("Journey complete. Reset to run again.");moving=!moving;info()}
function block(at,kind="reroute"){if(!path.length||done())return say("Needs an unfinished route.");if(pend||timer)return;
 const from=Math.ceil(pos-1e-9),i=at??Math.min(from+2,path.length-1);
 if(i<=from)return say("Pick a road the truck has not reached.");
 const e=[path[i-1],path[i]],have=stops.filter(s=>s[0]<=from).map(s=>s[1]);moving=false;auto=true;
 ask({op:kind,pf:runs[sel].pf,node:path[from],from,tail:path.slice(from),remaining:stops.map(s=>s[1]).filter(b=>!have.includes(b)),blocked:kind=="reroute"?[...blocked,e]:blocked,jams:kind=="jam"?[...jams,e]:jams,wait:+$("wait").value})}
function apply(a){if(a.error)return say(a.error);
 if(a.op=="plan"){runs=a.runs;load(0);say("Route ready. Click the truck to start.")}
 if(a.op=="all"){comparisonRuns=a.runs.slice();info();say("Comparison ready: "+comparisonRuns.length+" unique combinations.")}
 if(a.op=="reroute"||a.op=="jam"){const before=km(path),kept=stops.filter(s=>s[0]<=a.from);blocked=a.blocked;jams=a.jams;
  if(a.path){old=path.slice();path=path.slice(0,a.from+1).concat(a.path.slice(1));stops=kept.concat(a.stops.map(s=>[s[0]+a.from,s[1]]))}
  const d=km(path)-before,jam=a.op=="jam";
  if(jam){decision=`${a.choice}. ${Object.entries(a.times).map(x=>x[0]+" "+x[1]+" min").join(", ")}`}
  if(a.path)note=`Yes, ${d>=0?"+":""}${d.toFixed(2)} km, ${a.expanded} nodes`;
  draw();say((jam?"Heavy traffic. "+decision:"Road closed. New route found.")+"\nTruck stopped; it will continue on its own.");
  const wait=a.choice=="Wait";
  timer=setTimeout(()=>{timer=0;if(wait){jams=jams.slice(0,-1);draw()}moving=true;say(wait?"Jam cleared. Continuing.":a.path?"Following the new route.":"Driving slowly through traffic.");info()},wait?1000+400*+$("wait").value:2500)}}

addEventListener("message",e=>{if(e.data.type!="streamlit:render")return;const a=e.data.args;D=a.data;
 if(!ready){ready=true;for(const id of ["a1","a2"]){$(id).innerHTML=(id=="a2"?"<option value=''>None (run one)</option>":"")+[["Pathfinding",D.pf],["Route optimization",D.opt]].map(g=>`<optgroup label="${g[0]}">${g[1].map(x=>`<option>${x}</option>`).join("")}</optgroup>`).join("")}
  $("a1").value="A*";$("a2").value="Hill Climbing";base();draw()}
 if(a.reply&&a.reply.id==pend){pend=0;apply(a.reply)}});
document.addEventListener("click",e=>{const d=e.target.dataset;if(d.t){[0,1,2].forEach(i=>$("t"+i).hidden=i!=d.t);document.querySelectorAll("[data-t]").forEach(b=>b.className=b==e.target?"on":"")}
 if(d.run)load(+d.run);if(d.e)block(+d.e,$("mode").value);const t=e.target.closest("[data-tip]");if(t)say(t.dataset.tip)});
$("min").onclick=()=>$("p").classList.toggle("min");
$("gen").onclick=()=>ask({op:"plan",a1:$("a1").value,a2:$("a2").value});
$("all").onclick=()=>ask({op:"all"});$("go").onclick=go;$("block").onclick=()=>block();$("jamb").onclick=()=>block(null,"jam");
$("zin").onclick=()=>{R=Math.max(35,R*.75);view()};$("zout").onclick=()=>{R=Math.min(800,R*1.33);view()};$("follow").onclick=()=>{follow=!follow;if(follow){R=90;ph=.6}else{R=285;ph=.82;target.set(0,0,0)}view()};
$("reset").onclick=()=>{pend=0;if(runs.length)load(sel);say("Reset to depot.")};
$("traffic").onclick=()=>{traffic=!traffic;$("traffic").textContent=traffic?"Stop traffic":"Start traffic";wipe(gCars);
 cars=traffic?[...Array(40)].map((_,i)=>{const q=D.local[i*7%D.local.length].pts,m=makeCar([0xef4444,0xfacc15,0xf8fafc,0x3b82f6][i%4]);gCars.add(m);return{g:q,t:Math.random(),m}}):[];};
function tick(t){const dt=Math.min(.05,(t-last)/1000||0);last=t;
 if(D&&scene){if(moving&&traffic&&!auto&&!pend&&pos>1.5&&idx()<path.length-3)block(null,"jam");
  if(moving){const was=idx(),g=edge(path[was],path[was+1]);pos+=dt*(jammed(path[was],path[was+1])?.05:.16)/Math.max(.02,elen(g));if(idx()>was)pos=was+1;pos=Math.min(pos,path.length-1);if(done())moving=false;for(const w of wheels)w.rotation.z-=dt*8;if(idx()!=was){draw();if(done())say("Arrived at the transfer station.")}}
  const i=idx();let p;if(!path.length)p=[...N(D.depot).p,0];else if(done())p=along(edge(path[i-1],path[i]),1);else p=along(edge(path[i],path[i+1]),pos-i);
  truck.position.set(p[0]*K,.3,p[1]*K);if(path.length)truck.rotation.y=-p[2];
  if(follow){target.lerp(truck.position,.08);view()}
  for(const c of cars){c.t+=dt*.07/Math.max(.02,elen(c.g));if(c.t>=1){const o=D.streets.filter(q=>Math.hypot(q.pts[0][0]-c.g.at(-1)[0],q.pts[0][1]-c.g.at(-1)[1])<.03);const q=o.length?o[Math.random()*o.length|0].pts:c.g.slice().reverse();c.g=q;c.t=0}const a=along(c.g,c.t);c.m.position.set(a[0]*K,.3,a[1]*K);c.m.rotation.y=-a[2]}
  ren.render(scene,cam)}
 requestAnimationFrame(tick)}
requestAnimationFrame(tick);
post("streamlit:componentReady",{apiVersion:1});post("streamlit:setFrameHeight",{height:Math.max(540,screen.availHeight-150)});
</script>
<script>
// Sound effects: synthesised with Web Audio (no audio files). This block only watches the simulation state.
let ac,master,bus={},noise,soundOn=true,departed=false,arrived=false,heard=0,nextHorn=0,nextCar=0;
const LEVEL={drive:.32,idle:.09,traffic:.09};           // truck is far louder than background traffic
function audio(){if(!ac){ac=new (window.AudioContext||window.webkitAudioContext)();master=ac.createGain();master.gain.value=.9;
  const lim=ac.createDynamicsCompressor();master.connect(lim);lim.connect(ac.destination);
  noise=ac.createBuffer(1,ac.sampleRate*2,ac.sampleRate);const d=noise.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1;
  const gain=v=>{const g=ac.createGain();g.gain.value=v;return g};
  const filter=(type,f,q=1)=>{const x=ac.createBiquadFilter();x.type=type;x.frequency.value=f;x.Q.value=q;return x};
  const loop=()=>{const n=ac.createBufferSource();n.buffer=noise;n.loop=true;n.start();return n};
  const osc=(type,f)=>{const o=ac.createOscillator();o.type=type;o.frequency.value=f;o.start();return o};
  // Diesel engine: two low tones and rumble, chopped by a fast pulse for the "chug"
  bus.engine=gain(0);const chug=gain(.7),lfo=osc("square",13),depth=gain(.3);lfo.connect(depth);depth.connect(chug.gain);
  const low=filter("lowpass",520);bus.tone=[osc("sawtooth",48),osc("sawtooth",73)];bus.tone.forEach(o=>o.connect(low));low.connect(chug);
  const r=filter("bandpass",170,.8),rg=gain(1.6);loop().connect(r);r.connect(rg);rg.connect(chug);chug.connect(bus.engine);bus.engine.connect(master);bus.lfo=lfo;
  // City traffic: soft, slowly swelling road noise
  bus.traffic=gain(0);const t=filter("lowpass",900),sw=gain(1),s2=osc("sine",.17),sd=gain(.35);s2.connect(sd);sd.connect(sw.gain);loop().connect(t);t.connect(sw);sw.connect(bus.traffic);bus.traffic.connect(master)}
 if(ac.state=="suspended")ac.resume();return ac}
const env=(g,t,peak,len,attack=.02)=>{g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(peak,t+attack);g.gain.setValueAtTime(peak,t+Math.max(attack,len*.7));g.gain.exponentialRampToValueAtTime(.0001,t+len)};
function tone(type,f,when,len,vol,to){const t=ac.currentTime+when,o=ac.createOscillator(),g=ac.createGain();o.type=type;o.frequency.setValueAtTime(f,t);if(to)o.frequency.linearRampToValueAtTime(to,t+len);env(g,t,vol,len);o.connect(g);g.connect(master);o.start(t);o.stop(t+len+.05)}
function hiss(type,f,when,len,vol,to){const t=ac.currentTime+when,n=ac.createBufferSource(),x=ac.createBiquadFilter(),g=ac.createGain();n.buffer=noise;n.loop=true;x.type=type;x.frequency.setValueAtTime(f,t);if(to)x.frequency.linearRampToValueAtTime(to,t+len);env(g,t,vol,len,.01);n.connect(x);x.connect(g);g.connect(master);n.start(t);n.stop(t+len+.05)}
const horn=(when,f,len,vol)=>{tone("square",f,when,len,vol*.5);tone("sawtooth",f*1.26,when,len,vol*.5)};
const sfx={
 depart(){for(let i=0;i<4;i++)hiss("lowpass",300,i*.14,.11,.5);tone("sawtooth",40,.55,.9,.25,95);horn(1.1,277,.22,.22);horn(1.42,277,.35,.22)},
 collect(){tone("sawtooth",180,0,.55,.1,420);for(const w of [.55,.68]){hiss("bandpass",1900,w,.12,.7);tone("triangle",150,w,.16,.45,90)}for(let i=0;i<7;i++)hiss("highpass",2500,.8+i*.055+Math.random()*.03,.06,.2);tone("sawtooth",420,1.2,.4,.08,180)},
 arrive(){hiss("highpass",3000,0,.9,.35,6000);tone("sawtooth",90,.7,1.1,.12,160);for(let i=0;i<16;i++)hiss("bandpass",500+Math.random()*1500,1.4+i*.08,.11,.4);[523,659,784].forEach((f,i)=>tone("sine",f,2.9+i*.16,.5,.25))}};
addEventListener("pointerdown",()=>audio(),true);         // browsers only allow sound after a click
document.getElementById("snd").onclick=e=>{soundOn=!soundOn;audio();master.gain.value=soundOn?.9:0;e.target.textContent=soundOn?"Sound: on":"Sound: off"};
setInterval(()=>{if(!ac||!D)return;const now=ac.currentTime;
 if(pos==0&&!moving){departed=arrived=false;heard=0}
 const n=got().length,finished=!!done(),waiting=!!timer||(pos>0&&!finished);
 if(moving&&!departed){departed=true;if(pos<.5)sfx.depart()}
 if(n>heard){if(departed)sfx.collect();heard=n}
 if(finished&&!arrived){arrived=true;if(departed)sfx.arrive()}
 bus.engine.gain.setTargetAtTime(moving?LEVEL.drive:waiting?LEVEL.idle:0,now,.15);
 bus.tone[0].frequency.setTargetAtTime(moving?62:44,now,.4);bus.tone[1].frequency.setTargetAtTime(moving?93:66,now,.4);bus.lfo.frequency.setTargetAtTime(moving?17:10,now,.4);
 bus.traffic.gain.setTargetAtTime(traffic?LEVEL.traffic:0,now,.3);
 if(traffic&&now>nextCar){nextCar=now+2+Math.random()*3;hiss("bandpass",350,0,1.6,.03,900)}
 if(jams.length&&!finished&&now>nextHorn){const near=timer||(path.length&&jammed(path[idx()],path[idx()+1]));
   const f=[311,370,415,466][Math.random()*4|0],v=near?.2:.06;horn(0,f,.18+Math.random()*.3,v);if(Math.random()<.6)horn(.3,f,.14,v);nextHorn=now+(near?.35:1.6)+Math.random()*.8}
},80);
</script>"""


@st.cache_resource
def setup():
    folder = tempfile.mkdtemp()
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(HTML)
    return folder, threading.Lock()


def made_up_streets():
    """Hand-designed irregular F-10 style streets (km, centre = Markaz, y grows southwards)."""
    rnd = random.Random(10)
    j = lambda v, a=.035: v + rnd.uniform(-a, a)
    lines = []
    add = lambda main, pts: lines.append((main, pts))
    for v in (-1.0, 1.0):  # boundary avenues, continuing into neighbouring sectors
        add(True, [(x, v + .015 * math.sin(3 * x)) for x in [i / 4 for i in range(-16, 17)]])
        add(True, [(v + .015 * math.sin(3 * y), y) for y in [i / 4 for i in range(-16, 17)]])
    ring = [(.3 * math.cos(a * math.pi / 6) * rnd.uniform(.9, 1.12), .25 * math.sin(a * math.pi / 6) * rnd.uniform(.9, 1.15)) for a in range(12)]
    add(True, ring + ring[:1])
    add(True, [(-.04, -1.06), (j(.02), -.72), (j(-.06), -.45), (0, -.2)])
    add(True, [(.05, .2), (j(.1), .5), (j(-.02), .76), (.03, 1.06)])
    add(True, [(-1.06, .06), (-.74, j(-.03)), (-.5, j(.08)), (-.25, 0)])
    add(True, [(.25, -.02), (.52, j(-.09)), (.77, j(.03)), (1.06, -.05)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = lambda x, y: (sx * j(x), sy * j(y))
            loop = [p(.25, .32), p(.52, .24), p(.78, .34), p(.82, .62), p(.66, .82), p(.38, .76), p(.2, .57)]
            add(False, loop + loop[:1])
            add(False, [(loop[1][0], loop[1][1]), p(.56, .02)])
            add(False, [loop[2], p(.93, .24), (sx * 1.04, sy * j(.2))])
            add(False, [loop[4], p(.7, .93), (sx * j(.72), sy * 1.04)])
            add(False, [loop[6], p(.1, .52), (sx * -.02, sy * j(.47))])
            add(False, [loop[5], p(.3, .9), (sx * j(.27), sy * 1.04)])
            add(False, [loop[0], p(.13, .16)])
            add(False, [loop[0], p(.45, .48), p(.6, .5), loop[3]])
            add(False, [p(.45, .48), p(.36, .62)])                       # dead ends
            for k, (dx, dy) in ((1, (.06, -.12)), (2, (.12, -.09)), (3, (.13, .05)), (4, (.11, .11)), (5, (-.05, .13)), (6, (-.13, .03))):
                x, y = abs(loop[k][0]), abs(loop[k][1])
                add(False, [loop[k], p(x + dx * .6, y + dy * .6), p(x + dx, y + dy * 1.2)])
    for gx in (-2, 0, 2):                                                # surrounding sectors
        for gy in (-2, 0, 2):
            if gx or gy:
                for _ in range(9):
                    x, y = gx + rnd.uniform(-.8, .8), gy + rnd.uniform(-.8, .8)
                    a, l = rnd.choice((0, 1.57)) + rnd.uniform(-.35, .35), rnd.uniform(.25, .75)
                    add(False, [(x, y), (j(x + l / 2 * math.cos(a)), j(y + l / 2 * math.sin(a))), (x + l * math.cos(a), y + l * math.sin(a))])
    return lines


def split_crossings(lines):
    """Create a junction wherever two drawn streets cross."""
    segs = [(a, b, main) for main, pts in lines for a, b in zip(pts, pts[1:])]
    cuts = [[(0, a), (1, b)] for a, b, _ in segs]
    for i, (a, b, _) in enumerate(segs):
        for k in range(i + 1, len(segs)):
            c, d, _ = segs[k]
            rx, ry, sx, sy = b[0] - a[0], b[1] - a[1], d[0] - c[0], d[1] - c[1]
            den = rx * sy - ry * sx
            if abs(den) < 1e-9:
                continue
            t = ((c[0] - a[0]) * sy - (c[1] - a[1]) * sx) / den
            u = ((c[0] - a[0]) * ry - (c[1] - a[1]) * rx) / den
            if -1e-6 <= t <= 1 + 1e-6 and -1e-6 <= u <= 1 + 1e-6:
                p = (a[0] + t * rx, a[1] + t * ry)
                cuts[i].append((t, p))
                cuts[k].append((u, p))
    out = []
    for (a, b, main), c in zip(segs, cuts):
        pts = [(round(p[0], 3), round(p[1], 3)) for _, p in sorted(c)]
        out += [(main, [p, q]) for p, q in zip(pts, pts[1:]) if p != q]
    return out


def read_osm(file):
    """Use an OpenStreetMap export only as a reference: we build our own editable network from it."""
    root = ET.parse(file).getroot()
    pos = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.iter("node")}
    centre = (33.6953, 73.0117)  # approximate F-10 Markaz; a named node in the file replaces it
    for n in root.iter("node"):
        if any(t.get("k") == "name" and "F-10 Markaz" in t.get("v") for t in n.iter("tag")):
            centre = pos[n.get("id")]
    km = lambda i: ((pos[i][1] - centre[1]) * 111.32 * math.cos(math.radians(centre[0])), (centre[0] - pos[i][0]) * 110.57)
    ways = [({t.get("k"): t.get("v") for t in w.iter("tag")}, [km(n.get("ref")) for n in w.iter("nd") if n.get("ref") in pos])
            for w in root.iter("way")]
    skip = ("footway", "path", "steps", "cycleway", "pedestrian", "track", "corridor", "proposed", "construction")
    roads = [(t["highway"].split("_")[0] in ("trunk", "primary", "secondary", "tertiary"), p)
             for t, p in ways if t.get("highway") and t["highway"] not in skip and len(p) > 1]
    sin = cos = 0  # find the tilt of the Islamabad street grid and straighten it
    for _, p in roads:
        for a, b in zip(p, p[1:]):
            d, ang = math.dist(a, b), math.atan2(b[1] - a[1], b[0] - a[0])
            sin, cos = sin + d * math.sin(4 * ang), cos + d * math.cos(4 * ang)
    tilt = -math.atan2(sin, cos) / 4
    turn = lambda p: [(round(x * math.cos(tilt) - y * math.sin(tilt), 3), round(x * math.sin(tilt) + y * math.cos(tilt), 3)) for x, y in p]
    lines = [(m, turn(p)) for m, p in roads]
    buildings = [turn(p) for t, p in ways if "building" in t and len(p) > 3]
    parks = [turn(p) for t, p in ways if t.get("leisure") in ("park", "garden") and len(p) > 3]
    return lines, buildings[:4000], parks


@st.cache_resource
def build_city(routing_points=36):
    """Turn the streets into the graph that the unchanged search algorithms use."""
    file = next((f for f in ("f10.osm", "map.osm") if os.path.exists(f)), None)
    if file:
        lines, buildings, parks = read_osm(file)
        segs = [(m, [a, b]) for m, p in lines for a, b in zip(p, p[1:]) if a != b]
        source = "Built from an OpenStreetMap export (© OpenStreetMap contributors)"
    else:
        segs, buildings = split_crossings(made_up_streets()), []
        parks = [[(x * a, y * b) for a, b in ((.56, .1), (.9, .12), (.92, .19), (.6, .2))] for x, y in ((-1, -1), (1, 1))]
        parks += [[(x * a, y * b) for a, b in ((.86, .68), (.95, .68), (.95, .93), (.78, .95))] for x, y in ((1, -1), (-1, 1))]
        source = "Simulated F-10 style street layout"
    adj = {}
    for main, (a, b) in segs:
        if all(abs(v) <= 1.06 for v in a + b):
            adj.setdefault(a, {})[b] = adj.setdefault(b, {})[a] = (math.dist(a, b), main)
    groups, seen = [], set()
    for start in adj:
        if start in seen:
            continue
        group, todo = [], [start]
        seen.add(start)
        while todo:
            u = todo.pop()
            group.append(u)
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    todo.append(v)
        groups.append(group)
    junctions = [n for n in max(groups, key=len) if len(adj[n]) >= 3]
    if len(junctions) < 20:
        raise ValueError("The map file has too few F-10 roads. Export a larger area around F-10 Markaz.")
    seeds = [min(junctions, key=lambda n: math.dist(n, c)) for c in ((-.95, -.95), (.95, .95))]
    while len(seeds) < min(routing_points, len(junctions)):
        seeds.append(max(junctions, key=lambda n: min(math.dist(n, s) for s in seeds)))
    # Each routing road is the shortest real street path between neighbouring junction areas
    best = {s: (0, s, None) for s in seeds}
    queue = [(0, s) for s in seeds]
    while queue:
        d, u = heapq.heappop(queue)
        if d > best[u][0]:
            continue
        for v, (length, _) in adj[u].items():
            if v not in best or d + length < best[v][0]:
                best[v] = (d + length, best[u][1], u)
                heapq.heappush(queue, (d + length, v))

    def trail(n):
        out = [n]
        while best[out[-1]][2] is not None:
            out.append(best[out[-1]][2])
        return out

    links = {}
    for u in best:
        for v, (length, _) in adj[u].items():
            a, b = best[u][1], best[v][1]
            total = best[u][0] + length + best[v][0]
            if a != b and a < b and total < links.get((a, b), (9e9,))[0]:
                links[a, b] = (total, trail(u)[::-1] + trail(v))
    names = {s: f"J{i:02d}" for i, s in enumerate(seeds)}
    B.NODES.clear()
    for s, n in names.items():
        B.NODES[n] = dict(x=s[0], y=s[1], p=s, sub_sector=f"F-10/{1 + (s[0] > 0) + 2 * (s[1] > 0)}")
    geo, parts, roads = {}, {}, []
    for i, ((a, b), (length, pts)) in enumerate(links.items()):
        u, v = names[a], names[b]
        main = sum(adj[p][q][0] for p, q in zip(pts, pts[1:]) if adj[p][q][1]) > length / 2
        roads.append({"id": f"R{i:02d}", "from": u, "to": v, "distance": round(length + .0005, 4),
                      "road_type": "main" if main else "secondary"})
        geo[f"{u}-{v}"] = pts
        parts[frozenset((u, v))] = {frozenset(x) for x in zip(pts, pts[1:])}
    B.ROADS[:] = roads
    B.GRAPH = B.build_graph()
    # Bins: three well spread junctions in each sub-sector; waste amounts stay as in the notebook
    ends = [names[seeds[0]], names[seeds[1]]]
    chosen = []
    for bin_id, info in B.COLLECTION_BINS.items():
        options = [n for n, d in B.NODES.items() if n not in ends + chosen and d["sub_sector"] == info["sub_sector"]]
        options = options or [n for n in B.NODES if n not in ends + chosen]
        taken = [B.NODES[n]["p"] for n in ends + chosen]
        info["node"] = max(options, key=lambda n: min(math.dist(B.NODES[n]["p"], t) for t in taken))
        chosen.append(info["node"])
    B.DEPOT["node"] = B.COLLECTION_RUN["start_node"] = ends[0]
    B.TRANSFER_STATION["node"] = B.COLLECTION_RUN["end_node"] = ends[1]
    # Only change to the backend: the straight-line heuristic now reads the new coordinates
    straight = lambda a, b: math.dist(B.NODES[a]["p"], B.NODES[b]["p"])
    B.calculate_heuristic = B.AStar_heuristic = straight
    B.ROAD_COST_CACHE.clear()
    share = {"-".join(sorted(k)): ["-".join(sorted(o)) for o, p in parts.items() if p & v] for k, v in parts.items()}
    merged = {}
    for main, p in split_crossings_skip(segs):
        merged.setdefault(main, []).append(p)
    streets = [dict(main=m, pts=c) for m, chains in merged.items() for c in chains]
    labels = [["F-10 MARKAZ", 0, 0, 18, 1.2], ["F-10/1", -.55, -.55, 14, 1.1], ["F-10/2", .55, -.55, 14, 1.1], ["F-10/3", -.55, .55, 14, 1.1],
              ["F-10/4", .55, .55, 14, 1.1], ["E-10", 0, -2, 14, 1], ["G-10", 0, 2, 14, 1], ["F-11", -2, 0, 14, 1], ["F-9 Park", 2, 0, 14, 1]]
    if not file:
        parks.append([(1.12, -.9), (2.9, -.9), (2.9, .9), (1.12, .9)])
        streets = [s for s in streets if not (s["pts"][0][0] > 1.1 and abs(s["pts"][0][1]) < .9)]
    return dict(geo=geo, share=share, streets=streets, buildings=buildings, parks=parks, labels=labels, source=source, markaz=.36)


def split_crossings_skip(segs):
    """Join consecutive short segments into longer street lines so the browser draws fewer pieces."""
    out = []
    for main, (a, b) in segs:
        if any(abs(v) > 4 for v in a + b):
            continue
        if out and out[-1][0] == main and out[-1][1][-1] == a:
            out[-1][1].append(b)
        else:
            out.append((main, [a, b]))
    return out


HEAVY = 6  # simulated assumption: a jammed road takes 6 times as long


def legs(nodes, bins, pathfinder):
    """Join backend road paths; record where each bin is collected."""
    path, stops, expanded = [nodes[0]], [], 0
    for i, (a, b) in enumerate(zip(nodes, nodes[1:])):
        r = B.get_road_cost(a, b, pathfinder)
        if r["path"] is None:
            raise ValueError("That road cannot be blocked: no alternative path.")
        path += r["path"][1:]
        expanded += r["nodes_expanded"]
        if i < len(bins):
            stops.append([len(path) - 1, bins[i]])
    return path, stops, expanded


def run(pathfinder, optimizer):
    """Run one configuration and return metrics tied to that exact execution."""
    B.ROAD_COST_CACHE.clear()
    started = time.perf_counter()

    selected_algorithms = [x for x in (pathfinder, optimizer) if x]
    result = B.execute_algorithm_selection(*selected_algorithms)

    # An optimizer selected alone uses A* internally, but A* was not selected.
    effective_pathfinder = pathfinder or result.get("supporting_pathfinder") or "A*"
    optimizer_result = result["results"].get(optimizer) if optimizer else None

    if optimizer_result:
        order = optimizer_result.get(
            "optimized_route",
            optimizer_result.get("visit_order")
        )
    else:
        order = B.get_all_bin_ids()

    if order is None:
        raise ValueError("The selected algorithm did not return a collection-bin order.")

    nodes = (
        [B.DEPOT["node"]]
        + [B.get_collection_bin_node(bin_id) for bin_id in order]
        + [B.TRANSFER_STATION["node"]]
    )
    route_path, stops, expanded = legs(nodes, order, effective_pathfinder)
    distance = B.calculate_path_distance(route_path, B.GRAPH)

    planned = distance
    optimized = None
    if optimizer_result:
        route_result = optimizer_result.get("route_result", {})
        reported_distance = (
            optimizer_result.get("optimized_distance")
            if optimizer == "Hill Climbing"
            else route_result.get("total_distance")
        )
        if reported_distance is not None and not math.isclose(
            distance, reported_distance, rel_tol=1e-7, abs_tol=1e-6
        ):
            raise ValueError(
                f"Route distance mismatch for {optimizer}: "
                f"reconstructed={distance:.8f} km, "
                f"algorithm_reported={reported_distance:.8f} km."
            )

        if optimizer == "Hill Climbing":
            planned = optimizer_result["initial_distance"]
            optimized = distance

    elapsed_ms = (time.perf_counter() - started) * 1000
    validation = B.validate_collection_route(order)
    if not validation["route_valid"]:
        raise ValueError("The generated collection route failed route validation.")

    if pathfinder and optimizer:
        label = f"{pathfinder} + {optimizer}"
        execution_type = "Integrated pathfinder + route optimizer"
    elif optimizer:
        label = f"{optimizer} (A* supporting pathfinder)"
        execution_type = "Single route optimizer; A* used internally as support"
    else:
        label = f"{pathfinder} (fixed bin order)"
        execution_type = "Single pathfinding algorithm; fixed bin visit order"

    comparison_id = (
        f"{pathfinder}::{optimizer}" if pathfinder and optimizer else None
    )

    return dict(
        label=label,
        pf=effective_pathfinder,
        optimizer=optimizer,
        selected_pathfinder=pathfinder,
        selected_algorithms=selected_algorithms,
        supporting_pathfinder=(
            effective_pathfinder if optimizer and not pathfinder else None
        ),
        execution_type=execution_type,
        comparison_id=comparison_id,
        path=route_path,
        stops=stops,
        expanded=expanded,
        ms=elapsed_ms,
        distance=distance,
        planned=planned,
        optimized=optimized,
        valid=validation["route_valid"]
    )


def handle(q):
    if not B.validate_truck_capacity()["is_valid"]:
        raise ValueError("Total waste exceeds truck capacity.")

    if q["op"] == "all":
        # Create the twelve expected pairs once, keyed by their identities.
        unique_results = {}
        for pathfinder in B.PATHFINDING_ALGORITHMS:
            for optimizer in B.ROUTE_ORDERING_ALGORITHMS:
                comparison_id = f"{pathfinder}::{optimizer}"
                if comparison_id in unique_results:
                    continue
                record = run(pathfinder, optimizer)
                record["comparison_id"] = comparison_id
                record["execution_type"] = "All-combinations comparison"
                unique_results[comparison_id] = record

        expected_ids = {
            f"{pathfinder}::{optimizer}"
            for pathfinder in B.PATHFINDING_ALGORITHMS
            for optimizer in B.ROUTE_ORDERING_ALGORITHMS
        }
        if set(unique_results) != expected_ids or len(unique_results) != 12:
            raise RuntimeError(
                "The algorithm comparison did not produce exactly 12 unique combinations."
            )

        return dict(runs=list(unique_results.values()))

    if q["op"] == "plan":
        first, second = q["a1"], q["a2"] or None
        if first == second:
            raise ValueError("Select two different algorithms.")

        selected = [algorithm for algorithm in (first, second) if algorithm]
        pathfinders = [
            algorithm for algorithm in selected
            if algorithm in B.PATHFINDING_ALGORITHMS
        ]
        optimizers = [
            algorithm for algorithm in selected
            if algorithm in B.ROUTE_ORDERING_ALGORITHMS
        ]

        # One pathfinder + one optimizer is an integrated execution.
        if pathfinders and optimizers:
            record = run(pathfinders[0], optimizers[0])
            record["selected_algorithms"] = selected
            return dict(runs=[record])

        # Same-category selections are independent executions.
        records = []
        for pathfinder in pathfinders:
            record = run(pathfinder, None)
            record["selected_algorithms"] = selected
            if len(selected) > 1:
                record["execution_type"] = "Independent pathfinding comparison"
            records.append(record)

        for optimizer in optimizers:
            record = run(None, optimizer)
            record["selected_algorithms"] = selected
            if len(selected) > 1:
                record["execution_type"] = "Independent route-optimizer comparison"
            records.append(record)

        return dict(runs=records)

    # Reroute or jam: use the unchanged algorithms on an adjusted graph copy.
    spread = lambda edges: {frozenset(o.split("-")) for e in edges for o in CITY["share"]["-".join(sorted(e))]}
    jams = spread(q["jams"])
    closed = spread(q["blocked"])

    def minutes(path):
        total = 0
        for a, b in zip(path, path[1:]):
            c = next(c for c in B.GRAPH[a] if c["node"] == b)
            total += c["travel_time"] * (HEAVY if frozenset((a, b)) in jams else 1)
        return total

    def detour(hidden):
        original = B.GRAPH
        fastest = max(B.ROAD_SPEEDS.values())
        try:
            # Cost = travel time expressed as km at the fastest speed.
            B.GRAPH = {
                n: [
                    dict(
                        c,
                        distance=c["travel_time"]
                        * (HEAVY if frozenset((n, c["node"])) in jams else 1)
                        * fastest / 60
                    )
                    for c in cs if frozenset((n, c["node"])) not in hidden
                ]
                for n, cs in original.items()
            }
            B.ROAD_COST_CACHE.clear()
            nodes = (
                [q["node"]]
                + [B.get_collection_bin_node(bin_id) for bin_id in q["remaining"]]
                + [B.TRANSFER_STATION["node"]]
            )
            return legs(nodes, q["remaining"], q["pf"])
        finally:
            B.GRAPH = original
            B.ROAD_COST_CACHE.clear()

    out = {key: q[key] for key in ("from", "blocked", "jams")}
    if q["op"] == "reroute":
        route_path, route_stops, expanded = detour(closed)
        return dict(out, path=route_path, stops=route_stops, expanded=expanded)

    new = spread(q["jams"][-1:])
    through = minutes(q["tail"])
    current_jams = jams
    jams = current_jams - new
    times = {"Wait": q["wait"] + minutes(q["tail"])}
    jams = current_jams
    times["Drive through"] = through
    plan = None
    try:
        plan = detour(closed | new)
        times["Detour"] = minutes(plan[0])
    except ValueError:
        pass  # No alternative road exists.

    choice = min(times, key=times.get)
    out.update(choice=choice, times={key: round(value, 1) for key, value in times.items()})
    if choice == "Detour":
        out.update(path=plan[0], stops=plan[1], expanded=plan[2])
    return out


st.markdown("<style>.stApp{background:#081426}header,footer{display:none!important}.block-container{padding:0!important;max-width:100%!important}</style>",
            unsafe_allow_html=True)
folder, lock = setup()
CITY = build_city()
local = [s for s in CITY["streets"] if all(abs(v) <= 1.05 for p in s["pts"] for v in p)]
data = dict(CITY, local=local, nodes=B.NODES, roads=B.ROADS, bins=B.COLLECTION_BINS,
            depot=B.DEPOT["node"], end=B.TRANSFER_STATION["node"], cap=B.TRUCK["capacity_kg"],
            waste=B.calculate_total_waste(), pf=B.PATHFINDING_ALGORITHMS, opt=B.ROUTE_ORDERING_ALGORITHMS,
            factor=HEAVY, min={"-".join(sorted((r["from"], r["to"]))): B.road_travel_time_minutes(r) for r in B.ROADS},
            dist={"-".join(sorted((r["from"], r["to"]))): r["distance"] for r in B.ROADS})
view = components.declare_component("wastebin_map", path=folder)
request = view(data=data, reply=st.session_state.get("reply"), key="map", default=None)
if request and request["id"] != st.session_state.get("seen"):
    st.session_state.seen = request["id"]
    try:
        with lock:
            answer = handle(request)
    except Exception as error:
        answer = dict(error=str(error))
    st.session_state.reply = dict(answer, id=request["id"], op=request["op"])
    st.rerun()