import { useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Html, Line, OrbitControls, Stars } from '@react-three/drei'
import * as THREE from 'three'
import {
  getGlowSpriteTexture,
  getPlanetTexture,
  getSaturnRingTexture,
  getSunTexture,
} from './planetTextures'

const DEFAULT_CAMERA_POS = [0, 8.8, 17.2]

function getPlanetType(node, idx) {
  const name = (node.name || '').toLowerCase()
  if (name.includes('python')) return 'earth'
  if (name.includes('javascript')) return 'jupiter'
  if (name.includes('sql')) return 'saturn'
  if (name.includes('data structure')) return 'mars'
  if (name.includes('git')) return 'rocky'
  if (name.includes('html') || name.includes('css')) return 'neptune'
  const fallbackOrder = ['earth', 'jupiter', 'saturn', 'mars', 'neptune', 'rocky']
  return fallbackOrder[idx % fallbackOrder.length]
}

function SunCore({ paused, speed, onSelectCore }) {
  const meshRef = useRef()
  const sunTex = useMemo(() => getSunTexture(), [])
  const coronaTex = useMemo(
    () => getGlowSpriteTexture('rgba(255,244,184,0.85)', 'rgba(255,148,24,0.38)', 'rgba(255,80,0,0)'),
    []
  )

  useFrame((_, delta) => {
    if (paused || !meshRef.current) return
    meshRef.current.rotation.y += Math.min(delta, 0.05) * 0.14 * speed
  })

  return (
    <group
      onClick={(e) => {
        e.stopPropagation()
        onSelectCore()
      }}
      onDoubleClick={(e) => {
        e.stopPropagation()
        onSelectCore()
      }}
      onPointerOver={() => { document.body.style.cursor = 'pointer' }}
      onPointerOut={() => { document.body.style.cursor = 'auto' }}
    >
      <mesh ref={meshRef}>
        <sphereGeometry args={[1.65, 48, 48]} />
        <meshBasicMaterial map={sunTex} />
      </mesh>
      <sprite scale={[5.6, 5.6, 1]}>
        <spriteMaterial map={coronaTex} transparent depthWrite={false} blending={THREE.AdditiveBlending} />
      </sprite>
      <sprite scale={[7.8, 7.8, 1]}>
        <spriteMaterial map={coronaTex} transparent opacity={0.42} depthWrite={false} blending={THREE.AdditiveBlending} />
      </sprite>
    </group>
  )
}

function OrbitTrail({ rx, rz, tiltX, tiltZ, highlighted }) {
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
      <Line
        points={points}
        color={highlighted ? '#38D9FF' : '#96A2B8'}
        lineWidth={highlighted ? 1.4 : 0.8}
        transparent
        opacity={highlighted ? 0.55 : 0.22}
      />
    </group>
  )
}

