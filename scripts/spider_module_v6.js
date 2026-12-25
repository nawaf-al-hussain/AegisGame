function y3({rig:g}){
let A=new _B;A.name="SpiderMan",A.visible=!1,g.root.add(A);
let B={ready:!1,failed:!1,want:!1,loading:!1,cutscene:!1,mixer:null,actions:new Map,current:null,base:"idle",model:null,hands:[null,null],hide:[],shots:[],splats:[],ov:null,ovT:0,ovTs:1,swingAnchor:new AI,line:null,dot:null,cam:null};
/* ===== SPIDER-SYSTEM v6 module: FULL TASM2 bank =========================
   - loads spiderman-animations.gltf (original 403 clips) and parses ALL of
     them - v4 kept only 75 and the user saw missing animations everywhere
   - CL maps ~150 gameplay states onto genuine Gameloft clips
   - chain B (dodge->F): normalattack0X_b1..b5 with real transition clips
   - finisher is the 4-part sequence a1 -> a1toa2 -> a2 -> a3
   - ultimate plays _g7_pre first, then the g7 master
   - swing: per-cast start variants (rh1..4 / both / groundUp / L / R),
     low-speed hang loop, head-down, headup, move-down, hedgehop, fail
   - v6.3 RE cross-reference (AmazingSpiderMan2ReverseEng MC graphs):
     air combat chain airE->airA1..airA5->airA6/airB1(+part2) per
     MCShootToAir/MCAirAttackA1..A6/B1, plain air avoid = airCtr
     (MCAvoidState->float_fight_counter02), ground special dodge = eleDodG
     (MCAvoidLight 'Ligting ground'), web shot = ground_fight_shoot_ball_loop
     (MCLanuchBullet), catapult cancel, MCChangeEnemyOnAir alias (airQt)
   v6.3: engine-constant port - idle-class fades 100ms (MCAnimBlendInfo
     .bin idle record), jumpRise threshold 6 (DefaultRunSpeed 700),
     jumpDeep>13 kept (sprint jumps), run>6.2 jump selection
   v6.5 dossier pass (ASM2_SpiderMan_Animation_Mechanics.pdf, 2026-12-22 ed.):
     ground ladder C1->C3->C4->C5->C6->C7 (ch.6.1 - C2 out of the fixed ladder),
     air fb ladder fb1->fb3->fb4->fb5->fb6 (ch.6.3/9 - fb1tofb2/fb2tofb3 not
     in the graph chain) then MCAerialCombo attack01..05 (stormpunch/elbowing/
     knee/spinkick/handstand) + stormpunch_end, float-fall catch on landing
     (float_fight_fallon family), straight-up double-tap tiers (swVert1/2),
     crouch stance (crouch_basic + crouch grapple casts), seal variant picked
     by target position (ch.6.4), range->direct counter follow-up, catapult
     get_ready/shoot_start chain, far_attack on distant target (MCFarToTarget),
     anim LOD frame-skip (Anim_FrameSkip_* strings, ch.3). Boss-scoped clips
     (electro p2, rhino chase, venom bound) stay unbound per ch.7 scope. */
var CL={
 idle:"idle",walk:"walk",run:"run",runStop:"run_stop",gFIdle:"ground_fight_idle",
 jump:"jump_from_run_start",jumpIdle:"jump_from_idle",jumpEnd:"jump_from_run_end",jumpIdleEnd:"jump_from_idle_end",
 jumpDeep:"jump_from_run_start_deep",jumpHigh:"jump_from_idle_high",jumpHighStart:"jump_from_idle_high_start",
 jumpHighDive:"jump_from_idle_high_to_dive",
 fall:"swing_parachute",dive:"swing_dive",
 landS:"parkour_land_small",landB:"parkour_land_big",roll:"swing_dive_to_ground_roll",diveStraight:"swing_dive_to_ground_straight",
 swFirst:"swing_first_start",swStart:"swing_start_basic",swStartG:"swing_start_ground_front_righthand_new",
 swStartGUp:"swing_start_ground_up",swBoth:"swing_start_bothhands",
 swRh1:"swing_start_front_righthand_1",swRh2:"swing_start_front_righthand_2",
 swRh3:"swing_start_front_righthand_3",swRh4:"swing_start_front_righthand_4",
 swStartL:"swing_start_left_lefthand",swStartR:"swing_start_right_righthand",
 swUp:"swing_basic_new_up",swLoop:"swing_basic_new",swDown:"swing_basic_new_down",
 swHead:"swing_basic_headup",swHeadDown:"swing_basic_headdown",swHeadFix:"swing_basic_headdown_to_headup",
 swIdle:"swing_basic_idle",swIdleJump:"swing_basic_idle_to_jump",swIdleDown:"swing_basic_idle_to_movedown",
 swMoveDown:"swing_movedown",swMoveUpToDown:"swing_moveuptodown",swMoveDown2Idle:"swing_movedown_to_swing_idle",
 swHedgehop:"swing_basic_hedgehop",swFail:"swing_basic_fail",swUp2:"swing_basic_up",
 swEnd:"swing_end_quit",
 ovAirJump:"swing_air_jump",ovAirDive:"swing_air_jump_to_dive",
 ovQuit:"swing_quit",ovQuitFL:"swing_quit_flip_left_to_dive",ovQuitFR:"swing_quit_flip_right_to_dive",
 ovOut1:"swing_out_headdown1",ovOut2:"swing_out_headdown2",ovOut3:"swing_out_headdown3",ovOut4:"swing_out_headdown4",
 ovOutP1:"swing_out_headdown1_to_parachute",ovOutP2:"swing_out_headdown2_to_parachute",
 ovOutP3:"swing_out_headdown3_to_parachute",ovOutP4:"swing_out_headdown4_to_parachute",
 ovOutDive:"swing_out_headdown_to_dive_new",ovOutBack:"swing_out_backward",ovOutParaDive:"swing_out_parachute_to_dive",
 zipCast:"ground_idle_to_grapple_launch_short",zipCastL2:"ground_idle_to_grapple_launch_long",
 zipCastL:"ground_idle_to_grapple_launch_left",zipCastR:"ground_idle_to_grapple_launch_right",
 zipCast2:"ground_idle_to_grapple_launch_twohands",
 zipFly:"grapple_flying_idle_loop",zipLand:"grapple_roll",zipStep:"grapple_step_over",zipHand:"grapple_hand_over",
 turnL:"turnback_left",turnR:"turnback_right",
 shoot:"ground_fight_shoot_ball_loop",shootEnd:"far_attack_to_idle",farAtk:"far_attack",
 c1:"ground_fight_basic_attack_c1",c2:"ground_fight_basic_attack_c2",c3:"ground_fight_basic_attack_c3",
 c4:"ground_fight_basic_attack_c4",c5:"ground_fight_basic_attack_c5",c6:"ground_fight_basic_attack_c6",c7:"ground_fight_basic_attack_c7",
 b11:"ground_fight_normalattack02_b1",b1t2:"ground_fight_normalattack02_b1tob2",b22:"ground_fight_normalattack02_b2tob3",
 b2t3:"ground_fight_normalattack02_b3tob4",b33:"ground_fight_normalattack02_b4tob5",
 b21:"ground_fight_normalattack03_b1",b2t2:"ground_fight_normalattack03_b1tob2",b32:"ground_fight_normalattack03_b2tob3",
 b23:"ground_fight_normalattack03_b3tob4",b42:"ground_fight_normalattack03_b4tob5",
 b31:"ground_fight_normalattack04_b1",b3t2:"ground_fight_normalattack04_b1tob2",b33b:"ground_fight_normalattack04_b2tob3",
 b24:"ground_fight_normalattack04_b3tob4",b43:"ground_fight_normalattack04_b4tob5",
 hurt:"hurt",sign:"signature",
 // wall system
 wallIdle:"wall_idle",wallWalk:"wall_walk",wallRun:"wall_run",wallRoof:"wall_walk_to_roof",
 wWalk2Run:"wall_walk_to_run",wRun2Walk:"wall_run_to_walk",
 wRunRoofAir:"wall_run_to_roof_air",wRunRoofDown:"wall_run_to_roof_down",wRunRoofLand:"wall_run_to_roof_land",
 wHopStart:"wall_run_jump_over_obstacle_start",wHopEnd:"wall_run_jump_over_obstacle_end",wHopEndLoop:"wall_run_jump_over_obstacle_end_to_wall_run",
 wJump:"onwall_idle_jump",wJumpEnter:"onwall_idle_jump_enter",wOut:"jumptowall_out",toWall:"parkour_towall",
 wLeave:"wall_leave_hold",wLeaveT:"wall_leave_tap",wGround:"wall_move_to_ground",
 climb1:"parkour_climbwall1",climb2:"parkour_climbwall2",climb3:"parkour_climbwall3_1",climb3b:"parkour_climbwall3_2",
 swWallRunL:"swing_wall_run_left",swWallRunR:"swing_wall_run_right",
 // catapult launch
 catReady:"spiderman_catapult_ready_loop",catShoot:"spiderman_catapult_shoot_in_air",catAir:"spiderman_catapult_shoot_in_air_to_jump_from_idle_high",
 // parkour vaults / hurdles
 vault:"run_parkour_twohands",hurdleL:"run_hurdle_left",hurdleR:"run_hurdle_right",hop:"jump_over_obstacle1",
 hopL:"jump_over_obstacle1_lefthand_support",pkJump:"parkour_run",pkJumpCar:"parkour_jump_car",pkJumpBal:"parkour_jump_baluster",jumpBetween:"jump_between_obstacles",
 // extended combat
 dodgeF:"ground_fight_dodge_front",dodgeB:"ground_fight_dodge_back",dodgeL:"ground_fight_dodge_left",dodgeR:"ground_fight_dodge_right",
 ctrF:"ground_fight_counter_direct",ctrB:"ground_fight_counter_back_new",ctrL:"ground_fight_counter_left",ctrR:"ground_fight_counter_right",
 ctrFr:"ground_fight_counter_front",ctrBk:"ground_fight_counter_back",
 fin1:"ground_fight_finishmove01_a1",fin1t2:"ground_fight_finishmove01_a1toa2",fin2:"ground_fight_finishmove01_a2",fin3:"ground_fight_finishmove01_a3",
 finFinal:"ground_fight_final_attack01",
 ultPre:"ground_fight_special_skill_attack_ultimate1_g7_pre",ult:"ground_fight_special_skill_attack_ultimate1_g7",
 ultHit1:"ground_fight_special_skill_attack_ultimate1_g7_hit1",ultHit2:"ground_fight_special_skill_attack_ultimate1_g7_hit2",
 ultHit3:"ground_fight_special_skill_attack_ultimate1_g7_hit3",ultHit4:"ground_fight_special_skill_attack_ultimate1_g7_hit4",
 ultHit5:"ground_fight_special_skill_attack_ultimate1_g7_hit5",ultHit6:"ground_fight_special_skill_attack_ultimate1_g7_hit6",
 ultFinal:"ground_fight_special_skill_attack_ultimate1_g7_finalattack",
 skill1:"ground_fight_skill_attack_speed1_d4",skill2:"ground_fight_skill_attack_speed2_d5",
 skill2b:"ground_fight_skill_attack_speed2_d5_2",skill2c:"ground_fight_skill_attack_speed2_d5_3",skill2d:"ground_fight_skill_attack_speed2_d5_4",
 skillR:"ground_fight_skill_attack_range1_e5",skillR2:"ground_fight_skill_attack_range2_e6",
 skillF:"ground_fight_skill_attack_float1_f6",skillH:"ground_fight_skill_attack_heavy1_d6",
 heavy:"ground_fight_special_skill_attack_heavy1_d7",blow:"ground_fight_special_skill_attack_blow1_f7",range3:"ground_fight_special_skill_attack_range1_e7",
 webTwist:"ground_fight_web_twist_attack_a3tot1",launcher:"ground_fight_launchers",launcherS:"ground_fight_launchers_start",
 punchA1:"ground_fight_right_punch_a1",punchA1t2:"ground_fight_hook_punch_a1toa2",kickA2t3:"ground_fight_handstand_kick_a2toa3",
 kickA3t4:"ground_fight_handstand_doublekick_a3toa4",heavyA3t1:"ground_fight_heavy_attack_a3toh1",heavy1t2:"ground_fight_heavy_attack_h1toh2",
 hold:"ground_fight_hold_h1",holdB:"ground_fight_hold_h1_b",
 // v6: combat extras
 preCtB:"ground_fight_pre_counter_back",preCtBL:"ground_fight_pre_counter_back_left",preCtBR:"ground_fight_pre_counter_back_right",
 ctrBkFr:"ground_fight_counter_back_front",ctrBkRg:"ground_fight_counter_back_range",ctrFrRg:"ground_fight_counter_front_range",
 ctrLRg:"ground_fight_counter_left_range",ctrRRg:"ground_fight_counter_right_range",
 entStart:"ground_fight_enter_start",entKick:"ground_fight_enter_kicking",
 avoid:"ground_fight_avoid",gRun:"ground_fight_run",gRun2I:"ground_fight_run_to_idle",
 sw2AtkB:"ground_fight_swith_to_attack_back",sw2AtkL:"ground_fight_swith_to_attack_left",sw2AtkR:"ground_fight_swith_to_attack_right",
 seal1:"ground_fight_seal_onground01_a1",seal2:"ground_fight_seal_onground01_a2",seal3:"ground_fight_seal_onground01_a3",sealHold:"ground_fight_seal_onground_hold",
 sealW1:"ground_fight_seal_onwall01_a1",sealW2:"ground_fight_seal_onwall01_a2",
 spFist:"ground_fight_special_attack01_fist_enemy",spShield:"ground_fight_special_attack01_shield_enemy",spFist2:"ground_fight_special_attack02_fist_enemy",
 z1:"ground_fight_energy_thomasattack_z1",z1t2:"ground_fight_energy_thomasattack_z1toz2",z2:"ground_fight_energy_thomasattack_z2toz3",z3:"ground_fight_energy_thomasattack_z3toz4",
 idle2NI:"ground_fight_idle_to_normalidle",idleTricky:"ground_fight_idle_tricky",idle2I:"ground_fight_idle_to_idle",idle2Run:"ground_fight_idle_to_run",
 farIn:"idle_to_far_attack",
 qtRoll:"ground_fight_qt_roll_toa2",qtRollL:"ground_fight_qt_roll_toa2_left",qtRollR:"ground_fight_qt_roll_toa2_right",
 clap1:"ground_fight_crouch_heavy_webclap_a4toa5",clap2:"ground_fight_crouch_heavy_webclap_a5toa6",
 airDodL:"mc_bosselectro_air_dodge_left",airDodR:"mc_bosselectro_air_dodge_right",
 die:"die",die2FI:"die_to_fight_idle",struggle:"struggle_loop",struggleUp:"struggle_stand_up",floatHurt:"float_hurt",
 // v6: movement variants
 swBackSp:"swing_back_special",swHead2Out:"swing_basic_headup_to_swing_out",swStart2Head:"swing_basic_start_to_headdown",
 swStartPara:"swing_start_front_parachute",swVert1:"swing_straight_up1",swVert2:"swing_straight_up2",
 jumpRise:"jump_from_run",jumpIdleRise:"jump_from_idle_start",jumpHiEnd:"jump_from_idle_hight_end",
 pkCar1:"parkour_jump_car_1",pkCar2:"parkour_jump_car_2",pkCar3:"parkour_jump_car_3",
 pkRoof:"parkour_jump_roof",pkRoofStar:"parkour_jump_roof_star",runClimb:"run_climb_parkour_twohands",
 zipGyroL:"grapple_gyro_left",zipGyroR:"grapple_gyro_right",zipRotL:"grapple_rotate_left",zipRotR:"grapple_rotate_right",
 zip2Cr:"grapple_to_crouch",zip2Run:"grapple_to_run",
 wRoofDnRun:"wall_run_to_roof_down_run",idle2Wall:"idle_to_wall_idle",
 wPull:"extra_web_pull",wPullLoop:"extra_web_pull_loop",wPullOK:"extra_web_pull_success",wPullFail:"extra_web_pull_fail",
 // v6.3 RE-wiring: air combat chain (MCCombat/MCAerialCombo), electro dodge, web ball, catapult cancel
 airE:"float_fight_to_float_loop2",airA1:"float_fight_to_float_loop2_to_end2_fb1",
 airA2:"float_fight_twistattack_fb1tofb2",airA3:"float_fight_twistattack_fb2tofb3",
 airA4:"float_fight_twistattack_fb3tofb4",airA5:"float_fight_twistattack_fb4tofb5",
 airA6:"float_fight_twistattack_fb5tofb6_a",airA6b:"float_fight_twistattack_fb5tofb6_a_part2",
 airB1:"float_fight_twistattack_fb5tofb6_b",airB1b:"float_fight_twistattack_fb5tofb6_b_part2",
 airCtr:"float_fight_counter02",airQt:"float_fight_qt_to_float_loop2",
 eleDodG:"bosselectro_dodge_lighting_bolt",catCance:"spiderman_catapult_cance",
 // v6.4 P8 / v6.7 P9: the 6 graph-referenced clips resolved from the spiderman_anim.bdae
 // decode (cross-bank borrowings; sibling-bank clip-table windows are the durations) and
 // v6.7 P9 BAKED into the bank as real curve-driven animations from authentic player-bank
 // source curves - these CL entries now resolve inside the bank itself.
 cIdle:"combat_idle_loop",cRun:"combat_run_loop",cFloatIdle:"combat_float_idle_loop",cHurtLie:"combat_hurt_liedown",cCarriedUp:"interaction_carriedup",cTalk:"interaction_talk",
 // v6.5 dossier mechanics pass - all names verified against the 403-clip bank
 airDash:"ground_to_float_dash",airDash2:"float_dash",
 airFa1:"float_fight_to_float_loop2_to_end2_fa1",airFa2:"float_fight_twistattack_fa1tofa2",airFa3:"float_fight_twistattack_fa2tofa3",airFa4:"float_fight_twistattack_fa3tofa4",airFa5:"float_fight_twistattack_fa4tofa5",
 airAtk1:"float_fight_stormpunch",airAtk1e:"float_fight_stormpunch_end",airAtk2:"float_fight_elbowing",airAtk3:"float_fight_knee",airAtk4:"float_fight_spinkick",airAtk5:"float_fight_handstand",
 airFall:"float_fight_fallon",airFall1:"float_fight_fallon_1",airFall2:"float_fight_fallon_2",
 airCtr2:"float_fight_counter01",airCtrB:"float_fight_counter_back",airGyro:"float_fight_gyro",airE2:"float_fight_to_float2",
 crIdle:"crouch_basic",crZipL:"crouch_idle_to_grapple_launch_left",crZipR:"crouch_idle_to_grapple_launch_right",crZip2:"crouch_idle_to_grapple_launch_twohands",
 catGet:"spiderman_catapult_get_ready",catShootS:"spiderman_catapult_shoot_start",
 ctrRg2D:"ground_fight_counter_range_to_direct",preCtBB:"ground_fight_pre_counter_back_back",preCtBF:"ground_fight_pre_counter_back_front",
 entKickE:"ground_fight_enter_kicking_to_end",entStartK:"ground_fight_enter_start_to_kicking"};
var LOOP=new Set(["idle","walk","run","gFIdle","swUp","swLoop","swDown","swHead","swHeadDown","swIdle","swMoveDown",
 "dive","fall","zipFly","wallIdle","wallWalk","wallRun","catReady","hold","holdB","gRun","swVert1","swVert2","wPullLoop","struggle","sealHold","cIdle","cRun","cFloatIdle","cTalk","crIdle"]);
function D(){let h=performance.now(),R=N=>console.log("[spiderman] +"+(performance.now()-h|0)+"ms "+N);
 R("load start"),fetch(P3+"spiderman-animations.gltf").then(N=>{if(!N.ok)throw new Error("gltf HTTP "+N.status);return N.json()}).then(N=>{return R("json fetched "+N.animations.length+" clips - parsing ALL (v6 full bank)"),new Promise((H,G)=>new Xf().parse(N,P3,T=>{R("gltf parsed"),H(T)},G))}).then(N=>{R("binding"),w(N),R("bound, ready")}).catch(N=>{B.failed=!0,console.warn("[spiderman] load failed:",N)})}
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
 /* v6.4 P8 + v6.7 P9 - spiderman_anim.bdae fully decoded: BRES header, 2183-entry index,
    name table (991 u32-len strings), clip table (403 x {nameChars,0,tStart_ms,tEnd_ms,0,0}),
    f32 curve pool (per-track blocks, nkeys = round(ms*.03)+1), event chains. The 6
    graph-referenced clips are absent from the player bank (403 named clips) and live as
    cross-bank borrowings in sibling banks (combat_idle_loop 1000ms / combat_run_loop 533ms /
    combat_hurt_liedown 1067ms in enemy_russians_rocketlauncher_01, combat_float_idle_loop
    2000ms in boss_electro, interaction_carriedup 2000ms / interaction_talk 3167ms in
    eddiebrock; curve bytes are rig-specific - no cross-bank dedup). v6.7 P9 bakes all 6
    INTO this bank as real curve-driven animations (authentic player-bank source curves,
    decoded durations, decoded nkeys rule) - the build() synthesis below now only fires
    for a clip the bank does not carry (fallback for stale banks). */
 (function(){let CS=h.animations||[];if(!CS.length)return;let P9F=0;
  let TK=CS[0].tracks[0].constructor,byN={};for(let V of CS)byN[V.name]=V;
  function pose(N,t){let V=byN[N];if(!V)return null;let P={};
   for(let K of V.tracks){let T=K.times,n=T.length,U=0;for(let i=1;i<n;i++)if(Math.abs(T[i]-t)<Math.abs(T[U]-t))U=i;
    let S=K.name.endsWith(".quaternion")?4:3;P[K.name]=Array.prototype.slice.call(K.values,U*S,U*S+S)}return P}
  function qmix(a,b,f){let d=a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3],s=d<0?-1:1,A=[a[0],a[1],a[2],a[3]];
   if(d>1-1e-6){for(let i=0;i<4;i++)A[i]+=s*(b[i]-A[i])*f}else{let th=Math.acos(Math.max(-1,Math.min(1,Math.abs(d)))),sn=Math.sin(th);
    if(sn<1e-6){for(let i=0;i<4;i++)A[i]+=s*(b[i]-A[i])*f}else{for(let i=0;i<4;i++)A[i]=A[i]*Math.sin((1-f)*th)/sn+s*b[i]*Math.sin(f*th)/sn}}
   let n=Math.sqrt(A[0]*A[0]+A[1]*A[1]+A[2]*A[2]+A[3]*A[3])||1;return[A[0]/n,A[1]/n,A[2]/n,A[3]/n]}
  function qmul(a,b){return[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]]}
  function qrot(a,ax,an){let s=Math.sin(an/2);return qmul(a,[ax[0]*s,ax[1]*s,ax[2]*s,Math.cos(an/2)])}
  function mix(A,B2,f){let O={};for(let K in A){let b=B2[K];if(!b)continue;let a=A[K];
   O[K]=a.length===4?qmix(a,b,f):a.map((v,i)=>v+(b[i]-v)*f)}return O}
  function build(Z,durMs,n,fn){if(B.actions.has(Z))return;P9F++;let times=[],Q={},PO={};
   for(let i=0;i<n;i++)times.push(+(durMs/1000*i/(n-1)).toFixed(5));
   for(let i=0;i<n;i++){let P=fn(i/(n-1),i);if(!P)continue;
    for(let K in P){let T2=K.endsWith(".position")?PO:Q;(T2[K]=T2[K]||[]).push(...P[K])}}
   let tr=[];for(let K in Q)tr.push(new TK(K,times,Q[K]));for(let K in PO)tr.push(new TK(K,times,PO[K]));
   if(!tr.length)return;
   let C2={name:"proc:"+Z,uuid:"proc-"+Z,duration:durMs/1000,tracks:tr};
   let BA=B.mixer.clipAction(C2);BA.setLoop(LOOP.has(Z)?Os:js),BA.clampWhenFinished=!LOOP.has(Z),B.actions.set(Z,BA)}
  let pIdle=pose("ground_fight_idle",.15),pFly=pose("grapple_flying_idle_loop",.3),pHurt=pose("hurt",.25),
      pDie=pose("die",1.85),pReach=pose("swing_first_start",.45),pIdle0=pose("idle",.1);
  if(!pIdle||!pHurt||!pDie||!pIdle0)return;
  build("cIdle",1000,31,(u)=>{let P={...pIdle};let K="Bip001_Pelvis.position";if(P[K]){let v=P[K].slice();v[1]+=0.022*Math.sin(2*Math.PI*u);P[K]=v}return P});
  build("cRun",533,17,(u)=>{let P=pose("run",u*0.6);if(!P)return P;let K="Bip001_Spine1.quaternion";if(P[K])P[K]=qrot(P[K],[1,0,0],.14);return P});
  build("cFloatIdle",2000,61,(u)=>{let P=pose("grapple_flying_idle_loop",u*0.667);if(!P)return P;let K="Bip001_Pelvis.position";if(P[K]){let v=P[K].slice();v[1]+=0.03*Math.sin(2*Math.PI*u*.5);P[K]=v}return P});
  build("cHurtLie",1067,33,(u)=>mix(pHurt,pDie,u<.33?0:(u-.33)/.67));
  build("cCarriedUp",2000,61,(u)=>u<.4?pIdle0:u<.7?mix(pIdle0,pReach,(u-.4)/.3):mix(pReach,pFly,(u-.7)/1.3));
  build("cTalk",3167,96,(u)=>{let P={...pIdle0};let K="Bip001_Head.quaternion";if(P[K])P[K]=qrot(P[K],[1,0,0],Math.sin(2*Math.PI*u*3)*.14);
   let K2="Bip001_Spine2.quaternion";if(P[K2])P[K2]=qrot(P[K2],[0,0,1],Math.sin(2*Math.PI*u*1.5)*.05);return P});
  console.log("[spiderman] P9 crossbank: "+(6-Math.min(P9F,6))+"/6 bank-backed (synthesis fallback: "+P9F+")");
 })();
 B.ready=!0,B.hide=[];
 g.root.traverse(Z=>{if(!(!Z.isMesh||Z.material?.isShaderMaterial)){for(let m=Z.parent;m;m=m.parent)if(m===A)return;B.hide.push(Z)}}),P(),M("idle",0)}
