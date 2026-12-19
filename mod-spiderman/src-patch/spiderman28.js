import * as T from 'three'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'

// Suit #28 v2 — Spider-Man with HIS OWN moves and powers.
//
// v1 retargeted the AEGIS procedural rig onto the character, which made him
// move (and fight) like the iron suit. v2 plays the character's OWN baked
// TASM2 animation clips (authored for this exact Biped skeleton — perfect
// rigging by construction) and adds his own powers:
//
//   - web-swing flight: while flying forward, a web is anchored to the city
//     (raycast via the game's own trace()), the velocity is bent around the
//     anchor (rope constraint + arc gravity) and released with a kick —
//     swinging arcs through the open world, alternating hands.
//   - web-shot: the pulse-fire branch spawns a web bolt + impact web splat
//     instead of the repulsor visuals (main.js routes suit 27 to hero.webShot).
//
// The model is placed once at bind time (pelvis aligned to the AEGIS hip,
// frozen local offset); every frame after that the clips own the body and the
// game owns the transform. Assets sit next to the HTML under spiderman/.

const BASE = 'spiderman/'
const V3 = T.Vector3
const UP = new V3(0, 1, 0)

const CLIPS = {
  idle: 'idle',
  walk: 'walk',
  run: 'run',
  jump: 'jump_from_idle_high',
  landSmall: 'parkour_land_small',
  landBig: 'parkour_land_big',
  swingLoop: 'swing_basic_headup',
  swingDown: 'swing_basic_headdown',
  swingDive: 'swing_dive',
  swingQuit: 'swing_quit',
  shoot: 'far_attack',
  combo: 'ground_fight_basic_attack_c1',
  combo2: 'ground_fight_basic_attack_c2',
  combo3: 'ground_fight_basic_attack_c3',
  signature: 'signature',
}
const LOOPS = new Set(['idle', 'walk', 'run', 'swingLoop', 'swingDown'])
const DIVE_LOOPS = new Set(['swingDive']) // authored cycle, repeat while diving

