import { Canvas, useFrame } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'

const C = { forest: '#1e2614', turmeric: '#f5b82e', leaf: '#9cc36a', cream: '#fbf6e6', curry: '#4b6b2a', saffron: '#ffe08a' }

/** Paints a citrus cross-section, so no image downloads are needed. */
function makeCitrusTexture() {
  const size = 512
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = size
  const ctx = canvas.getContext('2d')
  ctx.fillStyle = C.cream
  ctx.fillRect(0, 0, size, size)
  ctx.translate(size / 2, size / 2)
  for (let i = 0; i < 10; i++) {
    ctx.save()
    ctx.rotate((i * Math.PI) / 5)
    const fill = ctx.createLinearGradient(0, -30, 0, -230)
    fill.addColorStop(0, C.saffron)
    fill.addColorStop(1, C.turmeric)
    ctx.fillStyle = fill
    ctx.beginPath()
    ctx.moveTo(0, -26)
    ctx.lineTo(-56, -196)
    ctx.quadraticCurveTo(0, -246, 56, -196)
    ctx.closePath()
    ctx.fill()
    ctx.strokeStyle = 'rgb(255 255 255 / 0.4)'
    ctx.lineWidth = 3
    for (const x of [-26, 0, 26]) {
      ctx.beginPath()
      ctx.moveTo(x * 0.4, -80)
      ctx.lineTo(x, -190)
      ctx.stroke()
    }
    ctx.restore()
  }
  const texture = new THREE.CanvasTexture(canvas)
  texture.colorSpace = THREE.SRGBColorSpace
  texture.anisotropy = 4
  return texture
}

function Slice({ texture, ...props }) {
  return (
    <group {...props}>
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[1, 1, 0.24, 64]} />
        <meshStandardMaterial attach="material-0" color={C.turmeric} roughness={0.45} />
        <meshStandardMaterial attach="material-1" map={texture} roughness={0.35} />
        <meshStandardMaterial attach="material-2" map={texture} roughness={0.35} />
      </mesh>
      <mesh>
        <torusGeometry args={[1, 0.12, 20, 80]} />
        <meshStandardMaterial color={C.turmeric} roughness={0.45} />
      </mesh>
    </group>
  )
}

function Leaf(props) {
  const geometry = useMemo(() => {
    const g = new THREE.PlaneGeometry(1, 1.6, 16, 32)
    const p = g.attributes.position
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i)
      const across = p.getX(i) * 2
      const x = across * 0.38 * Math.max(0, Math.cos((y / 1.6) * Math.PI)) ** 0.8
      p.setXYZ(i, x, y, y * y * 0.35 - Math.abs(across) * 0.08)
    }
    g.computeVertexNormals()
    return g
  }, [])
  useEffect(() => () => geometry.dispose(), [geometry])
  return <mesh geometry={geometry} {...props}><meshStandardMaterial color={C.leaf} roughness={0.5} side={THREE.DoubleSide} /></mesh>
}

function Floating({ position, speed = 1, children }) {
  const ref = useRef()
  useFrame(({ clock }) => {
    const t = clock.elapsedTime * speed + position[0]
    ref.current.position.y = position[1] + Math.sin(t) * 0.14
    ref.current.rotation.set(Math.sin(t * 0.6) * 0.2, Math.cos(t * 0.5) * 0.3, 0)
  })
  return <group ref={ref} position={position}>{children}</group>
}

const berries = [[-2.05, 0.5, 0.2, 0.3, C.curry], [1.95, -0.75, 0.5, 0.36, C.curry], [0.85, 2.0, -0.3, 0.2, C.saffron], [-0.7, -2.0, 0.6, 0.23, C.turmeric]]

function Bowl() {
  const root = useRef()
  const texture = useMemo(makeCitrusTexture, [])
  useEffect(() => () => texture.dispose(), [texture])
  useFrame(({ pointer }, delta) => {
    const k = 1 - Math.exp(-4 * delta)
    root.current.rotation.y += (pointer.x * 0.35 - root.current.rotation.y) * k
    root.current.rotation.x += (-pointer.y * 0.25 - root.current.rotation.x) * k
  })
  return (
    <group ref={root}>
      <Floating position={[0, 0, 0]} speed={0.8}><Slice texture={texture} scale={1.4} rotation={[-0.15, -0.35, 0.2]} /></Floating>
      <Floating position={[1.75, 1.35, -0.8]} speed={1.1}><Slice texture={texture} scale={0.6} rotation={[0.3, 0.6, 0.5]} /></Floating>
      <Floating position={[-1.7, -1.35, -0.4]} speed={0.9}><Slice texture={texture} scale={0.52} rotation={[-0.5, 0.5, 0]} /></Floating>
      <Floating position={[-1.35, 1.6, 0.1]}><Leaf scale={0.95} rotation={[0.2, 0.3, 0.7]} /></Floating>
      <Floating position={[1.2, -1.75, 0.3]} speed={1.2}><Leaf scale={0.85} rotation={[0.2, -0.4, -2.1]} /></Floating>
      {berries.map(([x, y, z, radius, color]) => (
        <Floating key={x} position={[x, y, z]} speed={1.3}>
          <mesh><sphereGeometry args={[radius, 32, 32]} /><meshStandardMaterial color={color} roughness={0.25} /></mesh>
        </Floating>
      ))}
    </group>
  )
}

export default function HeroScene({ active }) {
  return (
    <Canvas flat dpr={[1, 1.75]} camera={{ position: [0, 0, 7.2], fov: 40 }} frameloop={active ? 'always' : 'never'} gl={{ alpha: true, antialias: true }}>
      <ambientLight intensity={1.7} />
      <directionalLight position={[-3, 5, 5]} intensity={1.7} />
      <pointLight position={[4, -3, 3]} intensity={14} color={C.leaf} />
      <Bowl />
    </Canvas>
  )
}
