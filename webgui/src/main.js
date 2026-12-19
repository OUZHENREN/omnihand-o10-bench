// O10 手势台 · M1：本地 three.js 预览 + 滑条 + 批量输入 + 指尖距离
// 数据来自 scripts/export_hand_web.py 生成的 public/hand.json（官方 URDF/MJCF 导出）

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';

const DEG = 180 / Math.PI;
const RAD = Math.PI / 180;
const AXIS_X = new THREE.Vector3(1, 0, 0);
const AXIS_Y = new THREE.Vector3(0, 1, 0);
const AXIS_Z = new THREE.Vector3(0, 0, 1);

const $ = (id) => document.getElementById(id);

let hand = null;
let renderer = null;
let scene = null;
let camera = null;
let controls = null;
let rootObj = null;
let frame = 0;

const linkObjs = {};   // link 名 -> Object3D（该 link 的坐标系）
const jointNodes = {}; // joint 名 -> 绕轴旋转的 Object3D
const jointInfo = {};  // joint 名 -> URDF 定义
const axisVec = {};    // joint 名 -> 归一化轴
const cur = {};        // 当前角（rad，视觉平滑用）
const tgt = {};        // 目标角（rad）
const selected = new Set();
const fingerColor = {};
const rowRefs = {};    // joint 名 -> { slider, num, box }
const tipMeta = {};    // 手指 -> 指尖 anchor（算间距用）

main().catch((err) => showFatal(err));

async function main() {
  const res = await fetch('./hand.json');
  if (!res.ok) throw new Error(`hand.json 加载失败：HTTP ${res.status}`);
  hand = await res.json();

  for (const f of hand.fingers) fingerColor[f.key] = f.color;
  for (const j of hand.joints) jointInfo[j.name] = j;

  buildScene();
  await loadMeshes();
  buildUI();
  setView('iso');
  $('loading').remove();
  animate();
}

// ---------- 3D ----------

function buildScene() {
  const host = $('viewer');
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  } catch (e) {
    throw new Error('这个浏览器没有可用的 WebGL，无法显示 3D。请用 Chrome/Edge 打开。');
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(host.clientWidth, host.clientHeight);
  host.appendChild(renderer.domElement);

  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(35, host.clientWidth / host.clientHeight, 0.005, 20);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.minDistance = 0.08;
  controls.maxDistance = 1.6;

  scene.add(new THREE.HemisphereLight(0xbcd4ff, 0x1a2030, 1.1));
  const key = new THREE.DirectionalLight(0xffffff, 1.5);
  key.position.set(0.4, -0.5, 0.6);
  scene.add(key);
  const fill = new THREE.DirectionalLight(0x9fb6ff, 0.6);
  fill.position.set(-0.5, 0.4, 0.1);
  scene.add(fill);
  const rim = new THREE.DirectionalLight(0xffffff, 0.5);
  rim.position.set(0, 0.6, -0.5);
  scene.add(rim);

  // 关节层级
  for (const name of Object.keys(hand.links)) linkObjs[name] = new THREE.Group();
  for (const j of hand.joints) {
    const originNode = new THREE.Group();
    originNode.position.fromArray(j.xyz);
    originNode.quaternion.copy(urdfQuat(j.rpy));

    const rotNode = new THREE.Group();
    originNode.add(rotNode);

    jointNodes[j.name] = rotNode;
    axisVec[j.name] = new THREE.Vector3().fromArray(j.axis).normalize();
    cur[j.name] = 0;
    tgt[j.name] = 0;

    linkObjs[j.parent].add(originNode);
    rotNode.add(linkObjs[j.child]);
  }

  rootObj = new THREE.Group();
  rootObj.add(linkObjs[hand.root]);
  scene.add(rootObj);

  window.addEventListener('resize', onResize);
}

function onResize() {
  const host = $('viewer');
  camera.aspect = host.clientWidth / host.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(host.clientWidth, host.clientHeight);
}

async function loadMeshes() {
  const loader = new STLLoader();
  const mat = new THREE.MeshStandardMaterial({
    color: 0x99a3b5,
    metalness: 0.45,
    roughness: 0.42,
  });
  const jobs = [];
  for (const [name, link] of Object.entries(hand.links)) {
    if (!link.mesh) continue;
    jobs.push(
      loader.loadAsync(`./meshes/${link.mesh}`).then((geo) => {
        geo.computeVertexNormals();
        const mesh = new THREE.Mesh(geo, mat);
        mesh.position.fromArray(link.xyz);
        mesh.quaternion.copy(urdfQuat(link.rpy));
        mesh.scale.fromArray(link.scale);
        linkObjs[name].add(mesh);
      })
    );
  }
  // 指尖小球：按手指配色，方便看"捏合"
  for (const [key, tipLink] of Object.entries(hand.tips)) {
    const color = new THREE.Color(fingerColor[key] || '#ffffff');
    const ball = new THREE.Mesh(
      new THREE.SphereGeometry(0.0032, 20, 16),
      new THREE.MeshStandardMaterial({ color, emissive: color.clone().multiplyScalar(0.25), roughness: 0.35 })
    );
    const anchor = new THREE.Group();
    anchor.add(ball);
    linkObjs[tipLink].add(anchor);
    tipMeta[key] = anchor;
  }
  await Promise.all(jobs);
}