export function createSpiderman({rig}) {
  const group = new T.Group()
  group.name = 'SpiderMan'
  group.visible = false
  rig.root.add(group)

  const S = {
    flags: {trace: true, line: true, kick: true}, // probe bisect switches
    ready: false, failed: false, want: false, loading: false, cutscene: false,
    mixer: null, actions: new Map(), current: null, base: 'idle',
    model: null, hands: [], bySide: [null, null],
    offset: new V3(), restX: 0,
    hide: [],
    // swing
    swing: {phase: 'none', anchor: new V3(), rope: 0, cool: 0, t: 0, side: 0,
            fwd: new V3(), line: null, head: null, dot: null},
    // web shots / splats
    shots: [], splats: [],
    lastFire: 0, prevGrounded: true, prevVy: 0,
  }
  const tmpA = new V3(), tmpB = new V3(), tmpC = new V3()

  // ---------------------------------------------------------------- load --
  function load() {
    const T0 = performance.now()
    const log = m => console.log(`[spiderman] +${(performance.now() - T0 | 0)}ms ${m}`)
    log('load start')
    fetch(BASE + 'spiderman-animations.gltf')
      .then(r => { if (!r.ok) throw new Error('gltf HTTP ' + r.status); return r.json() })
      .then(json => {
        log('json fetched ' + json.animations.length + ' clips')
        // Keep only the clips this mod drives; parsing 403 clips costs seconds.
        const keep = new Set(Object.values(CLIPS))
        json.animations = (json.animations || []).filter(a => keep.has(a.name))
        log('filtered to ' + json.animations.length + ' clips, parsing')
        return new Promise((resolve, reject) =>
          new GLTFLoader().parse(json, BASE, gl => { log('gltf parsed'); resolve(gl) }, reject))
      })
      .then(gltf => { log('binding'); bind(gltf); log('bound, ready') })
      .catch(err => {
        S.failed = true
        console.warn('[spiderman] load failed, procedural suit stays:', err)
      })
  }

  function bind(gltf) {
    const model = gltf.scene
    S.model = model
    model.rotation.y = Math.PI // glTF Biped faces +Z; the AEGIS pilot faces -Z
    group.add(model)
    model.updateMatrixWorld(true)

    const bones = new Map()
    model.traverse(o => { if (o.isBone) bones.set(o.name, o) })

    // Place the character so its pelvis sits at the AEGIS hip (frozen local
    // offset; from here on the clips own the body, the game owns the root).
    rig.root.updateMatrixWorld(true)
    const inv = rig.root.matrixWorld.clone().invert()
    const pelvis = bones.get('Bip001_Pelvis')
    const pv = pelvis.getWorldPosition(new V3()).applyMatrix4(inv)
    const hv = rig.hip.getWorldPosition(new V3()).applyMatrix4(inv)
    group.position.copy(tmpA.copy(pv).sub(hv))

    // Hands for the web line; resolve L/R by rest x position (mirrored rigs
    // need not follow any naming convention).
    const handL = bones.get('Bip001_L_Hand'), handR = bones.get('Bip001_R_Hand')
    S.hands = [handL, handR].filter(Boolean)
    if (S.hands.length === 2) {
      const lx = handL.getWorldPosition(new V3()).applyMatrix4(inv).x
      const rx = handR.getWorldPosition(new V3()).applyMatrix4(inv).x
      S.bySide[lx <= rx ? 0 : 1] = handL
      S.bySide[lx <= rx ? 1 : 0] = handR
    } else S.bySide = S.hands.length ? [S.hands[0], S.hands[0]] : [null, null]

    // --- clips: mixer + prebuilt actions --------------------------------
    S.mixer = new T.AnimationMixer(model)
    for (const [key, name] of Object.entries(CLIPS)) {
      const clip = T.AnimationClip.findByName(gltf.animations || [], name)
      if (!clip) continue
      const a = S.mixer.clipAction(clip)
      a.setLoop(LOOPS.has(key) || DIVE_LOOPS.has(key) ? T.LoopRepeat : T.LoopOnce)
      a.clampWhenFinished = !LOOPS.has(key) && !DIVE_LOOPS.has(key)
      S.actions.set(key, a)
    }
    S.mixer.addEventListener('finished', () => {
      if (S.current && !LOOPS.has(currentKey())) play(S.base, .18)
    })

    // Hide the procedural armour meshes (the suit-up cutscene keeps them so
    // the plates land on a body; the real character appears when it ends).
    S.ready = true
    S.hide = []
    rig.root.traverse(o => {
      if (!o.isMesh || o.material?.isShaderMaterial) return
      for (let p = o.parent; p; p = p.parent) if (p === group) return
      S.hide.push(o)
    })
    applyVisibility()
    play('idle', 0)
  }

  // ------------------------------------------------------------- clips ----
  function currentKey() {
    for (const [k, a] of S.actions) if (a === S.current) return k
    return null
  }
  function play(key, fade = .14, ts = 1) {
    const a = S.actions.get(key)
    if (!a) return
    if (S.current === a) { a.timeScale = ts; return }
    a.reset()
    a.enabled = true
    a.timeScale = ts
    if (S.current && S.current !== a && S.current.isRunning())
      a.crossFadeFrom(S.current, fade, true)
    a.play()
    S.current = a
    if (LOOPS.has(key)) S.base = key
  }
  function oneShot(key, fade = .08) {
    const a = S.actions.get(key)
    if (!a) return
    if (S.current === a && a.isRunning()) return // let the current one finish
    play(key, fade)
  }

  function pickClip(state) {
    const a = state.action
    if (state.showcase || state.statue) return ['idle', 1]
    if (a === 'pulse' || a === 'beam' || a === 'flame' || state.fire > .12)
      return null // one-shot handled on the fire edge below
    if (a === 'sweep' || a === 'chest' || a === 'salvo') return ['combo', 1.1]
    if (state.fly > .5) {
      if (S.swing.phase === 'swing' && state.vy < -9) return ['swingDown', 1]
      if (S.swing.phase === 'swing') return ['swingLoop', 1]
      if (state.dive > .5) return ['swingDive', 1]
      if (state.vy < -13) return ['swingDown', 1]
      return ['swingLoop', 1]
    }
    if (!state.grounded) {
      if (state.vy > 3.5) return ['jump', 1.1]
      return ['swingDown', .9]
    }
    if ((state.run || 0) > .08) {
      const sp = Math.min(state.speed || 0, 18)
      return ['run', T.MathUtils.clamp(.75 + sp / 22, .8, 1.7)]
    }
    return ['idle', 1]
  }

  // ---------------------------------------------------------- web swing ---
  function ensureLine(ctx) {
    const W = S.swing
    if (!W.line) {
      const g = new T.BufferGeometry()
      g.setAttribute('position', new T.BufferAttribute(new Float32Array(6), 3))
      W.line = new T.Line(g, new T.LineBasicMaterial({
        color: 0xf2f6ff, transparent: true, opacity: .92, depthWrite: false}))
      W.line.frustumCulled = false
      W.head = new T.Mesh(new T.SphereGeometry(.09, 8, 8),
        new T.MeshBasicMaterial({color: 0xffffff, depthWrite: false}))
      W.head.frustumCulled = false
    }
    const parent = rig.root.parent
    if (parent && W.line.parent !== parent) {
      parent.add(W.line); parent.add(W.head)
    }
    W.line.visible = W.head.visible = true
  }
  function hideLine() {
    const W = S.swing
    if (W.line) W.line.visible = W.head.visible = false
  }
  function drawLine(from) {
    const W = S.swing
    if (!W.line?.visible) return
    const p = W.line.geometry.attributes.position
    p.setXYZ(0, from.x, from.y, from.z)
    p.setXYZ(1, W.anchor.x, W.anchor.y, W.anchor.z)
    p.needsUpdate = true
    W.head.position.copy(W.anchor)
  }
  function releaseSwing(ctx, kick) {
    const W = S.swing
    if (kick) {
      ctx.vel.addScaledVector(W.fwd, 7.5)
      ctx.vel.y += 5.4
      oneShot('swingQuit', .1)
    }
    W.phase = 'quit'; W.t = .42; W.cool = .4
    hideLine()
  }
  function swingStep(dt, state) {
    const W = S.swing
    const ctx = state.web
    W.cool -= dt
    if (!ctx) { if (W.phase !== 'none') { W.phase = 'none'; hideLine() } return }

    // physics safety: the game integrates ctx.vel next frame — keep it sane
    if (!Number.isFinite(ctx.vel.x + ctx.vel.y + ctx.vel.z))
      ctx.vel.copy(ctx.heading).multiplyScalar(12).setY(2)
    if (ctx.vel.lengthSq() > 8100) ctx.vel.setLength(90)

    if (W.phase === 'none') {
      if (ctx.forward > 0 && ctx.vel.length() > 10 && W.cool <= 0 && S.flags.trace) {
        tmpA.copy(ctx.pos); tmpA.y += 1.7                       // hand-ish origin
        tmpB.copy(ctx.heading).addScaledVector(UP, .85).normalize()
        const hit = ctx.traceWeb(tmpA, tmpB, 130)
        if (hit && hit.point.y > ctx.pos.y + 4) {
          W.phase = 'swing'; W.t = 0
          W.anchor.copy(hit.point)
          W.rope = tmpA.distanceTo(hit.point)
          W.fwd.copy(ctx.heading)
          W.side = (W.side + 1) % 2
          if (S.flags.line) ensureLine(ctx)
          if (S.flags.kick) ctx.vel.addScaledVector(W.fwd, 3.2) // grab pull
        } else W.cool = .3
      }
    } else if (W.phase === 'swing') {
      W.t += dt
      if (!ctx || state.fly < .5 || state.grounded) { releaseSwing(ctx, false); return }
      // rope constraint: kill the outward radial velocity (soft)
      tmpA.copy(ctx.pos).sub(W.anchor)                          // anchor->player
      const dist = tmpA.length()
      tmpA.divideScalar(dist || 1)
      const outward = ctx.vel.dot(tmpA)
      if (outward > .4) ctx.vel.addScaledVector(tmpA, -outward * .92)
      // arc gravity: the dip that makes it read as a swing
      ctx.vel.y -= 13.5 * dt
      // passed under the anchor -> release with the kick
      if (tmpB.copy(ctx.pos).sub(W.anchor).dot(W.fwd) > 0 && dist < W.rope * .95)
        releaseSwing(ctx, true)
      else if (dist > W.rope * 1.22 || W.t > 2.7) releaseSwing(ctx, true)
    } else { // quit
      W.t -= dt
      if (W.t <= 0) W.phase = 'none'
    }
    // body lean into the arc + web line
    if (W.phase === 'swing') {
      const hand = S.bySide[W.side]
      if (S.flags.line) drawLine(hand ? hand.getWorldPosition(tmpC) : tmpC.copy(ctx.pos).setY(ctx.pos.y + 1.4))
      const targetLean = .5 + T.MathUtils.clamp(-state.vy * .012, -.35, .45)
      group.rotation.x += (targetLean - group.rotation.x) * (1 - Math.exp(-9 * dt))
      group.rotation.z += ((W.side ? .14 : -.14) - group.rotation.z) * (1 - Math.exp(-6 * dt))
    } else {
      group.rotation.x += (0 - group.rotation.x) * (1 - Math.exp(-7 * dt))
      group.rotation.z += (0 - group.rotation.z) * (1 - Math.exp(-7 * dt))
    }
  }

  // ------------------------------------------------------- web shots ------
  function webTexture() {
    if (webTexture.c) return webTexture.c
    const c = document.createElement('canvas')
    c.width = c.height = 128
    const x = c.getContext('2d')
    x.strokeStyle = '#eef2ff'
    x.lineWidth = 2.2
    for (let i = 0; i < 8; i++) {
      const a = i * Math.PI / 4
      x.beginPath(); x.moveTo(64, 64)
      x.lineTo(64 + Math.cos(a) * 62, 64 + Math.sin(a) * 62); x.stroke()
    }
    x.lineWidth = 1.5
    for (const r of [16, 30, 44, 58]) {
      x.beginPath()
      for (let i = 0; i <= 8; i++) {
        const a = i * Math.PI / 4
        const px = 64 + Math.cos(a) * r, py = 64 + Math.sin(a) * r
        i ? x.lineTo(px, py) : x.moveTo(px, py)
      }
      x.stroke()
    }
    webTexture.c = new T.CanvasTexture(c)
    return webTexture.c
  }
  const boltGeo = new T.CapsuleGeometry(.055, 1.15, 3, 8)
  boltGeo.rotateX(Math.PI / 2) // orient +Z as travel axis
  const boltMat = new T.MeshBasicMaterial({color: 0xf4f7ff, transparent: true, opacity: .95})
  const splatGeo = new T.PlaneGeometry(1.9, 1.9)
  function webShot(from, target, hasHit) {
    if (!S.ready) return
    const parent = rig.root.parent
    if (!parent) return
    const m = new T.Mesh(boltGeo, boltMat.clone())
    m.position.copy(from)
    m.lookAt(target)
    m.frustumCulled = false
    parent.add(m)
    S.shots.push({m, dir: tmpA.copy(target).sub(from).normalize().clone(),
                  left: from.distanceTo(target), at: target.clone(),
                  normal: hasHit ? null : UP.clone()})
  }
  function stepShots(dt) {
    const parent = rig.root.parent
    for (let i = S.shots.length - 1; i >= 0; i--) {
      const s = S.shots[i]
      const step = 150 * dt
      s.left -= step
      s.m.position.addScaledVector(s.dir, step)
      if (s.left <= 0) {
        // impact: web splat oriented to the surface
        if (parent) {
          const n = s.normal || s.dir.clone().negate()
          const splat = new T.Mesh(splatGeo, new T.MeshBasicMaterial({
            map: webTexture(), transparent: true, opacity: .95,
            depthWrite: false, side: T.DoubleSide,
            polygonOffset: true, polygonOffsetFactor: -2}))
          splat.position.copy(s.at).addScaledVector(n, .06)
          splat.lookAt(tmpA.copy(splat.position).add(n))
          splat.scale.setScalar(.7 + Math.random() * .5)
          splat.frustumCulled = false
          parent.add(splat)
          S.splats.push({m: splat, life: 5.5})
        }
        parent.remove(s.m); s.m.material.dispose()
        S.shots.splice(i, 1)
      }
    }
    for (let i = S.splats.length - 1; i >= 0; i--) {
      const s = S.splats[i]
      s.life -= dt
      if (s.life < 1.2) s.m.material.opacity = Math.max(0, s.life / 1.2) * .95
      if (s.life <= 0) {
        parent?.remove(s.m); s.m.material.dispose()
        S.splats.splice(i, 1)
      }
    }
  }

  // -------------------------------------------------------- visibility ----
  function applyVisibility() {
    if (!S.ready || S.failed) return
    const showModel = S.want && !S.cutscene
    for (const m of S.hide) m.visible = !showModel
    group.visible = showModel
  }
  let sweep = 0
  function sweepHide() {
    rig.root.traverse(o => {
      if (!o.isMesh || o.material?.isShaderMaterial || o.userData.__spHidden) return
      for (let p = o.parent; p; p = p.parent) if (p === group) return
      o.userData.__spHidden = true
      o.visible = false
      S.hide.push(o)
    })
  }

  // ------------------------------------------------------------- update ---
  let firstLogged = false
  function update(state, dt = 0) {
    if (!firstLogged) { firstLogged = true; console.log('[spiderman] first update with state, dt=' + dt) }
    if (!S.ready || !S.want || !state) return
    const cutscene = state.assembly != null && state.assembly >= 0
    if (cutscene !== S.cutscene) { S.cutscene = cutscene; applyVisibility() }
    if (!S.cutscene && ((sweep = (sweep + 1) & 15)) === 0) sweepHide()
    if (S.cutscene || state.statue) return

    swingStep(dt, state)
    stepShots(dt)

    // fire edge -> web-shoot pose + bolt comes from main via hero.webShot
    const firing = state.action === 'pulse' || state.action === 'beam' ||
                   state.action === 'flame' || state.fire > .12
    if (firing && S.lastFire <= .12 && S.swing.phase !== 'swing')
      oneShot('shoot', .07)
    S.lastFire = firing ? 1 : 0

    if (S.swing.phase !== 'swing' && !firing) {
      const [key, ts] = pickClip(state) || [null, 1]
      if (key) play(key, .16, ts)
    }
    // landing read: air -> ground with speed
    if (!S.prevGrounded && state.grounded && S.prevVy < -13 && S.swing.phase !== 'swing')
      oneShot((S.prevVy < -26 ? 'landBig' : 'landSmall'), .06)
    S.prevGrounded = !!state.grounded
    S.prevVy = state.vy || 0

    S.mixer.update(dt)
  }

  function set(on) {
    S.want = !!on
    if (!S.ready && !S.failed && !S.loading) { S.loading = true; load(); return }
    applyVisibility()
  }

  // Probe-only debug handle (harmless in production; used by headless gates).
  if (typeof globalThis !== 'undefined') globalThis.__spidey = {
    flags: S.flags,
    dump() {
      return {
        ready: S.ready, failed: S.failed,
        clip: currentKey(), clipTime: S.current?.time ?? 0,
        base: S.base,
        swing: {phase: S.swing.phase, anchor: S.swing.anchor.toArray(),
                rope: S.swing.rope, side: S.swing.side, cool: +S.swing.cool.toFixed(2)},
        shots: S.shots.length, splats: S.splats.length,
        groupLocal: group.position.toArray(),
        groupRotX: +group.rotation.x.toFixed(3),
      }
    },
    setClip(name) { play(name, .05) },
  }

  return { set, update, webShot, captureRest() {}, get ready() { return S.ready } }
}