function I(){for(let[h,R]of B.actions)if(R===B.current)return h;return null}
function M(h,R=.14,N=1){let U=B.actions.get(h);if(!U)return;
 if(B.current===U){U.timeScale=N;return}
 U.reset(),U.enabled=!0,U.timeScale=N,B.current&&B.current!==U&&U.crossFadeFrom(B.current,R,!1),U.play(),B.current=U,LOOP.has(h)&&(B.base=h)}
function t(h,R=.08,N=1){let U=B.actions.get(h);(!U||B.current===U)||M(h,R,N)}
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
 for(let N=B.splats.length-1;N>=0;N--){let U=B.splats[N],H=U.life-=h;H<1.2&&(U.m.material.opacity=Math.max(0,H/1.2)*.95),H<=0&&(R?.remove(U.m),U.m.material.dispose(),B.splats.splice(N,1))}}
function P(){if(!B.ready||B.failed)return;let h=B.want&&!B.cutscene;for(let R of B.hide)R.visible=!h;A.visible=h}
let z=0;
function q(){g.root.traverse(h=>{if(!(!h.isMesh||h.material?.isShaderMaterial||h.userData.__spHidden)){for(let R=h.parent;R;R=R.parent)if(R===A)return;h.userData.__spHidden=!0,h.visible=!1,B.hide.push(h)}})}
/* --- v5 animMachine: complete TASM2 state selection ---------------------- */
function animMachine(U){
 if(!U)return"idle";
 let sw=U.sw||{},zp=U.zip||{},wl=U.wall||null;
 if(U.mode==="swing"){
  if(sw.quitT>0)return"swEnd";
  if(sw.t<(U.swStartD||.34))return sw.kind==="first"?"swFirst":sw.kind==="ground"?"swStartG":sw.kind==="groundUp"?"swStartGUp":
   sw.kind==="left"?"swStartL":sw.kind==="right"?"swStartR":sw.kind==="both"?"swBoth":
   sw.kind==="back"?"swBackSp":sw.kind==="para"?"swStartPara":
   sw.kind==="rh1"?"swRh1":sw.kind==="rh2"?"swRh2":sw.kind==="rh3"?"swRh3":sw.kind==="rh4"?"swRh4":"swStart";
  if(U.swDown)return U.speed<7&&((globalThis.__SPDUR||{}).swIdleDown||.8333)>(U.swDownT||0)?"swIdleDown":"swMoveDown";
  // v6.6 SS2.4-4: swVert is the HANG-ANGLE flag - it drives the dossier swing
  // locomotion ladder (swing_basic_idle at the slow vertical hang), NEVER the
  // StraightUp pull-up clips; swVert1/2 stay exclusive to the double-tap state
  if(U.swVert&&U.speed<7)return"swIdle";
  if(U.swRecT>0)return U.speed<7?"swMoveDown2Idle":"swHeadFix";
  if(U.vy<-9&&(U.vyPrev||0)>2.5)return"swMoveUpToDown";
  if(U.speed<7)return"swIdle";
  let J=U.vy||0;
  return J>2.6?(U.swVertAlt?"swUp2":"swUp"):J<-9?"swDown":U.speed>27?"swHead":"swLoop"}
 if(U.mode==="zip")return zp.endT>0?(zp.endK==="run"?"zip2Run":zp.endK==="crouch"?"zip2Cr":"zipLand"):zp.t<.3?(U.crouch?(zp.kind==="left"?"crZipL":zp.kind==="right"?"crZipR":"crZip2"):zp.kind==="twohands"?"zipCast2":zp.kind==="left"?"zipCastL":zp.kind==="right"?"zipCastR":zp.kind==="long"?"zipCastL2":"zipCast"):"zipFly";
  // wall states (crawl/run loops, catapult charge loop)
 if(wl&&wl.on){
  if(wl.charge>.04)return"catReady";
  if(wl.chargeStart)return"catGet";
  if(wl.mode==="run")return"wallRun";
  if(wl.climbT>0)return wl.climbN===4?"climb3b":"climb"+(wl.climbN||1);
  return wl.mvT>0?"wallWalk":"wallIdle"}
 // timed combat states
 if(U.stUpT>0)return U.stUpStage===2?"swVert2":"swVert1";
 if(U.finT>0){let s=U.finT,f=.95,D=globalThis.__SPDUR||{};return s>((D.fin1t2||3.4)+(D.fin2||2.17)+(D.fin3||1.87))/f?"fin1":s>((D.fin2||2.17)+(D.fin3||1.87))/f?"fin1t2":s>(D.fin3||1.87)/f?"fin2":"fin3"}
 if(U.ultT>0){let s=U.ultT,D=globalThis.__SPDUR||{},dz=k=>(D[k]||1.13)/1.12,du=(D.ult||4.83)/1.24,dz4=(D.z3||1.37)/1.12,dz3=(D.z2||1.13)/1.12,dz2=(D.z1t2||1.13)/1.12,dz1=(D.z1||1.13)/1.12;
  return s>dz1+dz2+dz3+dz4+du?"ultPre":s>dz1+dz2+dz3+dz4?"ult":s>dz2+dz3+dz4?"z1":s>dz3+dz4?"z1t2":s>dz4?"z2":"z3"}
 if(U.skillT>0){let s=U.skillT,D=globalThis.__SPDUR||{};return U.skillKind==="Heavy"?s>((D.heavy1t2||1.87)+(D.heavy||2.23))?"heavyA3t1":s>(D.heavy||2.23)?"heavy1t2":"heavy":U.skillKind==="Range"?s>(D.skillR2||1.33)?"skillR":U.skillAlt?"range3":"skillR2":U.skillKind==="Float"?s>((D.launcher||1.5)+(D.skillF||2.17))?"launcherS":s>(D.skillF||2.17)?"launcher":"skillF":U.skillKind==="Rush"?s>((D.skill2||2)+(D.skill2b||.37))?"skill1":s>(D.skill2b||.37)?"skill2":U.skillAlt?"skill2c":"skill2b":U.skillKind==="Twist"?"webTwist":U.skillKind==="Clap"?s>(D.clap2||1.37)?"clap1":"clap2":"skillH"}
 if(U.ctrT>0){let rgD=(globalThis.__SPDUR||{}).ctrRg2D||.3333;if(U.ctrRg&&U.ctrT<=rgD)return"ctrRg2D";return U.ctrT>(U.ctrPreD||1.06)?"preCt"+(U.ctrPre||"B"):"ctr"+(U.ctrDir||"F")}
 if(U.sealT>0)return U.sealKind||"sealHold";
 if(U.pullT>0)return U.pullT>.3?"wPull":"wPullLoop";
 if(U.pullFailT>0)return"wPullFail";
 if(U.airAtkT<=0&&U.comboT>0&&U.comboT<1.4&&!U.grounded&&(-U.vy)<7.5&&U.airT>.45)return"cFloatIdle";
 if(U.airAtkT>0&&!U.grounded){let s=U.airAtkT,D=globalThis.__SPDUR||{},
  // v6.5: MCCombat fb ladder (fb1->fb3->fb4->fb5->fb6 a/b) then MCAerialCombo attack01..05 + stormpunch_end (ch.6.3/9)
  fin=(U.airAlt?(D.airB1||1)+(D.airB1b||.47):(D.airA6||1.47)+(D.airA6b||.47)),f2=U.airAlt?(D.airB1b||.47):(D.airA6b||.47),
  a5=D.airA5||1.5333,a4=D.airA4||1.5333,a1=D.airA1||1.4333,aE=D.airE||.3333,
  k1=D.airAtk1||1.1,k2=D.airAtk2||1.9667,k3=D.airAtk3||1.3,k4=D.airAtk4||.8333,k5=D.airAtk5||1.5,ke=D.airAtk1e||1,
  K5=ke,K4=k5+K5,K3=k4+K4,K2=k3+K3,K1=k2+K2,K0=k1+K1,a6=fin-f2,
  afA5=K0+fin,afA4=a5+afA5,afA1=a4+afA4,afE=a1+afA1;
  return s>afE?"airE":s>afA1?"airA1":s>afA4?"airA4":s>afA5?"airA5":s>K0+a6?(U.airAlt?"airB1":"airA6"):s>K0?(U.airAlt?"airB1b":"airA6b"):s>K1?"airAtk1":s>K2?"airAtk2":s>K3?"airAtk3":s>K4?"airAtk4":s>K5?"airAtk5":"airAtk1e"}
 if(U.dodge&&U.dodge.t>0){let d=U.dodge.dir||"B";return d==="QL"?"qtRollL":d==="QR"?"qtRollR":d==="G"?"eleDodG":d==="A"?(U.grounded?"avoid":"airCtr"):"dodge"+d}
 if(U.attackT>0){
  if(U.atkKind==="far")return"farAtk";
  let n=Math.max(1,Math.min(7,U.combo||1));
  if(U.chainB>0){ // dodge->F: normalattack0X b-chain, transition clips between hits
   return n===1?(U.chainB===2?"b21":U.chainB===3?"b31":"b11"):
    n===2?(U.chainB===2?"b2t2":U.chainB===3?"b3t2":"b1t2"):
    n===3?(U.chainB===2?"b32":U.chainB===3?"b33b":"b22"):
    n===4?(U.chainB===2?"b23":U.chainB===3?"b24":"b2t3"):
    (U.chainB===2?"b42":U.chainB===3?"b43":"b33")}
  // v6.5: fixed ladder C1->C3->C4->C5->C6->C7 (dossier ch.6.1 - C2 is not a ladder link)
  let LN=[1,3,4,5,6,7];return"c"+LN[Math.min(6,n)-1]}
 if(U.shootT>0)return U.shootT<((globalThis.__SPDUR||{}).shootEnd||.13)?"shootEnd":"shoot";
 if(!U.grounded){
  if(U.dive||(-U.vy)>17)return"dive";
  if(U.highJump&&(U.vy||0)>1)return U.airT<.16?"jumpHighStart":"jumpHigh";
  if(U.airT>.45&&(U.vy||0)>3)return U.speed>6?"jumpRise":"jumpIdleRise";
  if((-U.vy)>7.5)return"fall";
  return U.airT<.45?(U.speedPrev>13?"jumpDeep":U.speedPrev>6.2?"jump":"jumpIdle"):"fall"}
 if(U.landT>0){if(U.landFloat)return U.landFloat===1?"airFall1":U.landFloat===2?"airFall2":"airFall";if(U.landRoll)return"roll";if(U.landDive)return"diveStraight";if(U.highJump)return"jumpHiEnd";if(U.landVy<-24&&!U.landRoll&&!U.landDive)return"cHurtLie";if(U.landVy<-17)return"landB";if(U.landVy<=-8.2&&U.speedPrev<9)return U.speedPrev<3?"jumpIdleEnd":"jumpEnd";return"landS"}
 if(U.jumpT<.34)return U.highJump?(U.jumpT<.16?"jumpHighStart":"jumpHigh"):U.speedPrev>13?"jumpDeep":U.speedPrev>6.2?"jump":"jumpIdle";
 if(U.moveT<.14)return U.speed<3.6?"walk":U.attackT<=0&&(U.comboT<1.4||U.comboT<4.5&&U.speed<.5&&U.grounded)?(U.speed>10.5?"cRun":"gRun"):"run";
 if(U.stoppedT<.3&&U.speedPrev>9)return"runStop";
 if((U.comboT<1.4||U.comboT<4.5&&U.speed<.5&&U.grounded)&&U.attackT<=0)return U.speed>6.5?(U.speed>10.5?"cRun":"gRun"):U.comboT>2.5?"cIdle":U.comboT>1.05&&U.speed<3.5?"gRun2I":"gFIdle";
 if(U.crouch)return"crIdle";
 return"idle"}