function Planet({
  node,
  index,
  paused,
  speed,
  selected,
  showLabels,
  showOrbits,
  onSelect,
  onPositionUpdate,
}) {
  const groupRef = useRef()
  const meshRef = useRef()
  const cloudRef = useRef()
  const moonRef = useRef()
  const [hovered, setHovered] = useState(false)
  const angleRef = useRef(node.initialAngle)

  const planetType = useMemo(() => getPlanetType(node, index), [node, index])
  const texture = useMemo(() => getPlanetTexture(planetType, index + 1), [planetType, index])
  const cloudTex = useMemo(
    () => (planetType === 'earth' ? getPlanetTexture('earth-clouds', 1) : null),
    [planetType]
  )
  const ringTex = useMemo(() => (planetType === 'saturn' ? getSaturnRingTexture() : null), [planetType])
  const moonTex = useMemo(() => (planetType === 'earth' ? getPlanetTexture('rocky', 99) : null), [planetType])

  const radius = useMemo(() => {
    if (planetType === 'jupiter') return 0.92
    if (planetType === 'saturn') return 0.78
    if (planetType === 'earth') return 0.62
    if (planetType === 'neptune') return 0.58
    if (planetType === 'mars') return 0.5
    return 0.44
  }, [planetType])

  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.05) * speed
    if (!paused && !selected) {
      angleRef.current += dt * node.orbitSpeed
    }
    const a = angleRef.current
    const pos = new THREE.Vector3(Math.cos(a) * node.rx, 0, Math.sin(a) * node.rz)
    pos.applyEuler(new THREE.Euler(node.tiltX, 0, node.tiltZ))

    if (groupRef.current) groupRef.current.position.copy(pos)
    if (meshRef.current && !paused) meshRef.current.rotation.y += dt * node.spinSpeed
    if (cloudRef.current && !paused) cloudRef.current.rotation.y += dt * (node.spinSpeed * 1.25)
    if (moonRef.current && !paused) {
      const mt = state.clock.elapsedTime * 0.9 * speed
      moonRef.current.position.set(Math.cos(mt) * 1.15, 0.14 * Math.sin(mt), Math.sin(mt) * 1.15)
    }
    onPositionUpdate(node.id, pos)
  })

  const showLabelNow = showLabels || hovered || selected
  const statusDot =
    node.state === 'confirmed' ? '#CCFF00' : node.state === 'provisional' ? '#38D9FF' : '#96A2B8'

  return (
    <>
      {(showOrbits || selected) && (
        <OrbitTrail rx={node.rx} rz={node.rz} tiltX={node.tiltX} tiltZ={node.tiltZ} highlighted={selected} />
      )}
      <group ref={groupRef}>
        <mesh
          ref={meshRef}
          rotation={[0.18, 0, 0.12]}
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
          <sphereGeometry args={[radius, 36, 36]} />
          <meshStandardMaterial
            map={texture}
            roughness={planetType === 'jupiter' || planetType === 'saturn' || planetType === 'neptune' ? 0.72 : 0.85}
            metalness={0.08}
          />
        </mesh>

        {/* Earth independently rotating clouds + subtle blue atmosphere */}
        {cloudTex && (
          <mesh ref={cloudRef} scale={1.02}>
            <sphereGeometry args={[radius, 28, 28]} />
            <meshStandardMaterial map={cloudTex} transparent opacity={0.62} depthWrite={false} />
          </mesh>
        )}
        {(planetType === 'earth' || planetType === 'neptune' || hovered || selected) && (
          <mesh scale={1.09}>
            <sphereGeometry args={[radius, 24, 24]} />
            <meshBasicMaterial
              color={selected ? '#CCFF00' : planetType === 'earth' || planetType === 'neptune' ? '#4FA8FF' : '#38D9FF'}
              transparent
              opacity={selected ? 0.22 : hovered ? 0.18 : 0.09}
              side={THREE.BackSide}
            />
          </mesh>
        )}

        {/* Saturn semi-transparent multi-band rings */}
        {ringTex && (
          <mesh rotation={[Math.PI / 2.35, 0.18, 0.12]}>
            <ringGeometry args={[radius * 1.32, radius * 2.32, 64]} />
            <meshStandardMaterial
              map={ringTex}
              transparent
              opacity={0.92}
              side={THREE.DoubleSide}
              roughness={0.75}
            />
          </mesh>
        )}

        {/* Small orbiting Moon around Earth-like planet */}
        {moonTex && (
          <mesh ref={moonRef}>
            <sphereGeometry args={[0.14, 18, 18]} />
            <meshStandardMaterial map={moonTex} roughness={0.92} metalness={0.04} />
          </mesh>
        )}

        {showLabelNow && (
          <Html position={[0, radius + 0.42, 0]} center>
            <button
              type="button"
              onClick={() => onSelect(node)}
              className={`whitespace-nowrap rounded-[6px] border px-2 py-0.5 font-mono text-[10px] font-medium inline-flex items-center gap-1.5 cursor-pointer ${
                selected
                  ? 'border-[#CCFF00] bg-[#0B0B0B]/95 text-[#CCFF00]'
                  : 'border-[#242E42] bg-[#0B0B0B]/85 text-[#E8EDF5]'
              }`}
            >
              <span className="h-1.5 w-1.5 rounded-full shrink-0" style={{ backgroundColor: statusDot }} />
              <span>{node.name}</span>
            </button>
          </Html>
        )}
      </group>
    </>
  )
}

function SelectedPrerequisiteArcs({ nodes, positionsRef, selectedId }) {
  if (!selectedId || selectedId === 'CORE') return null
  const selNode = nodes.find((n) => n.id === selectedId)
  if (!selNode) return null
  const pTarget = positionsRef.current[selNode.id]
  if (!pTarget) return null

  return (selNode.deps || []).map((depId) => {
    const pFrom = positionsRef.current[depId]
    if (!pFrom) return null
    const mid = pFrom.clone().add(pTarget).multiplyScalar(0.5)
    mid.y += 1.4
    const pts = new THREE.QuadraticBezierCurve3(pFrom.clone(), mid, pTarget.clone()).getPoints(28)
    return (
      <Line
        key={`${depId}-${selNode.id}`}
        points={pts}
        color={selNode.state === 'confirmed' ? '#CCFF00' : '#38D9FF'}
        lineWidth={1.6}
        transparent
        opacity={0.78}
      />
    )
  })
}

function CameraRig({ resetSignal, zoomSignal, autoRotate, paused, selectedPos }) {
  const controlsRef = useRef()
  const { camera } = useThree()
  const desiredCam = useRef(null)
  const desiredTarget = useRef(null)

  useEffect(() => {
    if (resetSignal > 0) {
      desiredCam.current = new THREE.Vector3(...DEFAULT_CAMERA_POS)
      desiredTarget.current = new THREE.Vector3(0, 0, 0)
    }
  }, [resetSignal])

  useEffect(() => {
    if (!zoomSignal) return
    const next = camera.position.clone().multiplyScalar(zoomSignal.dir === 'in' ? 0.82 : 1.2)
    if (next.length() >= 4.2 && next.length() <= 30) {
      desiredCam.current = next
    }
  }, [zoomSignal, camera])

  useEffect(() => {
    if (selectedPos) {
      desiredTarget.current = selectedPos.clone()
      desiredCam.current = selectedPos.clone().add(new THREE.Vector3(2.8, 1.8, 4.2))
    }
  }, [selectedPos])

  useFrame((_, delta) => {
    const lerpAmt = Math.min(1, delta * 3.8)
    if (desiredCam.current) {
      camera.position.lerp(desiredCam.current, lerpAmt)
      if (camera.position.distanceTo(desiredCam.current) < 0.08) desiredCam.current = null
    }
    if (desiredTarget.current && controlsRef.current) {
      controlsRef.current.target.lerp(desiredTarget.current, lerpAmt)
      if (controlsRef.current.target.distanceTo(desiredTarget.current) < 0.06) desiredTarget.current = null
    }
  })

  return (
    <OrbitControls
      ref={controlsRef}
      makeDefault
      enableDamping
      dampingFactor={0.06}
      minDistance={3.6}
      maxDistance={30}
      autoRotate={autoRotate && !paused}
      autoRotateSpeed={0.35}
      onStart={() => {
        desiredCam.current = null
        desiredTarget.current = null
      }}
    />
  )
}

