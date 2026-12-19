import { useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Html, Line, OrbitControls, Stars } from '@react-three/drei'
import * as THREE from 'three'

const DEFAULT_CAMERA_POS = [0, 7.2, 13.5]

function EnergyCore({ paused, onSelectCore, isDark, selected }) {
  const coreRef = useRef()
  const ring1Ref = useRef()
  const ring2Ref = useRef()
  const wireRef = useRef()

  useFrame((state, delta) => {
    if (paused) return
    const dt = Math.min(delta, 0.05)
    if (coreRef.current) coreRef.current.rotation.y += dt * 0.35
    if (wireRef.current) {
      wireRef.current.rotation.y -= dt * 0.25
      wireRef.current.rotation.x += dt * 0.12
    }
    if (ring1Ref.current) ring1Ref.current.rotation.z += dt * 0.45
    if (ring2Ref.current) ring2Ref.current.rotation.z -= dt * 0.32
  })

  return (
    <group
      onClick={(e) => {
        e.stopPropagation()
        onSelectCore()
      }}
    >
      {/* Inner metallic sphere */}
      <mesh ref={coreRef}>
        <sphereGeometry args={[1.08, 36, 36]} />
        <meshStandardMaterial
          color={isDark ? '#101522' : '#1E293B'}
          emissive="#0047FF"
          emissiveIntensity={selected ? 1.1 : 0.72}
          metalness={0.85}
          roughness={0.22}
        />
      </mesh>

      {/* Luminous Cobalt wireframe shell */}
      <mesh ref={wireRef}>
        <icosahedronGeometry args={[1.28, 1]} />
        <meshBasicMaterial color="#38D9FF" wireframe transparent opacity={0.42} />
      </mesh>

      {/* Acid-Lime inner energy ring */}
      <mesh ref={ring1Ref} rotation={[Math.PI / 2.2, 0.35, 0]}>
        <torusGeometry args={[1.56, 0.032, 16, 80]} />
        <meshBasicMaterial color="#CCFF00" transparent opacity={0.88} />
      </mesh>

      {/* Ionic Violet inclined outer ring */}
      <mesh ref={ring2Ref} rotation={[Math.PI / 3.1, -0.5, 0.2]}>
        <torusGeometry args={[1.82, 0.024, 16, 80]} />
        <meshBasicMaterial color="#7868F6" transparent opacity={0.72} />
      </mesh>

      <Html position={[0, 2.05, 0]} center>
        <button
          type="button"
          onClick={onSelectCore}
          className="whitespace-nowrap rounded-[6px] border border-[#0047FF] bg-[#0B0B0B]/90 px-2 py-0.5 font-mono text-[10px] font-semibold text-[#E8EDF5] cursor-pointer"
        >
          CORE
        </button>
      </Html>
    </group>
  )
}

function OrbitRing({ rx, rz, tiltX, tiltZ, color, opacity = 0.28 }) {
  const points = useMemo(() => {
    const pts = []
    const segs = 96
    for (let i = 0; i <= segs; i++) {
      const a = (i / segs) * Math.PI * 2
      pts.push(new THREE.Vector3(Math.cos(a) * rx, 0, Math.sin(a) * rz))
    }
    return pts
  }, [rx, rz])

  return (
    <group rotation={[tiltX, 0, tiltZ]}>
      <Line points={points} color={color} lineWidth={1} transparent opacity={opacity} />
    </group>
  )
}