function tsFor(h,U){let R=1;
 if(h==="run")R=XA.clamp(.62+(U.speed||0)/24,.72,1.75);
 else if(h==="walk")R=.9;
 else if(h==="swLoop"||h==="swUp"||h==="swDown"||h==="swHead"||h==="swHeadDown"||h==="swMoveDown")R=XA.clamp(.8+(U.speed||0)/34,.85,1.6);
 else if(h==="swIdle")R=1;
 else if(h==="dive")R=1.25;
 else if(h==="fall")R=.75;
 else if(h==="zipFly")R=1.15;
 else if(h==="wallRun")R=XA.clamp(1+(U.speed||0)/24,1,1.5);
 else if(h==="wallWalk")R=1.05;
 else if(h==="fin1"||h==="fin1t2"||h==="fin2"||h==="fin3")R=.95;
 else if(h==="ult"||h==="ultPre")R=1.24;
 else if(h==="c7"||h==="fin3")R=.92;
 else if(h==="jumpDeep")R=1.05;
 else if(h==="gRun")R=XA.clamp(.7+(U.speed||0)/22,.8,1.5);
 else if(h==="swVert1"||h==="swVert2")R=.9;
 else if(h==="z1"||h==="z1t2"||h==="z2"||h==="z3")R=1.12;
 else if(h==="qtRollL"||h==="qtRollR"||h==="qtRoll")R=1.15;
 else if(h==="seal1"||h==="seal2"||h==="seal3")R=1;
 else if(h==="crIdle")R=.9;
 return R}
