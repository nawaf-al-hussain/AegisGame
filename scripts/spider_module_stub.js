function y3({rig:g}){
/* STUB MODULE (probe build): same API and counter-rotation logic as the v4
   module, but the model is a simple box - no glTF fetch/parse. Used only by
   headless memory-constrained probes; the shipped build uses the real one. */
let A=new _B;A.name="SpiderMan",A.visible=!1,g.root.add(A);
let B={ready:!1,failed:!1,want:!1,loading:!1,cutscene:!1,mixer:null,actions:new Map,current:null,base:"idle",model:null,hands:[null,null],hide:[],shots:[],splats:[],ov:null,ovT:0,ovTs:1,line:null,dot:null};
function P(){if(!B.ready||B.failed)return;let h=B.want&&!B.cutscene;for(let R of B.hide)R.visible=!h;A.visible=h}
function w(){let box=new wB(new _g(.5,1.84,.34),new SB({color:15158332}));
 box.position.y=.92,A.add(box),B.ready=!0;
 g.root.traverse(Z=>{if(!(!Z.isMesh||Z.material?.isShaderMaterial)){for(let m=Z.parent;m;m=m.parent)if(m===A)return;B.hide.push(Z)}}),P()}
function I(){return null}
function M(h){return null}
let z=0,shotN=0;
function q(){g.root.traverse(h=>{if(!(!h.isMesh||h.material?.isShaderMaterial||h.userData.__spHidden)){for(let R=h.parent;R;R=R.parent)if(R===A)return;h.userData.__spHidden=!0,h.visible=!1,B.hide.push(h)}})}
function l(h,R=0){
 if(!B.ready)w();
 if(!B.want)return;
 let N=h!=null&&h.assembly!=null&&h.assembly>=0;
 if(N!==B.cutscene&&(B.cutscene=N,P()),!B.cutscene&&(z=z+1&15)===0&&q(),B.cutscene||h&&h.statue)return;
 {let _w=h&&h.web||null,_y=_w&&_w.yaw!=null?_w.yaw:h&&h.yaw,_m=_w&&_w.myaw!=null?_w.myaw:h&&h.myaw;
  if(_y!=null&&_m!=null){let U=_m-_y;A.rotation.y=Math.atan2(Math.sin(U),Math.cos(U))}}
 let U=h&&h.web||null;
 if(U){if(U.ropeOn){}if(U.shotEvt&&U.shotEvt.length)shotN+=U.shotEvt.length}}
function L(h){if(B.want=!!h,P(),!B.ready)w();P()}
return typeof globalThis<"u"&&(globalThis.__spidey={dump(){let h=globalThis.__SPD?globalThis.__SPD():null;
  return{ready:B.ready,failed:B.failed,cutscene:B.cutscene,want:B.want,clip:null,clipTime:0,base:B.base,ov:B.ov,ovT:+B.ovT.toFixed(2),rotY:+(A.rotation.y.toFixed(3)),shots:shotN,
   mode:h?h.mode:"-",spider:h,swing:h?{on:h.swing,rope:+h.rope.toFixed(1)}:null,zip:h?h.zip:null,wall:h?h.wall:null}},setClip(h){}}),{set:L,update:l,webShot(){},captureRest(){},get ready(){return B.ready}}}
