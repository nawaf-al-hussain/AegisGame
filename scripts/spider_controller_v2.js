/* ===== SPIDER-SYSTEM v3 :: TASM2-accurate standalone controller (suit 27) =====
   Ground-up rebuild, completely separate from the Iron Man stack:
   no jets on jump, no repulsors, no beam, no weapon wheel, no flight model.
   Shares with Iron Man ONLY the world (city, terrain, NPCs, encounters).

   Control grammar (host-native, TASM2 third-person):
   - mouse is the SOLE writer of camera yaw V / pitch BA (fixed: v2 also wrote
     V from A/D which spun the camera in a feedback loop)
   - WB/dB (camera boom basis) are refreshed here every substep, because the
     original SI body that refreshes them is bypassed in spider mode
     (fixed: v2 left them stale so the boom froze while the mouse orbited)
   - W/S forward/back, A/D strafe (camera-relative, body turns independently)
   - Shift sprint, Space jump / swing release + air-jump flip,
     hold LMB web-swing (rope pendulum, W reels in, S pays out, A/D steers),
     RMB web-zip grapple, Q web shot, F melee combo, hold E dive,
     E while swinging = quit-flip into dive (left/right by strafe) */
var SP={mode:"ground",myaw:null,
 sw:{attached:!1,anchor:new gE,rope:0,t:0,quitT:0,cool:0,fromGround:!1,side:0,kind:"basic",first:!0},
 zip:{on:!1,target:new gE,dir:new gE,t:0,endT:0,cool:0,kind:"short"},
 lmb:!1,rmb:!1,lmbT:0,shotCool:0,combo:0,comboT:9,attackT:0,shootT:0,
 jumpBuf:0,jumpT:9,airT:9,groundedT:9,landVy:0,dive:!1,swDown:!1,
 moveT:9,stoppedT:9,speedPrev:0,ov:null,ovT:0,ovCool:0,shotEvt:[],prevB:!0,prevVy:0,webCastT:0};
function __spActive(){return m===27&&J==="play"&&!ZA.dead}
function __spOv(QA,TA){let JB=SP;JB.ov=QA,JB.ovT=TA,JB.ovCool=TA+.28}
function __spDetach(QA){let TA=SP;if(!TA.sw.attached)return;
 TA.sw.attached=!1,TA.sw.quitT=.42,TA.sw.cool=.3;
 QA&&!b&&(k.multiplyScalar(1.045),k.y+=2.6,TA.sw.quitT=.5)}
function __spOutOv(){let QA=k.length();return QA<18?"ovOut1":QA<26?"ovOut2":QA<34?"ovOut3":"ovOut4"}
function __spZipCancel(){let QA=SP;QA.zip.on=!1,QA.zip.cool=.35}
function __spZipKind(QA,TA){let JB=QA.x*Math.cos(V)-QA.z*Math.sin(V);
 if(QA.y>.55)return"twohands";if(JB>.45)return"right";if(JB<-.45)return"left";return TA<20?"short":"long"}
function __spZipCast(){let QA=SP;if(QA.zip.cool>0||QA.sw.attached||QA.zip.on)return;
 let TA=uQ(),JB=og(V,BA),zQ=Eg(TA,JB,62,.3,!1,!0);
 if(zQ&&zQ.point.y>TA.y-30){QA.zip.on=!0,QA.zip.t=0,QA.zip.endT=0,QA.zip.target.copy(zQ.point),QA.zip.dir.copy(zQ.point).sub(TA).normalize(),QA.zip.kind=__spZipKind(QA.zip.dir,TA.distanceTo(zQ.point)),QA.sw.quitT=0,gQ("Web zip",.7)}
 else QA.zip.cool=.3}
function __spWebShot(){let QA=SP;if(QA.shotCool>0)return;QA.shotCool=.42,QA.shootT=.46;
 let TA=uQ(),JB=og(V,BA),zQ=Eg(TA,JB,46,.5,!1,!0);
 let FQ=zQ?zQ.point:new gE().copy(TA).addScaledVector(JB,46);
 QA.shotEvt.push({from:TA.clone().addScaledVector(JB,.55),to:FQ.clone(),stick:!!zQ});
 if(zQ){let LQ=zQ.point,Lt=24*LA.damage;
  ZA.incidents&&ZA.incidents.area(LQ,2.3,Lt,JB,"web"),s.hit(LQ,JB,1.2,!0),e.impact(!1)}e.click()}