// URDF 的 rpy 是定轴 roll→pitch→yaw，等价 R = Rz(yaw)·Ry(pitch)·Rx(roll)
function urdfQuat(rpy) {
  const [r, p, y] = rpy || [0, 0, 0];
  const q = new THREE.Quaternion().setFromAxisAngle(AXIS_Z, y);
  q.multiply(new THREE.Quaternion().setFromAxisAngle(AXIS_Y, p));
  q.multiply(new THREE.Quaternion().setFromAxisAngle(AXIS_X, r));
  return q;
}

function setView(kind) {
  const box = new THREE.Box3().setFromObject(rootObj);
  if (box.isEmpty()) return;
  const center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3()).length();

  // 手的朝向：手指沿 +Z，拇指在 +Y，掌心朝 -X
  const dirs = {
    iso: new THREE.Vector3(-1.0, -0.75, 0.55),
    palm: new THREE.Vector3(-1.0, 0.02, 0.16),
    side: new THREE.Vector3(0.04, 1.0, 0.14),
  };
  const dir = (dirs[kind] || dirs.iso).clone().normalize().multiplyScalar(size * 1.25);
  camera.position.copy(center).add(dir);
  controls.target.copy(center);
  controls.update();

  document.querySelectorAll('.viewbtn').forEach((b) => {
    b.classList.toggle('is-on', b.dataset.view === kind);
  });
}

// ---------- 关节控制 ----------

function clampJoint(name, rad) {
  const j = jointInfo[name];
  return Math.min(j.upper, Math.max(j.lower, rad));
}

function setJoint(name, rad, instant = false) {
  if (!(name in tgt)) return;
  const v = clampJoint(name, rad);
  tgt[name] = v;
  if (instant) cur[name] = v;
  syncRow(name);
}

function applyPose(pose, animate = true) {
  for (const [name, rad] of Object.entries(pose)) setJoint(name, rad, !animate);
}

function nudgeSelected(deltaDeg) {
  if (!deltaDeg) return;
  for (const name of selected) setJoint(name, cur[name] + deltaDeg * RAD, true);
}

// ---------- UI ----------

const PRESET_ZH = {
  open: '全伸',
  pre_grasp: '预抓握',
  pinch: '对捏',
  power: '包握',
  fist: '握拳',
  index_thumb_pinch: '食指捏',
  peace: '比耶',
  peace_tight: '比耶·紧',
  peace_fit: '比耶·贴合',
};