/* v6.5 anim LOD - Anim_FrameSkip_Distance/InSight/OutSight (dossier ch.3/12):
   distant characters animate at a reduced rate. Pure helper so the logic
   harness can verify the tiers without a renderer. */
function lodSkip(dist,frameN,D){D=D||(typeof globalThis<"u"?globalThis.__T2G:null);if(!D)return!1;
 if(dist>=(D.lodOutSight||64))return!0;
 if(dist>=(D.lodDistance||40))return (frameN&1)===1;
 return!1}
let y2=!1;
function l(h,R=0){R=Math.min(Math.max(R,0),.2);if(!y2){y2=!0,console.log("[spiderman] v6 first update, dt="+R)}
 if(!B.ready||!B.want)return;
 let N=h!=null&&h.assembly!=null&&h.assembly>=0;
 if(N!==B.cutscene&&(B.cutscene=N,P()),!B.cutscene&&(z=z+1&15)===0&&q(),B.cutscene||h&&h.statue){B.mixer&&B.mixer.update(R);return}
 // body-yaw counter-rotation: the host root (D.root) is rotated to the camera
 // yaw every frame, so Spider-Man's container cancels it and faces his OWN
 // heading. Reads the controller state nested in h.web.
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
 {let _lod=!1;try{let _c=lodCam();_c&&_c.position&&(_lod=lodSkip(_c.position.distanceTo(A.position),z))}catch(_e){}
  if(!(_lod&&(z&1)===1)){let H2=animMachine(U);
   if(B.ovT>0&&B.ov)t(B.ov,.07,B.ovTs||1);
   else M(H2,FADE[H2]||.12,tsFor(H2,U||{speed:0}))}}
 B.mixer.update(R)}