function SkillPlanet({
  node,
  paused,
  selected,
  dimmed,
  onSelect,
  onPositionUpdate,
  isDark,
}) {
  const meshRef = useRef()
  const groupRef = useRef()
  const [hovered, setHovered] = useState(false)
  const angleRef = useRef(node.initialAngle)

  const radius = useMemo(() => {
    if (node.state === 'confirmed') return 0.44 + Math.min(node.level, 4) * 0.06
    if (node.state === 'provisional') return 0.42
    return 0.34
  }, [node.state, node.level])

  const planetColors = useMemo(() => {
    if (node.state === 'confirmed') {
      return { base: '#1E2C12', emissive: '#CCFF00', rim: '#CCFF00', ei: selected || hovered ? 0.85 : 0.48 }
    }
    if (node.state === 'provisional') {
      return { base: '#0E1C44', emissive: '#0047FF', rim: '#38D9FF', ei: selected || hovered ? 0.95 : 0.55 }
    }
    return { base: isDark ? '#334155' : '#64748B', emissive: '#171E2E', rim: '#7868F6', ei: hovered ? 0.4 : 0.14 }
  }, [node.state, selected, hovered, isDark])

  useFrame((_, delta) => {
    const dt = Math.min(delta, 0.05)
    if (!paused && !selected) {
      angleRef.current += dt * node.orbitSpeed
    }
    const a = angleRef.current
    const local = new THREE.Vector3(Math.cos(a) * node.rx, 0, Math.sin(a) * node.rz)
    local.applyEuler(new THREE.Euler(node.tiltX, 0, node.tiltZ))

    if (groupRef.current) {
      groupRef.current.position.copy(local)
    }
    if (meshRef.current && !paused) {
      meshRef.current.rotation.y += dt * node.spinSpeed
    }
    onPositionUpdate(node.id, local)
  })

  return (
    <group ref={groupRef}>
      <mesh
        ref={meshRef}
        onClick={(e) => {
          e.stopPropagation()
          onSelect(node)
        }}
        onPointerOver={(e) => {
          e.stopPropagation()
          setHovered(true)
          document.body.style.cursor = 'pointer'
        }}
        onPointerOut={() => {
          setHovered(false)
          document.body.style.cursor = 'auto'
        }}
      >
        <sphereGeometry args={[radius, 28, 28]} />
        <meshStandardMaterial
          color={planetColors.base}
          emissive={planetColors.emissive}
          emissiveIntensity={dimmed ? planetColors.ei * 0.35 : planetColors.ei}
          metalness={0.62}
          roughness={0.32}
          transparent={dimmed}
          opacity={dimmed ? 0.45 : 1}
        />
      </mesh>

      {/* Atmospheric glow outline */}
      {(selected || hovered || node.state === 'confirmed') && (
        <mesh scale={1.24}>
          <sphereGeometry args={[radius, 20, 20]} />
          <meshBasicMaterial
            color={planetColors.rim}
            transparent
            opacity={selected ? 0.32 : hovered ? 0.24 : 0.14}
            wireframe={selected}
          />
        </mesh>
      )}

      {/* Skill Nameplate */}
      <Html position={[0, radius + 0.36, 0]} center>
        <button
          type="button"
          onClick={() => onSelect(node)}
          className={`whitespace-nowrap rounded-[5px] border px-1.5 py-0.5 font-mono text-[10px] font-medium transition-opacity cursor-pointer ${
            selected
              ? 'border-[#CCFF00] bg-[#101522] text-[#CCFF00]'
              : node.state === 'confirmed'
                ? 'border-[#CCFF00]/60 bg-[#0B0B0B]/85 text-[#E8EDF5]'
                : 'border-[#242E42] bg-[#0B0B0B]/80 text-[#E8EDF5]'
          } ${dimmed ? 'opacity-35' : 'opacity-100'}`}
        >
          {node.name}
        </button>
      </Html>
    </group>
  )
}

function PrerequisiteBeams({ nodes, positionsRef, selectedId }) {
  const curveObjects = useMemo(() => {
    const links = []
    for (const n of nodes) {
      for (const depId of n.deps || []) {
        links.push({
          key: `${depId}->${n.id}`,
          from: depId,
          to: n.id,
          confirmed: n.state === 'confirmed',
        })
      }
    }
    return links
  }, [nodes])

  return curveObjects.map((link) => {
    const p1 = positionsRef.current[link.from]
    const p2 = positionsRef.current[link.to]
    if (!p1 || !p2) return null
    const mid = p1.clone().add(p2).multiplyScalar(0.5)
    mid.y += 1.1
    const curve = new THREE.QuadraticBezierCurve3(p1.clone(), mid, p2.clone())
    const pts = curve.getPoints(24)
    const isHighlighted = selectedId && (link.from === selectedId || link.to === selectedId)
    return (
      <Line
        key={link.key}
        points={pts}
        color={link.confirmed ? '#CCFF00' : '#38D9FF'}
        lineWidth={isHighlighted ? 2.2 : 1.1}
        transparent
        opacity={selectedId ? (isHighlighted ? 0.92 : 0.14) : 0.48}
      />
    )
  })
}

function WireframeTerrain({ paused, isDark }) {
  const geomRef = useRef()

  useFrame((state) => {
    if (paused || !geomRef.current) return
    const pos = geomRef.current.attributes.position
    const t = state.clock.elapsedTime * 0.7
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i)
      const y = pos.getY(i)
      const z = Math.sin(x * 0.35 + t) * 0.28 + Math.cos(y * 0.3 + t * 0.8) * 0.24
      pos.setZ(i, z)
    }
    pos.needsUpdate = true
  })

  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -3.2, 0]}>
      <planeGeometry ref={geomRef} args={[34, 34, 28, 28]} />
      <meshBasicMaterial
        color={isDark ? '#0047FF' : '#003AD1'}
        wireframe
        transparent
        opacity={isDark ? 0.18 : 0.12}
      />
    </mesh>
  )
}

