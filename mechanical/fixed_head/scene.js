// The head as a 3-D scene: case parts from head.py, boards from KiCad, ribbons and wires drawn here. Used by render.mjs.
import * as THREE from 'three';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const LOOK = {
  tub: ['#3c4650', .75], lid: ['#aeb6bd', .42, .85], deck: ['#c9ced3', .8], seal: ['#d8432e', .6], screws: ['#c4c8cc', .3, 1], receivers: ['#d9c27a', .45, .35], sender: ['#e08a3c', .45, .35],
  'receiver-filler': ['#9a6b3f', .95], 'receiver-front': ['#8fc7e8', .15, 0, .38], 'sender-front': ['#8fc7e8', .15, 0, .38], 'receiver-back-foam': ['#2f2f33', 1], 'sender-back-foam': ['#2f2f33', 1],
  'soft-bed': ['#e9e3d2', .8], 'test-port': ['#c4c8cc', .3, 1], glands: ['#222529', .6], 'network-cable': ['#2f6fd0', .6], 'battery-cable': ['#1c1c1e', .6], fork: ['#59646e', .6], clamp: ['#59646e', .6], pole: ['#b9bec4', .28, 1], 'tilt-bolt': ['#c4c8cc', .3, 1],
};
const PITCH = 31.5, BY = -6, BZ = -17, DECK = 19;
const boardX = i => -PITCH * 3.5 + PITCH * i;          // board 1..8 from left to right as seen from behind
const CARD = { x: [-121, 22.6], z: [-108, -16.3], y: 25 }, TX = { x: 90, z: BZ - 2, y: 25 };
// connectors on the LED-wall card: two rows of four. The row layout is drawn from memory of photos, not from a drawing.
const socket = i => V(-96 + 31 * (i % 4), CARD.y, i < 4 ? -96 : -62);
const mat = (c, r = .6, m = 0, o = 1) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, transparent: o < 1, opacity: o, side: THREE.DoubleSide, depthWrite: o === 1 });

function strip(points, width, color, across = V(1, 0, 0), ribs = 16) {           // flat ribbon along a curve
  const c = new THREE.CatmullRomCurve3(points, false, 'catmullrom', .25), n = 90, g = new THREE.Group();
  const p = c.getSpacedPoints(n);
  for (let k = 0; k < ribs; k++) {
    const o = (k - (ribs - 1) / 2) * width / ribs, q = p.map(a => a.clone().addScaledVector(across, o));
    g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(q), n, width / ribs / 2, 5), mat(k === 0 ? '#c02c2c' : color, .7)));
  }
  return g;
}
const wire = (pts, r, color) => new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, false, 'catmullrom', .3), 60, r, 8), mat(color, .6));
const cube = (w, h, d, x, y, z, m) => { const q = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); q.position.set(x, y, z); return q; };

function card() {
  const g = new THREE.Group(), w = 143.64, d = 91.69, cx = (CARD.x[0] + CARD.x[1]) / 2, cz = (CARD.z[0] + CARD.z[1]) / 2;
  g.add(cube(w, 1.6, d, cx, CARD.y - .8, cz, mat('#1f5f3a', .5)));
  for (let i = 0; i < 8; i++) { const s = socket(i); g.add(cube(28, 9, 9, s.x, s.y + 4.5, s.z, mat('#17181a', .5))); }
  for (const x of [8, -12]) g.add(cube(16, 13.5, 20, x, CARD.y + 6.7, -27, mat('#c3c7cb', .3, .9)));
  g.add(cube(17, 1.6, 17, -60, CARD.y + .8, -36, mat('#26282b', .4))); g.add(cube(10, 1.2, 10, -35, CARD.y + .6, -34, mat('#26282b', .4)));
  for (let i = 0; i < 9; i++) g.add(cube(6.5, 1.5, 4.4, -101 + 12.4 * i, CARD.y + .7, -79, mat('#26282b', .4)));
  g.add(cube(16, 11, 9, -106, CARD.y + 5.5, -26, mat('#2d7d46', .5))); return g;
}