function __spComboHit(){let QA=og(V,0),TA=new gE().copy(uQ()).addScaledVector(QA,1.5),JB=32*LA.damage;
 ZA.incidents&&ZA.incidents.area(TA,2.35,JB,QA,"melee"),s.hit(TA,QA,1.3,!0),e.combat("hit"),sA=Math.max(sA,.045)}
function __spKey(QA,TA){
 if(TA==="Space"){QA.preventDefault();
  let JB=SP;
  if(JB.sw.attached){__spDetach(!0),k.length()>16&&__spOv("ovAirJump",.5);return !0}
  if(b)JB.jumpBuf=.3;
  return !0}
 if(TA==="KeyE"){let JB=SP;
  if(JB.sw.attached){__spDetach(!1),JB.dive=!0;
   let zQ=+H("KeyD")-H("KeyA");
   __spOv(zQ>0?"ovQuitFR":zQ<0?"ovQuitFL":"ovQuit",zQ?.55:.4)}
  return !0}
 if(TA==="KeyQ"){__spWebShot();return !0}
 if(TA==="KeyF"){if(b&&SP.attackT<=0&&SP.zip.on===!1&&SP.sw.attached===!1){SP.combo=SP.combo%3+1,SP.attackT=.55,SP.comboT=0,__spComboHit()}return !0}
 if(TA==="Digit5"||TA==="Digit6"||TA==="KeyX"||TA==="KeyV"||TA==="KeyU"||TA==="KeyJ"||TA==="KeyK"||TA==="KeyL"||TA==="KeyT"||TA==="Tab")return !0;
 return !1}
function __spMouse(QA,TA){
 if(QA===0){let JB=SP;
  if(JB.lmb=!!TA,TA)JB.lmbT=0,__spZipCancel();
  else{if(JB.sw.attached){__spDetach(!0),__spOv(__spOutOv(),.5)}
   else if(JB.lmbT<.26&&b&&JB.shotCool<=0&&JB.mode==="ground")__spWebShot()}}
 else if(QA===2){if(SP.rmb=!!TA,TA)__spZipCast();else SP.zip.on&&__spZipCancel()}}
function __spStance(){let QA=SP;
 return QA.sw.attached?"Web swing":QA.zip.on?"Web zip":QA.attackT>0?"Combo":!b?QA.dive?"Dive":"Airborne":H("ShiftLeft","ShiftRight")?"Sprint":"Ground"}
function __spState(){let QA=SP,TA=QA.shotEvt;QA.shotEvt=[];
 return{pos:T,vel:k,anchor:QA.sw.anchor,side:QA.sw.side,ropeOn:QA.sw.attached,
  mode:QA.mode,sw:{t:QA.sw.t,fromGround:QA.sw.fromGround,quitT:QA.sw.quitT,attached:QA.sw.attached,kind:QA.sw.kind},
  zip:{t:QA.zip.t,endT:QA.zip.endT,on:QA.zip.on,kind:QA.zip.kind},dive:QA.dive,swDown:QA.swDown,
  jumpT:QA.jumpT,airT:QA.airT,groundedT:QA.groundedT,landVy:QA.landVy,
  moveT:QA.moveT,stoppedT:QA.stoppedT,speedPrev:QA.speedPrev,
  attackT:QA.attackT,combo:QA.combo,shootT:QA.shootT,ov:QA.ov,ovT:QA.ovT,
  grounded:b,vy:k.y,speed:k.length(),yaw:V,myaw:QA.myaw,shotEvt:TA}}
/* --- Spider-Man camera tuning, consumed by the shared boom in Ce() --- */
function __spCamFov(){let QA=SP,TA=k.length(),JB=55.5+Math.min(13,TA*.16);
 QA.sw.attached&&(JB+=4.5),QA.zip.on&&(JB+=3.5),!b&&QA.dive&&(JB+=7);
 return JB}
function __spCamBoom(){let QA=SP,TA=k.length();
 if(QA.sw.attached)return 4.55+Math.min(1.25,TA*.028);
 if(QA.zip.on)return 4.15;
 if(!b)return QA.dive?5.25:4.4;
 return (H("ShiftLeft","ShiftRight")?4.05:3.6)+Math.min(.4,TA*.02)}
