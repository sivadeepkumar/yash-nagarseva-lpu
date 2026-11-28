import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { ContactShadows, Environment, Lightformer, QuadraticBezierLine } from "@react-three/drei";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

/*
  A small, clay-rendered ward floating on a disc. Problems appear as pins on the streets and play out the
  real lifecycle: Reported (ember) → routed through the AI core to exactly one department tower (cobalt) →
  Resolved (leaf). Everything is procedural; no models or textures are downloaded.
*/

const STEP = 0.52; // one city cell
const RADIUS = 3.6; // disc radius
const ROAD_EVERY = 4; // every 4th cell row/column is a road
const CYCLE = 11; // seconds for one Report → Track → Resolve loop

const C = {
  ember: new THREE.Color("#F2683A"),
  cobalt: new THREE.Color("#1B4DDB"),
  leaf: new THREE.Color("#5DB33A"),
  teal: new THREE.Color("#0E9F87"),
};

function rng(seed: number) {
  let s = seed;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

const DEPT_CELLS: [number, number][] = [
  [5, -2],
  [2, 5],
  [-5, 1],
  [-3, -5],
  [5, 3],
];

type Box = { x: number; z: number; w: number; d: number; h: number; color: THREE.Color };

function buildCity() {
  const r = rng(11);
  const boxes: Box[] = [];
  const trees: [number, number, number][] = [];
  const palette = [
    { c: "#FBFCFA", w: 0.46 },
    { c: "#E6ECF6", w: 0.24 },
    { c: "#CCD9F1", w: 0.13 },
    { c: "#C4E6DE", w: 0.08 },
    { c: "#7D9CEB", w: 0.06 },
    { c: "#24408F", w: 0.03 },
  ];
  const pick = () => {
    let x = r();
    for (const p of palette) {
      if ((x -= p.w) <= 0) return new THREE.Color(p.c);
    }
    return new THREE.Color(palette[0].c);
  };
  const isDept = (i: number, j: number) => DEPT_CELLS.some(([a, b]) => a === i && b === j);
  const N = 7;
  for (let i = -N; i <= N; i++) {
    for (let j = -N; j <= N; j++) {
      const x = i * STEP;
      const z = j * STEP;
      const dist = Math.hypot(x, z);
      if (dist > RADIUS - 0.38) continue;
      if (i % ROAD_EVERY === 0 || j % ROAD_EVERY === 0) {
        // street trees along a few roads
        if (r() > 0.86 && dist > 1.2) trees.push([x + (r() > 0.5 ? 0.19 : -0.19), z + (r() - 0.5) * 0.3, 0.07 + r() * 0.03]);
        continue;
      }
      if (dist < 1.05) continue; // central plaza under the AI core
      if (isDept(i, j)) continue;
      // a park block
      if (i >= -3 && i <= -1 && j >= 1 && j <= 3) {
        if (r() > 0.25) trees.push([x + (r() - 0.5) * 0.25, z + (r() - 0.5) * 0.25, 0.1 + r() * 0.08]);
        continue;
      }
      const center = 1 - dist / RADIUS;
      const h = 0.16 + Math.pow(r(), 2.2) * 1.25 * (0.3 + center) + center * 0.45;
      const w = STEP * (0.62 + r() * 0.18);
      const d = STEP * (0.62 + r() * 0.18);
      boxes.push({ x, z, w, d, h, color: pick() });
    }
  }
  const depts = DEPT_CELLS.map(([i, j], k) => ({ x: i * STEP, z: j * STEP, h: 1.05 + k * 0.08 }));
  return { boxes, trees, depts };
}

// Pins stand on roads. `dept` is the index of the department that owns that kind of problem.
const PINS: { x: number; z: number; dept: number; offset: number }[] = [
  { x: 2.08, z: -1.25, dept: 0, offset: 0 },
  { x: -2.08, z: 0.55, dept: 2, offset: 1.8 },
  { x: 0.95, z: 2.08, dept: 1, offset: 3.7 },
  { x: -1.15, z: -2.08, dept: 3, offset: 5.5 },
  { x: 2.08, z: 1.65, dept: 4, offset: 7.3 },
  { x: -0.55, z: -2.08, dept: 0, offset: 9.2 },
];

const CORE = new THREE.Vector3(0, 2.05, 0);

function City() {
  const { boxes, trees, depts } = useMemo(buildCity, []);
  const buildings = useRef<THREE.InstancedMesh>(null);
  const treeMesh = useRef<THREE.InstancedMesh>(null);

  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    boxes.forEach((b, i) => {
      m.compose(new THREE.Vector3(b.x, b.h / 2, b.z), q, new THREE.Vector3(b.w, b.h, b.d));
      buildings.current!.setMatrixAt(i, m);
      buildings.current!.setColorAt(i, b.color);
    });
    buildings.current!.instanceMatrix.needsUpdate = true;
    if (buildings.current!.instanceColor) buildings.current!.instanceColor.needsUpdate = true;
    trees.forEach(([x, z, s], i) => {
      m.compose(new THREE.Vector3(x, s * 1.4, z), q, new THREE.Vector3(s, s * 1.25, s));
      treeMesh.current!.setMatrixAt(i, m);
    });
    treeMesh.current!.instanceMatrix.needsUpdate = true;
  }, [boxes, trees]);

  const roads = useMemo(() => {
    const out: { pos: [number, number, number]; size: [number, number]; rot: number }[] = [];
    for (let k = -1; k <= 1; k++) {
      const c = k * ROAD_EVERY * STEP;
      const len = 2 * Math.sqrt(RADIUS * RADIUS - c * c) - 0.2;
      out.push({ pos: [c, 0.002, 0], size: [STEP * 0.78, len], rot: 0 });
      out.push({ pos: [0, 0.003, c], size: [STEP * 0.78, len], rot: Math.PI / 2 });
    }
    return out;
  }, []);

  return (
    <group>
      {/* the disc */}
      <mesh position={[0, -0.16, 0]} receiveShadow>
        <cylinderGeometry args={[RADIUS, RADIUS - 0.05, 0.32, 128]} />
        <meshStandardMaterial color="#FBFCFA" roughness={0.9} />
      </mesh>
      <mesh position={[0, -0.33, 0]}>
        <cylinderGeometry args={[RADIUS - 0.05, RADIUS - 0.35, 0.05, 128]} />
        <meshStandardMaterial color="#1B4DDB" roughness={0.5} metalness={0.1} />
      </mesh>
      {roads.map((r, i) => (
        <mesh key={i} position={r.pos} rotation={[-Math.PI / 2, 0, r.rot]} receiveShadow>
          <planeGeometry args={r.size} />
          <meshStandardMaterial color="#E5EBEE" roughness={1} />
        </mesh>
      ))}
      {/* plaza */}
      <mesh position={[0, 0.004, 0]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <circleGeometry args={[0.95, 64]} />
        <meshStandardMaterial color="#EAF0FB" roughness={1} />
      </mesh>
      <mesh position={[0, 0.006, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[0.62, 0.64, 96]} />
        <meshBasicMaterial color="#1B4DDB" transparent opacity={0.35} />
      </mesh>

      <instancedMesh ref={buildings} args={[undefined, undefined, boxes.length]} castShadow receiveShadow>
        <boxGeometry />
        <meshStandardMaterial roughness={0.62} metalness={0.02} />
      </instancedMesh>
      <instancedMesh ref={treeMesh} args={[undefined, undefined, trees.length]} castShadow>
        <icosahedronGeometry args={[1, 1]} />
        <meshStandardMaterial color="#B9DCC8" roughness={0.85} flatShading />
      </instancedMesh>

      {depts.map((d, i) => (
        <DeptTower key={i} {...d} />
      ))}
    </group>
  );
}

function DeptTower({ x, z, h }: { x: number; z: number; h: number }) {
  const cap = useRef<THREE.Mesh>(null);
  useFrame(({ clock }) => {
    if (cap.current) cap.current.rotation.z = clock.elapsedTime * 0.6;
  });
  return (
    <group position={[x, 0, z]}>
      <mesh position={[0, h / 2, 0]} castShadow receiveShadow>
        <boxGeometry args={[STEP * 0.78, h, STEP * 0.78]} />
        <meshStandardMaterial color="#FFFFFF" roughness={0.45} />
      </mesh>
      <mesh position={[0, h + 0.02, 0]}>
        <boxGeometry args={[STEP * 0.8, 0.04, STEP * 0.8]} />
        <meshStandardMaterial color="#0E9F87" emissive="#0E9F87" emissiveIntensity={0.4} />
      </mesh>
      <mesh ref={cap} position={[0, h + 0.2, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[0.13, 0.16, 6]} />
        <meshBasicMaterial color="#0E9F87" side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
}

function Core() {
  const g = useRef<THREE.Group>(null);
  const shell = useRef<THREE.Mesh>(null);
  const ring = useRef<THREE.Mesh>(null);
  useFrame(({ clock }) => {
    const t = clock.elapsedTime;
    if (!g.current || !shell.current || !ring.current) return;
    g.current.position.y = CORE.y + Math.sin(t * 1.1) * 0.06;
    g.current.rotation.y = t * 0.35;
    shell.current.rotation.x = t * 0.25;
    ring.current.rotation.z = t * 0.5;
  });
  return (
    <group ref={g} position={CORE}>
      <mesh castShadow>
        <icosahedronGeometry args={[0.26, 0]} />
        <meshStandardMaterial color="#1B4DDB" emissive="#1B4DDB" emissiveIntensity={0.55} roughness={0.25} flatShading />
      </mesh>
      <mesh ref={shell}>
        <icosahedronGeometry args={[0.42, 1]} />
        <meshBasicMaterial color="#4DA8F0" wireframe transparent opacity={0.35} />
      </mesh>
      {/* the swoosh from the logo */}
      <group rotation={[1.15, 0.2, 0.35]}>
        <mesh ref={ring}>
          <torusGeometry args={[0.66, 0.018, 12, 128, Math.PI * 1.55]} />
          <meshStandardMaterial color="#0E9F87" emissive="#0E9F87" emissiveIntensity={0.6} />
        </mesh>
      </group>
      <pointLight color="#4DA8F0" intensity={3} distance={4} />
    </group>
  );
}

type LineRef = THREE.Object3D & { material: THREE.Material & { dashOffset: number; opacity: number } };

function Pin({ x, z, dept, offset, depts }: (typeof PINS)[number] & { depts: { x: number; z: number; h: number }[] }) {
  const pin = useRef<THREE.Group>(null);
  const mat = useRef<THREE.MeshStandardMaterial>(null);
  const pulse = useRef<THREE.Mesh>(null);
  const pulseMat = useRef<THREE.MeshBasicMaterial>(null);
  const toCore = useRef<LineRef>(null);
  const toDept = useRef<LineRef>(null);
  const target = useMemo(() => new THREE.Color(), []);
  const d = depts[dept];
  const head = useMemo(() => new THREE.Vector3(x, 0.8, z), [x, z]);
  const deptTop = useMemo(() => new THREE.Vector3(d.x, d.h + 0.2, d.z), [d]);

  useFrame(({ clock }, delta) => {
    const t = clock.elapsedTime + offset;
    const p = (t % CYCLE) / CYCLE;
    if (!pin.current || !mat.current || !pulse.current || !pulseMat.current) return;

    // pop in at the start, sink away at the end
    const s = p < 0.05 ? THREE.MathUtils.smoothstep(p, 0, 0.05) : p > 0.94 ? 1 - THREE.MathUtils.smoothstep(p, 0.94, 1) : 1;
    pin.current.scale.setScalar(Math.max(s * 1.35, 0.0001));
    pin.current.position.y = Math.sin(t * 2.2) * 0.04 + (p > 0.3 && p < 0.66 ? 0.06 : 0);
    pin.current.rotation.y = t * 0.9;

    target.copy(p < 0.3 ? C.ember : p < 0.66 ? C.cobalt : C.leaf);
    mat.current.color.lerp(target, Math.min(1, delta * 6));
    mat.current.emissive.copy(mat.current.color);
    pulseMat.current.color.copy(mat.current.color);

    const k = (t * 0.9) % 1;
    pulse.current.scale.setScalar(0.6 + k * 2.2);
    pulseMat.current.opacity = (1 - k) * 0.55 * s;

    const showCore = p > 0.3 && p < 0.56;
    const showDept = p > 0.42 && p < 0.68;
    if (toCore.current) {
      toCore.current.visible = showCore;
      toCore.current.material.dashOffset -= delta * 1.6;
    }
    if (toDept.current) {
      toDept.current.visible = showDept;
      toDept.current.material.dashOffset -= delta * 1.6;
    }
  });

  return (
    <group>
      <group position={[x, 0, z]}>
        <group ref={pin} scale={1.35}>
          <mesh position={[0, 0.42, 0]} castShadow>
            <sphereGeometry args={[0.15, 32, 32]} />
            <meshStandardMaterial ref={mat} color="#F2683A" emissive="#F2683A" emissiveIntensity={0.35} roughness={0.3} />
          </mesh>
          <mesh position={[0, 0.25, 0]} rotation={[Math.PI, 0, 0]} castShadow>
            <coneGeometry args={[0.13, 0.28, 32]} />
            <meshStandardMaterial color="#FFFFFF" roughness={0.35} />
          </mesh>
          <mesh position={[0, 0.42, 0]}>
            <sphereGeometry args={[0.06, 16, 16]} />
            <meshStandardMaterial color="#FFFFFF" />
          </mesh>
        </group>
        <mesh ref={pulse} position={[0, 0.012, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[0.1, 0.13, 48]} />
          <meshBasicMaterial ref={pulseMat} transparent depthWrite={false} />
        </mesh>
      </group>
      <QuadraticBezierLine
        ref={toCore as never}
        start={head}
        end={CORE}
        mid={[x * 0.55, 2.4, z * 0.55]}
        color="#1B4DDB"
        lineWidth={1.6}
        dashed
        dashSize={0.12}
        gapSize={0.08}
        transparent
        opacity={0.9}
      />
      <QuadraticBezierLine
        ref={toDept as never}
        start={CORE}
        end={deptTop}
        mid={[(d.x) * 0.6, 2.5, (d.z) * 0.6]}
        color="#0E9F87"
        lineWidth={1.6}
        dashed
        dashSize={0.12}
        gapSize={0.08}
        transparent
        opacity={0.9}
      />
    </group>
  );
}

function Rig({ children }: { children: React.ReactNode }) {
  const g = useRef<THREE.Group>(null);
  const { camera, size } = useThree();

  useLayoutEffect(() => {
    // pull back on narrow screens so the whole disc fits
    const narrow = size.width < 700;
    camera.position.set(narrow ? 9 : 10.2, narrow ? 9.5 : 8.3, narrow ? 13 : 11.3);
    camera.lookAt(0, 0.6, 0);
  }, [camera, size.width]);

  useFrame(({ pointer, clock }, delta) => {
    if (!g.current) return;
    const scroll = Math.min(window.scrollY / window.innerHeight, 1.2);
    const ty = -0.5 + clock.elapsedTime * 0.035 + pointer.x * 0.22 + scroll * 0.9;
    const tx = -pointer.y * 0.05 + scroll * 0.12;
    g.current.rotation.y = THREE.MathUtils.damp(g.current.rotation.y, ty, 3, delta);
    g.current.rotation.x = THREE.MathUtils.damp(g.current.rotation.x, tx, 3, delta);
    g.current.position.y = Math.sin(clock.elapsedTime * 0.6) * 0.06 - scroll * 0.8;
  });
  return <group ref={g}>{children}</group>;
}

function Scene() {
  const { depts } = useMemo(buildCity, []);
  return (
    <>
      <hemisphereLight args={["#EEF3FF", "#E9F1E4", 1.1]} />
      <directionalLight
        position={[5, 9, 3]}
        intensity={2.1}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-5}
        shadow-camera-right={5}
        shadow-camera-top={5}
        shadow-camera-bottom={-5}
        shadow-bias={-0.0004}
        shadow-normalBias={0.02}
      />
      <Environment resolution={256}>
        <Lightformer intensity={1.6} position={[0, 6, -8]} scale={[12, 6, 1]} color="#FFFFFF" />
        <Lightformer intensity={1.2} position={[-8, 2, 2]} scale={[6, 6, 1]} rotation-y={Math.PI / 2} color="#DCE8FF" />
        <Lightformer intensity={0.8} position={[8, 2, 2]} scale={[6, 6, 1]} rotation-y={-Math.PI / 2} color="#E2F5EC" />
      </Environment>
      <Rig>
        <City />
        <Core />
        {PINS.map((p, i) => (
          <Pin key={i} {...p} depts={depts} />
        ))}
      </Rig>
      <ContactShadows position={[0, -1.3, 0]} scale={14} blur={2.8} opacity={0.28} far={3} color="#0B1733" />
    </>
  );
}

export default function CityScene({ active, onReady }: { active: boolean; onReady?: () => void }) {
  return (
    <Canvas
      shadows="percentage"
      onCreated={() => requestAnimationFrame(() => onReady?.())}
      dpr={[1, 1.8]}
      frameloop={active ? "always" : "never"}
      camera={{ fov: 30, near: 0.1, far: 100, position: [9, 7.4, 10] }}
      gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
      aria-label="A 3D city where problems are reported, routed to a department and resolved"
      role="img"
    >
      <Scene />
    </Canvas>
  );
}