export async function build(renderer) {
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#f4f6f8'); scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .75;
  const sun = new THREE.DirectionalLight('#fff', 1.6); sun.position.set(160, 420, 300); scene.add(sun);
  const parts = {}, put = (n, o) => { o.name = n; parts[n] = o; scene.add(o); return o; }, stl = new STLLoader(), glb = new GLTFLoader();
  await Promise.all(Object.entries(LOOK).map(async ([n, l]) => put(n, new THREE.Mesh(await stl.loadAsync(`/build/head/${n}.stl`), mat(l[0], l[1], l[2] || 0, l[3] || 1)))));
  const [rx, tx] = await Promise.all(['rx8', 'tx1'].map(async b => { const o = (await glb.loadAsync(`/build/${b}/${b}.glb`)).scene; const q = new THREE.Group(); o.scale.setScalar(1000); q.add(o); return q; }));
  for (const b of [rx, tx]) b.traverse(o => { if (o.isMesh) { o.material.side = THREE.DoubleSide; o.material.metalness = Math.min(o.material.metalness, .6); } });
  const pcb = o => { o.updateMatrixWorld(true); let best = null; o.traverse(m => { if (m.isMesh) { const b = new THREE.Box3().setFromObject(m), s = b.getSize(V(0, 0, 0)); if (Math.abs(s.x - 31.2) < .6 && Math.abs(s.z - 100) < .8 && (!best || s.y > best.s.y)) best = { b, s }; } }); return best.b; };
  for (const b of [rx, tx]) { const q = pcb(b), c = q.getCenter(V(0, 0, 0)); b.children[0].position.set(-c.x, -q.max.y, -q.min.z); }           // element end at z = 0, parts side up
  const turned = (o, x, y, z) => { const g = new THREE.Group(); g.add(o.clone()); g.rotation.y = Math.PI; g.position.set(x, y, z); return g; };
  const all = new THREE.Group(); for (let i = 0; i < 8; i++) all.add(turned(rx, boardX(i), BY, BZ)); put('boards', all); put('tx1', turned(tx, TX.x, TX.y, TX.z - 100)); parts.tx1.rotation.y = 0; put('card', card());
  // ribbons: from the far end of each receiver board up behind the deck and over to the card
  const R = put('ribbons', new THREE.Group()), zr = BZ - 94.9;
  for (let i = 0; i < 8; i++) {
    const x = boardX(i), s = socket(i), lift = 41.5 + .8 * i, back = -120 - (i % 4) * 1.6; R.add(cube(27, 6, 6, x, BY + 12, zr + 1, mat('#202124', .5))); R.add(cube(27, 6, 6, s.x, s.y + 11.5, s.z, mat('#202124', .5)));
    R.add(strip([V(x, BY + 15.5, zr + 1), V(x, BY + 17, zr - 4), V(x, 20, back), V(x * .7 + s.x * .3, 34, back), V(s.x * .8 + x * .2, lift, back + 7), V(s.x, lift, s.z - 9), V(s.x, s.y + 15, s.z)], 19, '#a9b0b7'));
  }
  const T = V(TX.x - 11, TX.y, TX.z - 32); R.add(cube(6, 6, 27, T.x, T.y + 11.5, T.z, mat('#202124', .5)));
  R.add(strip([V(boardX(7), 33, -121), V(boardX(7), 41, -116), V(TX.x + 2, 43, -95), V(TX.x - 4, 43, -72), V(T.x, T.y + 15, T.z - 2)], 17, '#8f979f', V(1, 0, 0)));
  const W = put('wires', new THREE.Group());
  for (let c = 0; c < 64; c++) { const x = -121.6 + 3.8 * (c + .5), b = Math.floor(c / 8), xb = boardX(b) + 3.8 * (c % 8 - 3.5); W.add(wire([V(x, 2, -9), V(x, 1, -11), V(xb, BY + 3, BZ + 1), V(xb, BY, BZ - 2)], .35, '#d08a1e')); W.add(wire([V(x + .9, -11, -6.5), V(x + .9, -10.5, -12), V(xb, BY - 3, BZ), V(xb, BY - 1.6, BZ - 4.4)], .3, '#5d6770')); }
  for (let i = 0; i < 8; i++) for (const [o, c] of [[1.2, '#c22'], [-1.2, '#222']]) W.add(wire([V(boardX(i) - 1 + o, BY + 9, BZ - 85), V(boardX(i) - 1 + o, 12, BZ - 89), V(boardX(i) + 8 + o, 15, -117), V(boardX(i) + 14 + o, 15, -117 - o)], .7, c));
  for (const [o, c] of [[1.6, '#c22'], [-1.6, '#222']]) {
    W.add(wire([V(-112, 15, -117 - o), V(0, 15, -117 - o), V(118, 15, -117 - o)], 1, c)); W.add(wire([V(118, 15, -117 - o), V(119, 30, -118 - o), V(99 + o, 36, -124), V(TX.x + 7 + o * 1.6, 34, -119)], 1, c));
    W.add(wire([V(-106 + o * 2, 30, -21), V(-112, 41, -18 + o), V(-60, 44, -14 + o), V(60, 44, -14 + o), V(112 + o, 42, -40), V(112 + o, 40, -112), V(TX.x + 7 + o * 1.6, 34, -119)], .8, c));
    W.add(wire([V(95 + o, 30, -134), V(92 + o, 31, -128), V(TX.x - 10.5 + o * 1.6, 33, -119)], 1, c)); W.add(wire([V(TX.x + 2.9 + o * 1.6, 34, TX.z + 1), V(70, 38, -14 + o), V(20, 36, -14 + o), V(8 + o, 33, -9.5)], .8, o > 0 ? '#e08a3c' : '#333'));
  }
  W.add(wire([V(-95, 30, -134), V(-95, 33, -126), V(-118, 42, -112), V(-118, 43, -24), V(-40, 42, -13), V(4, 36, -13), V(8, 32, -17)], 2.6, '#2f6fd0'));
  put('pillars', new THREE.Group()); for (const [x, z] of [[-117, -20], [18, -48], [-117, -104], [18, -104], [TX.x - 3, -34], [TX.x, -115]]) parts.pillars.add(cube(5, CARD.y - 1.6 - DECK, 5, x, (CARD.y - 1.6 + DECK) / 2, z, mat('#e9ecef')));
  return { scene, parts, rx, tx };
}
export { THREE, V, boardX, mat, cube, TX, CARD, BZ, BY };
