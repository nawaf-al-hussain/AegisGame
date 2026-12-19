#!/usr/bin/env node
/* debug: why does the low-anchor cast not set the swFail overlay */
"use strict";
const fs = require("fs");
const src = fs.readFileSync("/home/z/my-project/AegisGame/scripts/spider_v5_unittest.js", "utf8");
const head = src.split("/* ================= TESTS ================= */")[0];
const harness = new module.constructor("harness");
harness._compile(head + `
;globalThis.__X = { resetState, step, C, G, V3, ray, KEYS };
`, "harness.js");
harness.require;
require; // noop
const X = globalThis.__X;
const { resetState, step, C, G, V3, ray } = X;

resetState(); G.b = false; C.SP.lmb = true;
ray({ at: 5, normal: new V3(0, -1, 0) });
step();
console.log("step1: attached:", C.SP.sw.attached, "ov:", C.SP.ov, "ovT:", +C.SP.ovT.toFixed(2),
  "swCool:", +C.SP.sw.cool.toFixed(2), "wallOn:", C.SP.wall.on, "ovCool:", +C.SP.ovCool.toFixed(2),
  "webCastT:", +C.SP.webCastT.toFixed(3));
step();
console.log("step2: attached:", C.SP.sw.attached, "ov:", C.SP.ov, "ovT:", +C.SP.ovT.toFixed(2), "wallOn:", C.SP.wall.on);