function __spStep(QA){
 let TA=SP,fwIn=HA.forward||XI.forward||+H("KeyW")-H("KeyS"),sdIn=HA.side||XI.side||+H("KeyD")-H("KeyA"),JB=H("KeyE"),zQ=H("ShiftLeft","ShiftRight");
 // camera boom basis follows the mouse exactly like the original SI does
 WB.copy(og(V,BA)),dB.set(Math.cos(V),0,-Math.sin(V));
 TA.myaw==null&&(TA.myaw=V);
 TA.sw.cool-=QA,TA.zip.cool-=QA,TA.shotCool-=QA,TA.attackT-=QA,TA.shootT-=QA,TA.jumpBuf-=QA,TA.jumpT+=QA,TA.airT+=QA,TA.groundedT+=QA,TA.lmbT+=QA,TA.sw.quitT-=QA,TA.zip.endT-=QA,TA.webCastT-=QA,TA.comboT+=QA,TA.ovT-=QA,TA.ovCool-=QA;
 TA.comboT>1.1&&(TA.combo=0);
 TA.dive=JB;
 // jump is consumed FIRST so a pending jump is never pre-empted by the swing cast
 if(TA.jumpBuf>0&&b&&!TA.sw.attached&&!TA.zip.on&&TA.attackT<=0){
  k.y=13.4,TA.jumpBuf=0,TA.jumpT=0,b=!1,TA.airT=0,sA=Math.max(sA,.012),i.scuff(T.clone(),dB)}
 let FQ=fwIn||sdIn;
 // --- swing cast (LMB held) ---
 if(TA.lmb&&!TA.sw.attached&&!TA.zip.on&&TA.sw.cool<=0&&TA.webCastT<=0&&TA.attackT<=0){
  TA.webCastT=.06;
  let pg=uQ(),wE=[new gE().copy(og(V,.6)).multiplyScalar(.52).addScaledVector(QE,.854),
   new gE().copy(og(V,.95)).multiplyScalar(.3).addScaledVector(QE,.954),
   new gE().copy(dB).multiplyScalar(.18).addScaledVector(QE,.984)];
  for(let GD of wE){GD.normalize();
   let Xr=Eg(pg,GD,56,.34,!1,!0);
   if(Xr&&Xr.point.y>pg.y+2.6){
    TA.sw.attached=!0,TA.sw.t=0,TA.sw.quitT=0,TA.sw.anchor.copy(Xr.point),TA.sw.rope=QD(pg.distanceTo(Xr.point),7,56),TA.sw.side=TA.sw.side^1,TA.sw.fromGround=b;
    TA.sw.kind=TA.sw.first?"first":b?"ground":sdIn>0?"right":sdIn<0?"left":"basic";
    TA.sw.first=!1;
    b?(k.addScaledVector(dB,6.5),k.y=Math.max(k.y,7.5),b=!1):k.addScaledVector(dB,2.2);
    break}}}
 // --- swing pendulum physics (TASM2 arcade feel) ---
 if(TA.sw.attached){TA.sw.t+=QA,TA.mode="swing";
  k.y-=(JB?30:22)*QA;
  k.addScaledVector(dB,sdIn*8.5*QA);
  let GD=new gE().copy(T).addScaledVector(QE,1).sub(TA.sw.anchor),Xr=GD.length();
  if(Xr>TA.sw.rope){GD.divideScalar(Xr||1);
   let De=Xr-TA.sw.rope;T.addScaledVector(GD,-De);
   let ww=k.dot(GD);ww>0&&k.addScaledVector(GD,-ww);
   TA.sw.rope=Math.max(6.2,TA.sw.rope-QA*(fwIn>0?6.5:1.1));
   fwIn<0&&(TA.sw.rope=Math.min(56,TA.sw.rope+QA*5));
   let br=k.clone();br.addScaledVector(GD,-k.dot(GD));
   br.lengthSq()>2&&k.addScaledVector(br.normalize(),8.5*QA)}
  k.lengthSq()>2209&&k.setLength(47);
  (TA.sw.rope<5||TA.sw.t>8)&&__spDetach(!1)}
 // --- zip grapple physics ---
 else if(TA.zip.on){TA.zip.t+=QA,TA.mode="zip";
  let GD=new gE().copy(TA.zip.dir).multiplyScalar(Math.min(37,11+T.distanceTo(TA.zip.target)*.55));
  k.lerp(GD,1-Math.exp(-QA*8.5)),k.lengthSq()>1849&&k.setLength(43);
  let Xr=uQ().distanceTo(TA.zip.target);
  (Xr<4.6||TA.zip.t>3)&&__spZipCancel();
  TA.zip.on===!1&&(k.multiplyScalar(.32),k.y=Math.max(k.y,4.6),TA.zip.endT=.5)}
 // --- ground locomotion / airborne ---
 else{TA.mode=b?"ground":"air";
  if(b){TA.airT=0;
   let GD=og(V,0).multiplyScalar(fwIn).addScaledVector(dB,sdIn*.96);
   GD.lengthSq()>1&&GD.normalize();
   let Xr=(zQ?16.2:9.4)*(fwIn<0?.55:1);
   FQ?(TA.moveT=0,TA.stoppedT=0):(TA.moveT+=QA,TA.stoppedT+=QA);
   if(TA.attackT<=0&&(k.x=Og(k.x,GD.x*Xr,17,QA),k.z=Og(k.z,GD.z*Xr,17,QA)),k.y=Math.max(-34,k.y-34*QA),TA.jumpBuf>0){
    k.y=13.4,TA.jumpBuf=0,TA.jumpT=0,b=!1,TA.airT=0,sA=Math.max(sA,.012),i.scuff(T.clone(),dB)}}
  else{TA.airT+=0;
   let GD=og(V,0).multiplyScalar(fwIn).addScaledVector(dB,sdIn*.96);
   GD.lengthSq()>0&&(GD.normalize(),k.x+=GD.x*10.5*QA,k.z+=GD.z*10.5*QA);
   k.y=Math.max(JB?-46:-53,k.y-(JB?40:26)*QA)}}
 // --- integrate + capsule sweep (shared world colliders) ---
 mQ=Math.max(0,mQ-QA),TA.prevB=b;
 let GD2=k.clone().multiplyScalar(QA);
 if(GD2.lengthSq()>1e-10){let Xr=GD2.clone().normalize(),De=GD2.length(),ww=null;
  for(let br of[.39,.975,1.56]){let UT=Eg(T.clone().addScaledVector(QE,br),Xr,De+.004,.38,!1,!0);UT&&(!ww||ww.distance>UT.distance)&&(ww=UT)}
  if(!ww)T.add(GD2);
  else{let br=Math.max(0,ww.distance-.009);T.addScaledVector(Xr,br);
   let UT=ww.normal,Mc=Math.min(0,k.dot(UT)),Dv=k.y;
   k.addScaledVector(UT,-Mc),ww.normal.y>.7&&k.y<0&&(b=!0,TA.landVy=Math.min(Dv,TA.prevVy),k.y=Math.max(k.y,-2)),
   ww.normal.y>.7&&Dv<-17&&(e.impact(),i.scuff(T.clone(),dB),sA=Math.max(sA,.09));
   let TQ=k.clone().multiplyScalar(QA*(1-Math.min(1,br/De)));
   if(TQ.lengthSq()>1e-6){let Ei=TQ.length(),ti=TQ.normalize(),qb=null;
    for(let Og2 of[.39,.975,1.56]){let rA2=Eg(T.clone().addScaledVector(QE,Og2),ti,Ei,.38,!1,!0);rA2&&(!qb||qb.distance>rA2.distance)&&(qb=rA2)}
    T.addScaledVector(ti,qb?Math.max(0,qb.distance-.008):Ei)}}}
 // --- ground probe (deck/structure standing) ---
 if(!b&&!TA.zip.on&&!TA.sw.attached&&k.y<=0&&k.y>-1.05){
  let Xr=Eg(T.clone().addScaledVector(QE,.39),C0,.045,.38,!1,!0);
  Xr&&Xr.normal.y>.7&&(T.y+=.031-Xr.distance,k.y=0,b=!0,TA.landVy=Math.min(TA.prevVy,-1))}
 // --- terrain clamp / water / city limits / ceiling ---
 let Mc=M.ground(T.x,T.z);
 if(T.y<=Mc+.025){
  T.y=Mc+.021,k.y=Math.max(0,k.y);
  if(M.ground.isWater(T.x,T.z))T.y=Math.max(T.y,Mc+.2);
  b=!0}
 T.y>Cf&&(T.y=Cf,k.y=Math.min(0,k.y),TA.sw.attached&&__spDetach(!1),TA.zip.on&&__spZipCancel());
 (Math.abs(T.x)>895||T.z>895||T.z<-1311)&&(T.x=QD(T.x,-895,895),T.z=QD(T.z,-1311,895),TA.sw.attached&&__spDetach(!1),TA.zip.on&&__spZipCancel(),gQ("City limits   /   R to return",1.4));
 (FA.hover(T,k)||KA.reject(T,k))&&(TA.sw.attached&&__spDetach(!1),TA.zip.on&&__spZipCancel(),k.y=Math.max(k.y,2),b=!1);
 // --- body yaw: Spider-Man turns his BODY toward movement/velocity; the camera
 //     yaw V stays with the mouse (no feedback loop, no auto-orbit) ---
 {let TQ;
  if(TA.sw.attached||TA.zip.on||!b){let Dv=Math.hypot(k.x,k.z);TQ=Dv>2.2?Math.atan2(-k.x,-k.z):null}
  else if(FQ&&TA.attackT<=0){let Dv=og(V,0).multiplyScalar(fwIn).addScaledVector(dB,sdIn*.96);
   TQ=Dv.lengthSq()>.04?Math.atan2(-Dv.x,-Dv.z):null}
  else TQ=null;
  if(TQ!=null){let Dv=Math.atan2(Math.sin(TQ-TA.myaw),Math.cos(TQ-TA.myaw));
   TA.myaw+=Dv*(1-Math.exp(-QA*(b?11.5:4.8)))}}
 // --- turnback one-shot: sharp reversal while running plays the TASM2 turn clip ---
 if(b&&FQ&&TA.attackT<=0&&TA.ovCool<=0&&k.length()>6.5){
  let TQ=og(V,0).multiplyScalar(fwIn).addScaledVector(dB,sdIn*.96);
  if(TQ.lengthSq()>.04){TQ.normalize();
   let Dv=k.length(),ww=k.x/Dv,k8=k.z/Dv,De=TQ.x*ww+TQ.z*k8;
   if(De<-.55){let qQ2=ww*TQ.z-k8*TQ.x;__spOv(qQ2>0?"turnR":"turnL",.42)}}}
 // --- shared output flags (camera/HUD/audio world hooks read these) ---
 p=!1,KB=!1,CB=0,O=0,Y=0,_=0,tA=0,mQ=0,AQ=2,rQ=0,sB=2,VA=0,IB=0,GA=0,uA=0,gA=0,PA=!1,Xg=0,hg=0;
 MB=Og(MB,zQ&&b?1:0,10,QA),S=Og(S,TA.sw.attached?sdIn*.34:0,7,QA),x=Og(x,0,7,QA),JA=Og(JA,sdIn,9,QA),RA=Og(RA,0,7,QA),OA=k.length(),sA=Math.max(0,sA-QA*2.2),aA=Math.max(0,aA-QA*3);
 // --- landing bookkeeping ---
 if(!TA.prevB&&b&&TA.prevVy<-8){
  i.scuff(T.clone(),dB),TA.prevVy<-17&&(e.impact(),sA=Math.max(sA,.085));
  TA.sw.quitT>0&&(TA.sw.quitT=0)}
 TA.speedPrev=k.length(),TA.prevVy=k.y}
if(typeof globalThis<"u")globalThis.__SPD=()=>({mode:SP.mode,swing:SP.sw.attached,rope:+SP.sw.rope.toFixed(1),zip:SP.zip.on,grounded:b,fly:p,suit:m,jsMode:J,pos:[+T.x.toFixed(1),+T.y.toFixed(1),+T.z.toFixed(1)],vy:+k.y.toFixed(1),vel:+k.length().toFixed(1),yaw:+V.toFixed(2),myaw:SP.myaw==null?null:+SP.myaw.toFixed(2),shakeA:sA});
