function y3({rig:g}){
let A=new _B;A.name="SpiderMan",A.visible=!1,g.root.add(A);
let B={ready:!1,failed:!1,want:!1,loading:!1,cutscene:!1,mixer:null,actions:new Map,current:null,base:"idle",model:null,hands:[null,null],hide:[],shots:[],splats:[],ov:null,ovT:0,ovTs:1,swingAnchor:new AI,line:null,dot:null};
// TASM2 clip map: every gameplay state drives a genuine Gameloft clip
var CL={idle:"idle",walk:"walk",run:"run",runStop:"run_stop",
 jump:"jump_from_run_start",jumpIdle:"jump_from_idle",fall:"swing_parachute",dive:"swing_dive",
 landS:"parkour_land_small",landB:"parkour_land_big",roll:"swing_dive_to_ground_roll",
 swFirst:"swing_first_start",swStart:"swing_start_basic",swStartG:"swing_start_ground_front_righthand_new",
 swStartL:"swing_start_left_lefthand",swStartR:"swing_start_right_righthand",
 swUp:"swing_basic_new_up",swLoop:"swing_basic_new",swDown:"swing_basic_new_down",swHead:"swing_basic_headup",
 swMoveDown:"swing_movedown",
 ovAirJump:"swing_air_jump",ovQuit:"swing_quit",ovQuitFL:"swing_quit_flip_left_to_dive",ovQuitFR:"swing_quit_flip_right_to_dive",
 ovOut1:"swing_out_headdown1",ovOut2:"swing_out_headdown2",ovOut3:"swing_out_headdown3",ovOut4:"swing_out_headdown4",
 zipCast:"ground_idle_to_grapple_launch_short",zipCastL2:"ground_idle_to_grapple_launch_long",
 zipCastL:"ground_idle_to_grapple_launch_left",zipCastR:"ground_idle_to_grapple_launch_right",
 zipCast2:"ground_idle_to_grapple_launch_twohands",
 zipFly:"grapple_flying_idle_loop",zipLand:"grapple_roll",
 turnL:"turnback_left",turnR:"turnback_right",
 shoot:"far_attack",c1:"ground_fight_basic_attack_c1",c2:"ground_fight_basic_attack_c2",c3:"ground_fight_basic_attack_c3",
 c4:"ground_fight_basic_attack_c4",c5:"ground_fight_basic_attack_c5",c6:"ground_fight_basic_attack_c6",c7:"ground_fight_basic_attack_c7",
 hurt:"hurt",sign:"signature",
 // v4: wall system
 wallIdle:"wall_idle",wallWalk:"wall_walk",wallRun:"wall_run",wallRoof:"wall_walk_to_roof",
 wJump:"onwall_idle_jump",wOut:"jumptowall_out",toWall:"parkour_towall",
 wLeave:"wall_leave_hold",wLeaveT:"wall_leave_tap",wGround:"wall_move_to_ground",
 // v4: catapult launch
 catReady:"spiderman_catapult_ready_loop",catShoot:"spiderman_catapult_shoot_in_air",catAir:"spiderman_catapult_shoot_in_air_to_jump_from_idle_high",
 // v4: parkour vaults / hurdles
 vault:"run_parkour_twohands",hurdleL:"run_hurdle_left",hurdleR:"run_hurdle_right",hop:"jump_over_obstacle1",
 // v4: extended combat
 dodgeF:"ground_fight_dodge_front",dodgeB:"ground_fight_dodge_back",dodgeL:"ground_fight_dodge_left",dodgeR:"ground_fight_dodge_right",
 ctrF:"ground_fight_counter_direct",ctrB:"ground_fight_counter_back_new",ctrL:"ground_fight_counter_left",ctrR:"ground_fight_counter_right",
 fin1:"ground_fight_finishmove01_a1",ult:"ground_fight_special_skill_attack_ultimate1_g7"};
var LOOP=new Set(["idle","walk","run","swUp","swLoop","swDown","swHead","swMoveDown","dive","fall","zipFly",
 "wallIdle","wallWalk","wallRun","catReady"]);
function D(){let h=performance.now(),R=N=>console.log("[spiderman] +"+(performance.now()-h|0)+"ms "+N);
 R("load start"),fetch(P3+"spiderman-animations-trim.gltf").then(N=>{if(!N.ok)throw new Error("gltf HTTP "+N.status);return N.json()}).then(N=>{R("json fetched "+N.animations.length+" clips");let U=new Set(Object.values(CL));return N.animations=(N.animations||[]).filter(H=>U.has(H.name)),R("kept "+N.animations.length+" clips, parsing"),new Promise((H,G)=>new Xf().parse(N,P3,T=>{R("gltf parsed"),H(T)},G))}).then(N=>{R("binding"),w(N),R("bound, ready")}).catch(N=>{B.failed=!0,console.warn("[spiderman] load failed:",N)})}
function w(h){let R=h.scene;B.model=R;
 let box=new RQ;box.setFromObject(R);
 let hgt=Math.max(.01,box.max.y-box.min.y),scl=1.84/hgt;
 R.scale.setScalar(scl),R.rotation.y=Math.PI;
 box.setFromObject(R),R.position.y=-box.min.y;
 A.add(R),A.position.set(0,0,0),A.rotation.set(0,0,0),R.updateMatrixWorld(!0);
 let bones=new Map;R.traverse(Z=>{Z.isBone&&bones.set(Z.name,Z)});
 let RH=bones.get("Bip001_R_Hand")||null,LH=bones.get("Bip001_L_Hand")||null;
 B.hands=[RH||LH,LH||RH];
 B.mixer=new vo(R);
 for(let[Z,m]of Object.entries(CL)){let V=oM.findByName(h.animations||[],m);if(!V)continue;
  let BA=B.mixer.clipAction(V);BA.setLoop(LOOP.has(Z)?Os:js),BA.clampWhenFinished=!LOOP.has(Z),B.actions.set(Z,BA)}
 B.ready=!0,B.hide=[];
 g.root.traverse(Z=>{if(!(!Z.isMesh||Z.material?.isShaderMaterial)){for(let m=Z.parent;m;m=m.parent)if(m===A)return;B.hide.push(Z)}}),P(),M("idle",0)}
function I(){for(let[h,R]of B.actions)if(R===B.current)return h;return null}
function M(h,R=.14,N=1){let U=B.actions.get(h);if(!U)return;
 if(B.current===U){U.timeScale=N;return}
 U.reset(),U.enabled=!0,U.timeScale=N,B.current&&B.current!==U&&B.current.isRunning()&&U.crossFadeFrom(B.current,R,!0),U.play(),B.current=U,LOOP.has(h)&&(B.base=h)}
function t(h,R=.08,N=1){let U=B.actions.get(h);U&&(B.current===U&&U.isRunning()||M(h,R,N))}
function ropeShow(){if(!B.line){let U=new iB;U.setAttribute("position",new qB(new Float32Array(6),3)),B.line=new IM(U,new ne({color:15922943,transparent:!0,opacity:.94,depthWrite:!1})),B.line.frustumCulled=!1,B.dot=new wB(new _g(.11,8,8),new SB({color:16777215,depthWrite:!1})),B.dot.frustumCulled=!1}
 let U=g.root.parent;U&&B.line.parent!==U&&(U.add(B.line),U.add(B.dot)),B.line.visible=B.dot.visible=!0}
function ropeHide(){B.line&&(B.line.visible=B.dot.visible=!1)}
function ropeUpdate(h,R){if(!B.line?.visible)return;let U=B.line.geometry.attributes.position;U.setXYZ(0,h.x,h.y,h.z),U.setXYZ(1,R.x,R.y,R.z),U.needsUpdate=!0,B.dot.position.copy(R)}
function f(){if(f.c)return f.c;let h=document.createElement("canvas");h.width=h.height=128;let R=h.getContext("2d");R.strokeStyle="#eef2ff",R.lineWidth=2.2;for(let N=0;N<8;N++){let U=N*Math.PI/4;R.beginPath(),R.moveTo(64,64),R.lineTo(64+Math.cos(U)*62,64+Math.sin(U)*62),R.stroke()}R.lineWidth=1.5;for(let N of[16,30,44,58]){R.beginPath();for(let U=0;U<=8;U++){let H=U*Math.PI/4,G=64+Math.cos(H)*N,T=64+Math.sin(H)*N;U?R.lineTo(G,T):R.moveTo(G,T)}R.stroke()}return f.c=new GC(h),f.c}
let F=new Mo(.05,1.1,3,8);F.rotateX(Math.PI/2);
let c=new SB({color:16184873,transparent:!0,opacity:.95}),v=new aQ(1.9,1.9),V3=new AI;
function u(h,R){if(!B.ready)return;let U=g.root.parent;if(!U)return;
 let H=new wB(F,c.clone());H.position.copy(h),H.lookAt(R),H.frustumCulled=!1,U.add(H),B.shots.push({m:H,dir:new AI().copy(R).sub(h).normalize(),left:h.distanceTo(R),at:R.clone()})}
function a(h){let R=g.root.parent;for(let N=B.shots.length-1;N>=0;N--){let U=B.shots[N],H=170*h;if(U.left-=H,U.m.position.addScaledVector(U.dir,H),U.left<=0){if(R){let G=U.dir.clone().negate(),T=new wB(v,new SB({map:f(),transparent:!0,opacity:.95,depthWrite:!1,side:oQ,polygonOffset:!0,polygonOffsetFactor:-2}));T.position.copy(U.at).addScaledVector(G,.06),T.lookAt(V3.copy(T.position).add(G)),T.scale.setScalar(.7+Math.random()*.5),T.frustumCulled=!1,R.add(T),B.splats.push({m:T,life:5.5})}R.remove(U.m),U.m.material.dispose(),B.shots.splice(N,1)}}
 for(let N=B.splats.length-1;N>=0;N--){let U=B.splats[N];U.life-=h,U.life<1.2&&(U.m.material.opacity=Math.max(0,U.life/1.2)*.95),U.life<=0&&(R?.remove(U.m),U.m.material.dispose(),B.splats.splice(N,1))}}
function P(){if(!B.ready||B.failed)return;let h=B.want&&!B.cutscene;for(let R of B.hide)R.visible=!h;A.visible=h}
let z=0;
function q(){g.root.traverse(h=>{if(!(!h.isMesh||h.material?.isShaderMaterial||h.userData.__spHidden)){for(let R=h.parent;R;R=R.parent)if(R===A)return;h.userData.__spHidden=!0,h.visible=!1,B.hide.push(h)}})}
function animMachine(U){
 if(!U)return"idle";
 let sw=U.sw||{},zp=U.zip||{},wl=U.wall||null;
 if(U.mode==="swing"){
  if(sw.quitT>0)return"swOut";
  if(sw.t<.4)return sw.kind==="first"?"swFirst":sw.kind==="ground"?"swStartG":sw.kind==="left"?"swStartL":sw.kind==="right"?"swStartR":"swStart";
  let J=-(U.vy||0);
  return U.swDown?"swMoveDown":U.speed>26&&J<-4?"swHead":J>2.4?"swUp":J<-4.2?"swDown":"swLoop"}
 if(U.mode==="zip")return zp.endT>0?"zipLand":zp.t<.3?(zp.kind==="twohands"?"zipCast2":zp.kind==="left"?"zipCastL":zp.kind==="right"?"zipCastR":zp.kind==="long"?"zipCastL2":"zipCast"):"zipFly";
 // v4: wall states (crawl/run loops, catapult charge loop)
 if(wl&&wl.on){
  if(wl.charge>.04)return"catReady";
  if(wl.mode==="run")return"wallRun";
  return wl.mvT>0?"wallWalk":"wallIdle"}
 // v4: timed combat states
 if(U.finT>0)return"fin1";
 if(U.ultT>0)return"ult";
 if(U.ctrT>0)return"ctr"+(U.ctrDir||"F");
 if(U.dodge&&U.dodge.t>0)return"dodge"+(U.dodge.dir||"B");
 if(U.attackT>0)return"c"+Math.max(1,Math.min(7,U.combo||1));
 if(U.shootT>0)return"shoot";
 if(!U.grounded){
  if(U.airT<.14&&U.landVy<-8)return U.landVy<-26?"roll":"landB";
  if(U.dive||(-U.vy)>17)return"dive";
  if((-U.vy)>7.5)return"fall";
  return U.airT<.45?(U.speedPrev>7?"jump":"jumpIdle"):"fall"}
 if(U.groundedT<.2&&U.landVy<-26)return"roll";
 if(U.groundedT<.2&&U.landVy<-9)return"landB";
 if(U.jumpT<.34)return U.speedPrev>7?"jump":"jumpIdle";
 if(U.moveT<.14)return U.speed<3.6?"walk":"run";
 if(U.stoppedT<.3&&U.speedPrev>9)return"runStop";
 return"idle"}
function tsFor(h,U){let R=1;
 if(h==="run")R=XA.clamp(.62+(U.speed||0)/24,.72,1.75);
 else if(h==="walk")R=.9;
 else if(h==="swLoop"||h==="swUp"||h==="swDown"||h==="swHead"||h==="swMoveDown")R=XA.clamp(.8+(U.speed||0)/34,.85,1.6);
 else if(h==="dive")R=1.25;
 else if(h==="fall")R=.75;
 else if(h==="zipFly")R=1.15;
 else if(h==="wallRun")R=XA.clamp(1+(U.speed||0)/24,1,1.5);
 else if(h==="wallWalk")R=1.05;
 else if(h==="fin1")R=.95;
 else if(h==="ult")R=1.24;
 else if(h==="c7")R=.92;
 return R}
let y2=!1;
function l(h,R=0){
 if(!y2){y2=!0,console.log("[spiderman] v4 first update, dt="+R)}
 if(!B.ready||!B.want)return;
 let N=h!=null&&h.assembly!=null&&h.assembly>=0;
 if(N!==B.cutscene&&(B.cutscene=N,P()),!B.cutscene&&(z=z+1&15)===0&&q(),B.cutscene||h&&h.statue){B.mixer&&B.mixer.update(R);return}
 // body-yaw counter-rotation: the host root (D.root) is rotated to the camera
 // yaw every frame, so Spider-Man's container cancels it and faces his OWN
 // heading. v4 fix: the controller state arrives nested in h.web (the old
 // h.yaw/h.myaw read never fired, so the model spun with the camera).
 {let _w=h&&h.web||null,_y=_w&&_w.yaw!=null?_w.yaw:h&&h.yaw,_m=_w&&_w.myaw!=null?_w.myaw:h&&h.myaw;
  if(_y!=null&&_m!=null){let U=_m-_y;A.rotation.y=Math.atan2(Math.sin(U),Math.cos(U))}}
 a(R),B.ovT-=R;
 let U=h&&h.web||null;
 if(U){B.swingAnchor=U.anchor||B.swingAnchor,B.ovTs=U.ovTs||1;
  if(U.ropeOn){ropeShow();
   let H=B.hands[U.side&1],G=H?H.getWorldPosition(V3):V3.set(U.pos.x,U.pos.y+1.35,U.pos.z);
   ropeUpdate(G,U.anchor)}
  else ropeHide();
  if(U.shotEvt&&U.shotEvt.length)for(let H of U.shotEvt)u(H.from,H.to)}
 let H2=animMachine(U);
 if(B.ovT>0&&B.ov)t(B.ov,.07,B.ovTs||1);
 else M(H2,H2==="idle"?.18:H2==="run"?.14:.12,tsFor(H2,U||{speed:0}));
 B.mixer.update(R)}
function L(h){if(B.want=!!h,!B.ready&&!B.failed&&!B.loading){B.loading=!0,D();return}P()}
return typeof globalThis<"u"&&(globalThis.__spidey={dump(){let h=globalThis.__SPD?globalThis.__SPD():null;
  return{ready:B.ready,failed:B.failed,cutscene:B.cutscene,want:B.want,clip:I(),clipTime:B.current?.time??0,base:B.base,ov:B.ov,ovT:+B.ovT.toFixed(2),rotY:+(A.rotation.y.toFixed(3)),
   mode:h?h.mode:"-",spider:h,swing:h?{on:h.swing,rope:+h.rope.toFixed(1)}:null,zip:h?h.zip:null,wall:h?h.wall:null,
   shots:B.shots.length,splats:B.splats.length}},setClip(h){M(h,.05)}}),{set:L,update:l,webShot:u,captureRest(){},get ready(){return B.ready}}}