function CameraController({
  controlsRef,
  resetSignal,
  zoomSignal,
  autoRotate,
  paused,
}) {
  const { camera } = useThree()
  const targetPos = useRef(null)

  useEffect(() => {
    if (resetSignal > 0) {
      targetPos.current = new THREE.Vector3(...DEFAULT_CAMERA_POS)
    }
  }, [resetSignal])

  useEffect(() => {
    if (!zoomSignal) return
    const factor = zoomSignal.dir === 'in' ? 0.84 : 1.18
    const next = camera.position.clone().multiplyScalar(factor)
    const len = next.length()
    if (len >= 5.5 && len <= 24) {
      targetPos.current = next
    }
  }, [zoomSignal, camera])

  useFrame((_, delta) => {
    if (targetPos.current) {
      camera.position.lerp(targetPos.current, Math.min(1, delta * 5))
      if (controlsRef.current) controlsRef.current.target.lerp(new THREE.Vector3(0, 0, 0), Math.min(1, delta * 5))
      if (camera.position.distanceTo(targetPos.current) < 0.08) {
        targetPos.current = null
      }
    }
  })

  return (
    <OrbitControls
      ref={controlsRef}
      makeDefault
      enableDamping
      dampingFactor={0.07}
      minDistance={5.5}
      maxDistance={23}
      maxPolarAngle={Math.PI * 0.62}
      autoRotate={autoRotate && !paused}
      autoRotateSpeed={0.65}
      onStart={() => {
        targetPos.current = null
      }}
    />
  )
}

function SceneContent({
  nodes,
  selectedId,
  onSelectNode,
  onSelectCore,
  paused,
  autoRotate,
  resetSignal,
  zoomSignal,
  isDark,
  isImmersive,
}) {
  const controlsRef = useRef()
  const positionsRef = useRef({})

  const handlePos = (id, vec) => {
    positionsRef.current[id] = vec
  }

  return (
    <>
      <color attach="background" args={[isDark ? '#0B0B0B' : '#EDF2FA']} />
      <fog attach="fog" args={[isDark ? '#0B0B0B' : '#EDF2FA', 14, 34]} />

      <ambientLight intensity={isDark ? 0.55 : 0.85} />
      <pointLight position={[0, 0, 0]} intensity={2.4} color="#0047FF" distance={16} />
      <pointLight position={[6, 5, 6]} intensity={1.1} color="#38D9FF" />
      <pointLight position={[-6, 4, -5]} intensity={0.8} color="#7868F6" />

      <Stars
        radius={24}
        depth={18}
        count={isImmersive ? 1200 : 520}
        factor={2.4}
        saturation={0}
        fade
        speed={paused ? 0 : 0.5}
      />

      <EnergyCore
        paused={paused}
        isDark={isDark}
        selected={selectedId === 'CORE'}
        onSelectCore={onSelectCore}
      />

      {nodes.map((node) => (
        <group key={`orbit-${node.id}`}>
          <OrbitRing
            rx={node.rx}
            rz={node.rz}
            tiltX={node.tiltX}
            tiltZ={node.tiltZ}
            color={node.state === 'confirmed' ? '#CCFF00' : '#242E42'}
            opacity={node.state === 'confirmed' ? 0.34 : 0.5}
          />
          <SkillPlanet
            node={node}
            paused={paused}
            isDark={isDark}
            selected={selectedId === node.id}
            dimmed={Boolean(selectedId && selectedId !== 'CORE' && selectedId !== node.id && !(node.deps || []).includes(selectedId))}
            onSelect={onSelectNode}
            onPositionUpdate={handlePos}
          />
        </group>
      ))}

      <PrerequisiteBeams nodes={nodes} positionsRef={positionsRef} selectedId={selectedId} />
      <WireframeTerrain paused={paused} isDark={isDark} />

      <CameraController
        controlsRef={controlsRef}
        resetSignal={resetSignal}
        zoomSignal={zoomSignal}
        autoRotate={autoRotate}
        paused={paused}
      />
    </>
  )
}

export default function SolarSystemCanvas(props) {
  const [contextLost, setContextLost] = useState(false)

  if (contextLost) {
    return (
      <div className="flex h-full min-h-[380px] items-center justify-center p-6 text-center font-mono text-xs text-[var(--bb-ink-muted)]">
        WebGL context was lost. Switch to List View or reload the page to restore the 3D Skill Solar System.
      </div>
    )
  }

  return (
    <Canvas
      dpr={[1, 1.5]}
      camera={{ position: DEFAULT_CAMERA_POS, fov: 44 }}
      gl={{ antialias: true, powerPreference: 'high-performance' }}
      onCreated={({ gl }) => {
        gl.domElement.addEventListener('webglcontextlost', (e) => {
          e.preventDefault()
          setContextLost(true)
        })
      }}
      style={{ width: '100%', height: '100%' }}
    >
      <SceneContent {...props} />
    </Canvas>
  )
}