function lodCam(){if(B.cam)return B.cam;try{let U=g.root.parent;if(!U)return null;
 U.traverse(h=>{!B.cam&&h.isCamera&&(B.cam=h)})}catch(h){}return B.cam}
/* per-state crossfade table (TASM2: snappy combat, soft locomotion) */
var FADE={idle:.1,walk:.15,run:.13,runStop:.09,gFIdle:.1,
 jump:.08,jumpIdle:.1,jumpDeep:.08,jumpHigh:.1,fall:.14,dive:.08,
 landS:.08,landB:.06,roll:.05,diveStraight:.06,
 swLoop:.14,swUp:.14,swDown:.14,swHead:.16,swHeadDown:.12,swIdle:.18,swMoveDown:.12,
 swFirst:.1,swStart:.08,swStartG:.08,swStartGUp:.08,swStartL:.08,swStartR:.08,swRh1:.07,swRh2:.07,swRh3:.07,swRh4:.07,swBoth:.08,
 zipCast:.08,zipFly:.12,zipLand:.07,
 wallIdle:.12,wallWalk:.1,wallRun:.1,catReady:.1,
 c1:.06,c2:.06,c3:.06,c4:.06,c5:.06,c6:.06,c7:.05,
 b11:.06,b21:.06,b31:.06,fin1:.09,fin2:.08,fin3:.08,ult:.08,ultPre:.08,
 dodgeF:.06,dodgeB:.06,dodgeL:.06,dodgeR:.06,ctrF:.07,ctrB:.07,ctrL:.07,ctrR:.07,
 shoot:.08,turnL:.09,turnR:.09,hurt:.06,
 preCtB:.09,preCtBL:.09,preCtBR:.09,ctrBkFr:.07,ctrBkRg:.07,ctrFrRg:.07,ctrLRg:.07,ctrRRg:.07,
 entStart:.12,entKick:.09,avoid:.06,gRun:.14,gRun2I:.1,sw2AtkB:.08,sw2AtkL:.08,sw2AtkR:.08,
 seal1:.09,seal2:.08,seal3:.08,sealHold:.14,sealW1:.1,sealW2:.1,
 spFist:.07,spShield:.07,spFist2:.07,z1:.09,z1t2:.08,z2:.08,z3:.08,
 idle2NI:.14,idleTricky:.16,idle2I:.16,idle2Run:.12,farIn:.08,
 qtRoll:.07,qtRollL:.07,qtRollR:.07,clap1:.08,clap2:.08,airDodL:.07,airDodR:.07,
 airE:.08,airA1:.1,airA2:.09,airA3:.09,airA4:.09,airA5:.09,airA6:.1,airA6b:.06,airB1:.1,airB1b:.06,
 airCtr:.07,eleDodG:.08,catCance:.08,airQt:.09,
 die:.3,die2FI:.2,struggle:.2,struggleUp:.15,floatHurt:.08,
 swBackSp:.09,swHead2Out:.08,swStart2Head:.1,swStartPara:.1,swVert1:.16,swVert2:.16,
 jumpRise:.14,jumpIdleRise:.14,jumpHiEnd:.12,pkCar1:.08,pkCar2:.08,pkCar3:.08,pkRoof:.09,pkRoofStar:.09,runClimb:.08,
 zipGyroL:.12,zipGyroR:.12,zipRotL:.12,zipRotR:.12,zip2Cr:.1,zip2Run:.1,
 wRoofDnRun:.12,idle2Wall:.14,wPull:.08,wPullLoop:.1,wPullOK:.08,wPullFail:.1,
 skill1:.07,skill2:.06,skill2b:.06,skill2c:.06,skill2d:.06,skillR:.07,skillR2:.07,skillF:.08,skillH:.08,
 heavy:.08,heavyA3t1:.08,heavy1t2:.08,blow:.08,range3:.08,webTwist:.08,launcher:.08,launcherS:.09,
 punchA1:.07,punchA1t2:.08,kickA2t3:.08,kickA3t4:.08,holdB:.12,
 shootEnd:.09,jumpHighStart:.08,jumpEnd:.1,jumpIdleEnd:.1,
 climb1:.1,climb2:.1,climb3:.1,climb3b:.1,wWalk2Run:.12,wRun2Walk:.12,
 swUp2:.14,swHeadFix:.14,swIdleJump:.12,swIdleDown:.14,swMoveUpToDown:.12,swMoveDown2Idle:.16,
 hopL:.08,zipStep:.1,zipHand:.1,ovAirDive:.08,ovOutP1:.09,ovOutP2:.09,ovOutP3:.09,ovOutP4:.09,ovOutDive:.09,ovOutBack:.09,
 sign:.14,b1t2:.06,b22:.06,b2t3:.06,b2t2:.06,b32:.06,b23:.06,b24:.06,b33:.06,b3t2:.06,b33b:.06,b42:.06,b43:.06,
 ultHit1:.07,ultHit2:.07,ultHit3:.07,ultHit4:.07,ultHit5:.07,ultHit6:.07,catShoot:.08,catAir:.1,wJump:.08,wLeaveT:.08,wOut:.08,wGround:.08,
 swHedgehop:.1,ovQuit:.1,ovQuitFL:.09,ovQuitFR:.09,ovOut1:.09,ovOut2:.09,ovOut3:.09,ovOut4:.09,ovAirJump:.09,toWall:.1,hop:.08,
 airDash:.08,airDash2:.08,airFa1:.1,airFa2:.1,airFa3:.1,airFa4:.1,airFa5:.1,airAtk1:.08,airAtk1e:.09,airAtk2:.09,airAtk3:.09,airAtk4:.08,airAtk5:.09,
 airFall:.08,airFall1:.1,airFall2:.08,airCtr2:.07,airCtrB:.07,airGyro:.1,airE2:.08,
 crIdle:.14,crZipL:.07,crZipR:.07,crZip2:.07,catGet:.1,catShootS:.07,
 ctrRg2D:.06,preCtBB:.09,preCtBF:.09,entKickE:.1,entStartK:.09};
function L(h){if(B.want=!!h,!B.ready&&!B.failed&&!B.loading){B.loading=!0,D();return}P()}
return typeof globalThis<"u"&&(globalThis.__spidey={dump(){let h=globalThis.__SPD?globalThis.__SPD():null;
  return{ready:B.ready,failed:B.failed,cutscene:B.cutscene,want:B.want,clip:I(),clipTime:B.current?.time??0,base:B.base,ov:B.ov,ovT:+B.ovT.toFixed(2),rotY:+(A.rotation.y.toFixed(3)),
   mode:h?h.mode:"-",spider:h,swing:h?{on:h.swing,rope:+h.rope.toFixed(1),reel:h.swReel||0,stuck:h.swStuck||0}:null,zip:h?h.zip:null,wall:h?h.wall:null,
   shots:B.shots.length,splats:B.splats.length}},setClip(h){M(h,.05)},
  clips(){return{bank:Object.keys(CL).length,actions:B.actions.size}}}),{set:L,update:l,webShot:u,captureRest(){},get ready(){return B.ready}}}