function SpaceScene({
  nodes,
  selectedId,
  onSelectNode,
  onSelectCore,
  paused,
  speed = 1,
  autoRotate,
  showOrbits,
  showLabels,
  resetSignal,
  zoomSignal,
  isImmersive,
}) {
  const positionsRef = useRef({})
  const [focusPos, setFocusPos] = useState(null)
  const blueNebula = useMemo(
    () => getGlowSpriteTexture('rgba(0, 71, 255, 0.22)', 'rgba(16, 40, 110, 0.09)', 'rgba(0,0,0,0)'),
    []
  )
  const violetNebula = useMemo(
    () => getGlowSpriteTexture('rgba(120, 104, 246, 0.16)', 'rgba(40, 26, 90, 0.07)', 'rgba(0,0,0,0)'),
    []
  )

  const handleSelectNode = (node) => {
    onSelectNode(node)
    const p = positionsRef.current[node.id]
    if (p) setFocusPos(p.clone())
  }

  const handleSelectCore = () => {
    onSelectCore()
    setFocusPos(new THREE.Vector3(0, 0, 0))
  }

  return (
    <>
      {/* Always deep outer space even when the rest of the app uses Light Mode */}
      <color attach="background" args={['#04060D']} />
      <fog attach="fog" args={['#04060D', 26, 62]} />

      {/* Natural solar illumination + gentle fill so night sides stay atmospheric */}
      <ambientLight intensity={0.22} color="#8BA4D4" />
      <pointLight position={[0, 0, 0]} intensity={3.8} color="#FFF0CC" decay={1.2} distance={38} />
      <hemisphereLight args={['#1E2E52', '#05070E', 0.18]} />

      {/* Deep multi-depth starfield + subtle blue/violet nebula clouds */}
      <Stars radius={42} depth={28} count={isImmersive ? 3200 : 1600} factor={3.2} saturation={0.18} fade speed={paused ? 0 : 0.25} />
      <sprite position={[-16, 6, -24]} scale={[28, 18, 1]}>
        <spriteMaterial map={blueNebula} transparent depthWrite={false} blending={THREE.AdditiveBlending} />
      </sprite>
      <sprite position={[18, -4, -26]} scale={[26, 18, 1]}>
        <spriteMaterial map={violetNebula} transparent depthWrite={false} blending={THREE.AdditiveBlending} />
      </sprite>

      <SunCore paused={paused} speed={speed} onSelectCore={handleSelectCore} />

      {nodes.map((node, idx) => (
        <Planet
          key={node.id}
          node={node}
          index={idx}
          paused={paused}
          speed={speed}
          selected={selectedId === node.id}
          showLabels={showLabels}
          showOrbits={showOrbits}
          onSelect={handleSelectNode}
          onPositionUpdate={(id, vec) => { positionsRef.current[id] = vec }}
        />
      ))}

      <SelectedPrerequisiteArcs nodes={nodes} positionsRef={positionsRef} selectedId={selectedId} />

      <CameraRig
        resetSignal={resetSignal}
        zoomSignal={zoomSignal}
        autoRotate={autoRotate}
        paused={paused}
        selectedPos={focusPos}
      />
    </>
  )
}

export default function SolarSystemCanvas(props) {
  const [contextLost, setContextLost] = useState(false)

  if (contextLost) {
    return (
      <div className="flex h-full min-h-[420px] items-center justify-center bg-[#04060D] p-6 text-center font-mono text-xs text-[#96A2B8]">
        WebGL context was lost. Switch to List View or reload the page to restore the 3D Solar System.
      </div>
    )
  }

  return (
    <Canvas
      dpr={[1, 1.5]}
      camera={{ position: DEFAULT_CAMERA_POS, fov: 42 }}
      gl={{ antialias: true, powerPreference: 'high-performance', toneMapping: THREE.ACESFilmicToneMapping }}
      onCreated={({ gl }) => {
        gl.domElement.addEventListener('webglcontextlost', (e) => {
          e.preventDefault()
          setContextLost(true)
        })
      }}
      style={{ width: '100%', height: '100%', background: '#04060D' }}
    >
      <SpaceScene {...props} />
    </Canvas>
  )
}
