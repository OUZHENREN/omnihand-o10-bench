// 用 three.js 的数学类跑一遍和网页完全相同的 FK，验证 hand.json + 被动耦合
import * as THREE from 'three';
import fs from 'node:fs';

const hand = JSON.parse(fs.readFileSync('public/hand.json', 'utf8'));
const AX = { x: new THREE.Vector3(1,0,0), y: new THREE.Vector3(0,1,0), z: new THREE.Vector3(0,0,1) };
const urdfQuat = ([r,p,y]) => new THREE.Quaternion().setFromAxisAngle(AX.z,y)
  .multiply(new THREE.Quaternion().setFromAxisAngle(AX.y,p))
  .multiply(new THREE.Quaternion().setFromAxisAngle(AX.x,r));

const links = {}, joints = {}, rot = {};
for (const name of Object.keys(hand.links)) links[name] = new THREE.Object3D();
for (const j of hand.joints) {
  const o = new THREE.Object3D();
  o.position.fromArray(j.xyz);
  o.quaternion.copy(urdfQuat(j.rpy));
  const rn = new THREE.Object3D();
  o.add(rn); joints[j.name] = j; rot[j.name] = rn;
  links[j.parent].add(o); rn.add(links[j.child]);
}
const root = new THREE.Object3D(); root.add(links[hand.root]); root.updateMatrixWorld(true);

const axis = Object.fromEntries(hand.joints.map(j => [j.name, new THREE.Vector3().fromArray(j.axis).normalize()]));
const passive = new Set(hand.couplings.map(c => c.passive));
const polyval = (p, q) => p.reduceRight((a, c) => a * q + c, 0);
const clamp = (j, v) => Math.min(joints[j].upper, Math.max(joints[j].lower, v));

function setPose(pose) {
  for (const n of Object.keys(rot)) if (!passive.has(n)) rot[n].quaternion.identity();
  for (const [n, v] of Object.entries(pose)) rot[n].quaternion.setFromAxisAngle(axis[n], v);
  for (const c of hand.couplings) {
    const q = clamp(c.passive, polyval(c.poly, pose[c.driver] ?? 0));
    rot[c.passive].quaternion.setFromAxisAngle(axis[c.passive], q);
  }
  root.updateMatrixWorld(true);
}
const P = (l) => links[l].getWorldPosition(new THREE.Vector3()).multiplyScalar(1000);
const dist = (a, b) => a.distanceTo(b);

function report(name) {
  setPose(hand.presets[name]);
  const t = P(hand.tips.thumb), i = P(hand.tips.index), m = P(hand.tips.middle),
        r = P(hand.tips.ring), p = P(hand.tips.pinky);
  const f = (x, y) => dist(x, y).toFixed(1).padStart(6);
  console.log(`${name.padEnd(12)} 拇-食 ${f(t,i)} | 拇-中 ${f(t,m)} | 拇-无名 ${f(t,r)} | 拇-小 ${f(t,p)} | 食-中 ${f(i,m)} mm`);
  return { ti: dist(t, i), tr: dist(t, r), tp: dist(t, p) };
}

const out = {};
for (const n of Object.keys(hand.presets)) out[n] = report(n);

// 期望值由 MuJoCo(scene.xml) 同姿态逐位核对过，见 tests/test_webgui_export.py
const near = (v, want, tol) => Math.abs(v - want) <= tol;
const fails = [];
if (!near(out.open.ti, 197.8, 2)) fails.push(`open 拇指-食指=${out.open.ti.toFixed(1)}，应≈197.8`);
if (!near(out.pinch.ti, 35.9, 2)) fails.push(`pinch 拇指-食指=${out.pinch.ti.toFixed(1)}，应≈35.9`);
if (!near(out.peace_fit.tp, 21.3, 2)) fails.push(`peace_fit 拇指-小指=${out.peace_fit.tp.toFixed(1)}，应≈21.3`);
if (!near(out.index_thumb_pinch.ti, 1.8, 1.5)) fails.push(`食指捏 拇指-食指=${out.index_thumb_pinch.ti.toFixed(1)}，应≈1.8`);
console.log(fails.length ? '❌ ' + fails.join('；') : '✅ 与 MuJoCo 基准一致');