function buildUI() {
  // 预设
  const presetBox = $('presets');
  for (const name of Object.keys(hand.presets)) {
    const b = document.createElement('button');
    b.className = 'preset';
    b.innerHTML = `${PRESET_ZH[name] || name}<small>${name}</small>`;
    b.onclick = () => applyPose(hand.presets[name], true);
    presetBox.appendChild(b);
  }

  const activeCount = hand.active_joints.length;
  $('joint-count').textContent = `${activeCount} 主动 / ${hand.joints.length - countFixed()} 可动`;

  // 每根手指
  const box = $('fingers');
  for (const f of hand.fingers) {
    const wrap = document.createElement('div');
    wrap.className = 'finger';

    const head = document.createElement('div');
    head.className = 'finger-head';
    const acts = f.joints.filter((n) => jointInfo[n].active).length;
    head.innerHTML = `
      <span class="swatch" style="background:${f.color}"></span>
      <span class="name">${f.name}</span>
      <span class="acts">${acts} 主动 / ${f.joints.length} 关节</span>`;
    const reset = document.createElement('button');
    reset.className = 'btn sm reset';
    reset.textContent = '整指归零';
    reset.onclick = () => f.joints.forEach((n) => setJoint(n, 0, true));
    head.appendChild(reset);
    wrap.appendChild(head);

    for (const name of f.joints) {
      const j = jointInfo[name];
      const row = document.createElement('div');
      row.className = 'jrow' + (j.active ? '' : ' passive');

      const cb = document.createElement('input');
      cb.type = 'checkbox';
      cb.disabled = !j.active;
      cb.onchange = () => (cb.checked ? selected.add(name) : selected.delete(name));

      const lab = document.createElement('span');
      lab.className = 'jlabel';
      lab.textContent = j.label || j.name;
      lab.title = j.name;

      const slider = document.createElement('input');
      slider.type = 'range';
      slider.min = (j.lower * DEG).toFixed(1);
      slider.max = (j.upper * DEG).toFixed(1);
      slider.step = '1';
      slider.value = '0';
      slider.disabled = !j.active;
      slider.style.accentColor = f.color;
      slider.oninput = () => setJoint(name, +slider.value * RAD, true);

      const num = document.createElement('input');
      num.type = 'number';
      num.className = 'val';
      num.step = '1';
      num.value = '0';
      num.disabled = !j.active;
      num.onchange = () => {
        const v = Number(num.value);
        if (Number.isFinite(v)) setJoint(name, v * RAD, true);
      };

      row.append(cb, lab, slider, num);
      wrap.appendChild(row);
      rowRefs[name] = { slider, num, box: cb };
    }
    box.appendChild(wrap);
  }

  // 批量输入
  $('batch-copy').onclick = () => {
    $('batch').value = hand.active_joints
      .map((n) => (cur[n] * DEG).toFixed(1))
      .join(' ');
    msg('');
  };
  $('batch-apply').onclick = () => {
    const nums = $('batch').value
      .replace(/[,，]/g, ' ')
      .trim()
      .split(/\s+/)
      .filter(Boolean)
      .map(Number);
    if (nums.length !== hand.active_joints.length) {
      msg(`需要 ${hand.active_joints.length} 个数，收到 ${nums.length} 个`, true);
      return;
    }
    if (nums.some((v) => !Number.isFinite(v))) {
      msg('有无法识别的数字', true);
      return;
    }
    hand.active_joints.forEach((n, i) => setJoint(n, nums[i] * RAD, true));
    msg('已同步');
  };

  // 联动
  $('sel-all').onclick = () => {
    for (const n of hand.active_joints) {
      selected.add(n);
      if (rowRefs[n]) rowRefs[n].box.checked = true;
    }
  };
  $('sel-none').onclick = () => {
    selected.clear();
    for (const n of hand.active_joints) if (rowRefs[n]) rowRefs[n].box.checked = false;
  };
  $('nudge').oninput = () => ($('nudge-val').textContent = `${$('nudge').value}°`);
  $('nudge-apply').onclick = () => nudgeSelected(Number($('nudge').value));

  // 视角
  document.querySelectorAll('.viewbtn').forEach((b) => {
    b.onclick = () => setView(b.dataset.view);
  });
}

function countFixed() {
  return hand.joints.filter((j) => j.type === 'fixed').length;
}

function syncRow(name) {
  const r = rowRefs[name];
  if (!r) return;
  const v = (cur[name] * DEG).toFixed(1);
  if (document.activeElement !== r.num) r.num.value = v;
  r.slider.value = String(Number(v));
}

function msg(text, isErr = false) {
  const m = $('batch-msg');
  m.textContent = text;
  m.className = 'msg' + (isErr ? ' err' : '');
  if (text) setTimeout(() => (m.textContent = ''), 2500);
}

// ---------- 循环 ----------

function animate() {
  requestAnimationFrame(animate);

  for (const name in jointNodes) {
    const c = cur[name];
    const t = tgt[name];
    const next = Math.abs(t - c) > 1e-4 ? c + (t - c) * 0.22 : t;
    cur[name] = next;
    jointNodes[name].quaternion.setFromAxisAngle(axisVec[name], next);
  }

  controls.update();
  renderer.render(scene, camera);

  if (++frame % 4 === 0) updateDistances();
}

const _p1 = new THREE.Vector3();
const _p2 = new THREE.Vector3();

function updateDistances() {
  const t = tipMeta.thumb;
  const i = tipMeta.index;
  const p = tipMeta.pinky;
  if (!t || !i || !p) return;
  t.getWorldPosition(_p1);
  i.getWorldPosition(_p2);
  $('dist-ie').textContent = `${(_p1.distanceTo(_p2) * 1000).toFixed(1)} mm`;
  p.getWorldPosition(_p2);
  $('dist-tp').textContent = `${(_p1.distanceTo(_p2) * 1000).toFixed(1)} mm`;
}

function showFatal(err) {
  const box = $('fatal');
  const load = $('loading');
  if (load) load.remove();
  box.hidden = false;
  box.textContent = String(err && err.message ? err.message : err);
  console.error(err);
}
