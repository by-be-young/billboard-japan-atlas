<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import type * as ThreeTypes from 'three'

const container = ref<HTMLElement | null>(null)
let renderer: ThreeTypes.WebGLRenderer | null = null
let scene: ThreeTypes.Scene | null = null
let camera: ThreeTypes.PerspectiveCamera | null = null
let world: ThreeTypes.Group | null = null
let record: ThreeTypes.Group | null = null
let particles: ThreeTypes.Points | null = null
let frame = 0
let resizeObserver: ResizeObserver | null = null
let intersectionObserver: IntersectionObserver | null = null
let visible = true
let reduced = false
let pointerX = 0
let pointerY = 0
let scrollY = 0
let disposed = false
let detach: (() => void) | null = null
const disposables: Array<{ dispose: () => void }> = []

function cleanup() {
  disposed = true
  cancelAnimationFrame(frame)
  detach?.()
  detach = null
  resizeObserver?.disconnect()
  intersectionObserver?.disconnect()
  for (const item of disposables) item.dispose()
  const canvas = renderer?.domElement
  renderer?.dispose()
  if (canvas?.parentElement) canvas.parentElement.removeChild(canvas)
  renderer = null
}

onBeforeUnmount(cleanup)

function makeDiscTexture(three: typeof import('three')) {
  const canvas = document.createElement('canvas')
  canvas.width = 1024
  canvas.height = 1024
  const ctx = canvas.getContext('2d')
  if (!ctx) return null
  const center = 512
  const gradient = ctx.createRadialGradient(center, center, 40, center, center, 512)
  gradient.addColorStop(0, '#1a1d27')
  gradient.addColorStop(0.18, '#0b0d13')
  gradient.addColorStop(0.82, '#07080d')
  gradient.addColorStop(1, '#262b38')
  ctx.fillStyle = gradient
  ctx.beginPath()
  ctx.arc(center, center, 512, 0, Math.PI * 2)
  ctx.fill()

  for (let radius = 104; radius < 500; radius += 2.2) {
    const alpha = 0.045 + Math.random() * 0.035
    ctx.strokeStyle = `rgba(210, 220, 240, ${alpha})`
    ctx.lineWidth = 1
    ctx.beginPath()
    ctx.arc(center, center, radius, 0, Math.PI * 2)
    ctx.stroke()
  }

  for (let i = 0; i < 140; i += 1) {
    const angle = Math.random() * Math.PI * 2
    const radius = 120 + Math.random() * 370
    ctx.fillStyle = `rgba(255,255,255,${0.02 + Math.random() * 0.04})`
    ctx.fillRect(center + Math.cos(angle) * radius, center + Math.sin(angle) * radius, 2, 2)
  }

  ctx.strokeStyle = 'rgba(255, 45, 111, .32)'
  ctx.lineWidth = 2
  ctx.beginPath()
  ctx.arc(center, center, 440, 0, Math.PI * 2)
  ctx.stroke()

  const texture = new three.CanvasTexture(canvas)
  texture.colorSpace = three.SRGBColorSpace
  texture.anisotropy = renderer?.capabilities.getMaxAnisotropy() ?? 1
  return texture
}

function makeLabelTexture(three: typeof import('three')) {
  const canvas = document.createElement('canvas')
  canvas.width = 512
  canvas.height = 512
  const ctx = canvas.getContext('2d')
  if (!ctx) return null
  const center = 256
  const gradient = ctx.createRadialGradient(180, 160, 10, center, center, 250)
  gradient.addColorStop(0, '#ff6b98')
  gradient.addColorStop(0.5, '#ff2d6f')
  gradient.addColorStop(1, '#9a0f3d')
  ctx.fillStyle = gradient
  ctx.beginPath()
  ctx.arc(center, center, 250, 0, Math.PI * 2)
  ctx.fill()

  ctx.strokeStyle = 'rgba(255,255,255,.6)'
  ctx.lineWidth = 2
  ctx.beginPath()
  ctx.arc(center, center, 228, 0, Math.PI * 2)
  ctx.stroke()

  ctx.fillStyle = 'rgba(255,255,255,.94)'
  ctx.textAlign = 'center'
  ctx.font = '900 64px "Space Grotesk", sans-serif'
  ctx.fillText('ATLAS', center, 230)
  ctx.font = '500 18px "Space Grotesk", sans-serif'
  ctx.fillStyle = 'rgba(255,255,255,.76)'
  ctx.fillText('BILLBOARD JAPAN', center, 270)
  ctx.font = '500 14px "Space Grotesk", sans-serif'
  ctx.fillText('SIDE A · 2026', center, 302)

  const texture = new three.CanvasTexture(canvas)
  texture.colorSpace = three.SRGBColorSpace
  return texture
}

function makeParticleTexture(three: typeof import('three')) {
  const canvas = document.createElement('canvas')
  canvas.width = 64
  canvas.height = 64
  const ctx = canvas.getContext('2d')
  if (!ctx) return null
  const gradient = ctx.createRadialGradient(32, 32, 0, 32, 32, 32)
  gradient.addColorStop(0, 'rgba(255,255,255,1)')
  gradient.addColorStop(0.2, 'rgba(255,255,255,.9)')
  gradient.addColorStop(0.55, 'rgba(255,255,255,.28)')
  gradient.addColorStop(1, 'rgba(255,255,255,0)')
  ctx.fillStyle = gradient
  ctx.fillRect(0, 0, 64, 64)
  const texture = new three.CanvasTexture(canvas)
  texture.colorSpace = three.SRGBColorSpace
  return texture
}

function makeOrbit(three: typeof import('three'), radius: number, color: number, opacity: number) {
  const points: ThreeTypes.Vector3[] = []
  for (let i = 0; i <= 180; i += 1) {
    const angle = (i / 180) * Math.PI * 2
    points.push(new three.Vector3(Math.cos(angle) * radius, Math.sin(angle) * radius, 0))
  }
  const geometry = new three.BufferGeometry().setFromPoints(points)
  const material = new three.LineBasicMaterial({
    color,
    transparent: true,
    opacity,
    blending: three.AdditiveBlending,
    depthWrite: false,
  })
  disposables.push(geometry, material)
  return new three.Line(geometry, material)
}

onMounted(async () => {
  if (!container.value) return
  reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const three = await import('three')
  const { RoomEnvironment } = await import('three/addons/environments/RoomEnvironment.js')
  if (disposed || !container.value) return

  const host = container.value
  scene = new three.Scene()
  camera = new three.PerspectiveCamera(38, 1, 0.1, 100)
  camera.position.set(0, 0.1, 7.2)
  renderer = new three.WebGLRenderer({
    antialias: true,
    alpha: true,
    powerPreference: 'high-performance',
  })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.8))
  renderer.setClearColor(0x000000, 0)
  renderer.outputColorSpace = three.SRGBColorSpace
  renderer.toneMapping = three.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.16
  host.appendChild(renderer.domElement)

  const pmrem = new three.PMREMGenerator(renderer)
  const environment = new RoomEnvironment()
  scene.environment = pmrem.fromScene(environment, 0.04).texture
  environment.dispose?.()
  pmrem.dispose()

  scene.add(new three.AmbientLight(0xdfe8ff, 1.1))

  const lightA = new three.PointLight(0xff2d6f, 34, 18, 2)
  lightA.position.set(4.6, 2.4, 4.2)
  scene.add(lightA)

  const lightB = new three.PointLight(0x35e6ff, 28, 18, 2)
  lightB.position.set(-4.4, -1.8, 4)
  scene.add(lightB)

  const key = new three.DirectionalLight(0xffffff, 2.6)
  key.position.set(3, 5, 6)
  scene.add(key)

  world = new three.Group()
  world.rotation.set(-0.34, -0.24, 0.08)
  scene.add(world)

  record = new three.Group()
  world.add(record)

  const discTexture = makeDiscTexture(three)
  if (discTexture) disposables.push(discTexture)
  const labelTexture = makeLabelTexture(three)
  if (labelTexture) disposables.push(labelTexture)
  const particleTexture = makeParticleTexture(three)
  if (particleTexture) disposables.push(particleTexture)

  const discGeometry = new three.CylinderGeometry(2.15, 2.15, 0.06, 180, 1, false)
  const discMaterial = new three.MeshPhysicalMaterial({
    color: 0x080a10,
    metalness: 0.82,
    roughness: 0.22,
    clearcoat: 1,
    clearcoatRoughness: 0.16,
  })
  disposables.push(discGeometry, discMaterial)
  const disc = new three.Mesh(discGeometry, discMaterial)
  disc.rotation.x = Math.PI / 2
  record.add(disc)

  if (discTexture) {
    const faceGeometry = new three.CircleGeometry(2.14, 160)
    const faceMaterial = new three.MeshPhysicalMaterial({
      map: discTexture,
      metalness: 0.58,
      roughness: 0.28,
      clearcoat: 1,
      clearcoatRoughness: 0.22,
      envMapIntensity: 1.2,
    })
    disposables.push(faceGeometry, faceMaterial)
    const face = new three.Mesh(faceGeometry, faceMaterial)
    face.position.z = 0.032
    record.add(face)
  }

  const rimGeometry = new three.TorusGeometry(2.17, 0.035, 20, 180)
  const rimMaterial = new three.MeshPhysicalMaterial({
    color: 0xe8ecf4,
    metalness: 1,
    roughness: 0.08,
    envMapIntensity: 1.8,
  })
  disposables.push(rimGeometry, rimMaterial)
  const rim = new three.Mesh(rimGeometry, rimMaterial)
  record.add(rim)

  const edgeGeometry = new three.TorusGeometry(2.32, 0.008, 8, 180)
  const edgeMaterial = new three.MeshBasicMaterial({
    color: 0x35e6ff,
    transparent: true,
    opacity: 0.82,
    blending: three.AdditiveBlending,
  })
  disposables.push(edgeGeometry, edgeMaterial)
  const edge = new three.Mesh(edgeGeometry, edgeMaterial)
  record.add(edge)

  if (labelTexture) {
    const labelGeometry = new three.CircleGeometry(0.62, 80)
    const labelMaterial = new three.MeshPhysicalMaterial({
      map: labelTexture,
      metalness: 0.15,
      roughness: 0.42,
      clearcoat: 1,
    })
    disposables.push(labelGeometry, labelMaterial)
    const label = new three.Mesh(labelGeometry, labelMaterial)
    label.position.z = 0.037
    record.add(label)
  }

  const holeGeometry = new three.CircleGeometry(0.045, 32)
  const holeMaterial = new three.MeshBasicMaterial({ color: 0x020307 })
  disposables.push(holeGeometry, holeMaterial)
  const hole = new three.Mesh(holeGeometry, holeMaterial)
  hole.position.z = 0.04
  record.add(hole)

  const orbitA = makeOrbit(three, 2.62, 0x35e6ff, 0.2)
  orbitA.rotation.set(1.08, 0.2, 0.2)
  world.add(orbitA)
  const orbitB = makeOrbit(three, 2.9, 0xff2d6f, 0.14)
  orbitB.rotation.set(1.34, -0.3, -0.36)
  world.add(orbitB)

  const count = 2600
  const positions = new Float32Array(count * 3)
  const colors = new Float32Array(count * 3)
  const colorA = new three.Color(0x35e6ff)
  const colorB = new three.Color(0xff2d6f)
  const colorC = new three.Color(0xe8ecf4)
  for (let i = 0; i < count; i += 1) {
    const angle = Math.random() * Math.PI * 2
    const radius = 2.45 + Math.pow(Math.random(), 0.62) * 5.6
    const spread = (Math.random() - 0.5) * (0.4 + radius * 0.22)
    positions[i * 3] = Math.cos(angle) * radius
    positions[i * 3 + 1] = spread
    positions[i * 3 + 2] = Math.sin(angle) * radius * 0.52
    const mix = Math.random()
    const color = mix < 0.54 ? colorA : mix < 0.86 ? colorB : colorC
    colors[i * 3] = color.r
    colors[i * 3 + 1] = color.g
    colors[i * 3 + 2] = color.b
  }
  const particleGeometry = new three.BufferGeometry()
  particleGeometry.setAttribute('position', new three.BufferAttribute(positions, 3))
  particleGeometry.setAttribute('color', new three.BufferAttribute(colors, 3))
  const particleMaterial = new three.PointsMaterial({
    size: 0.036,
    map: particleTexture ?? undefined,
    vertexColors: true,
    transparent: true,
    opacity: 0.86,
    blending: three.AdditiveBlending,
    depthWrite: false,
    sizeAttenuation: true,
  })
  disposables.push(particleGeometry, particleMaterial)
  particles = new three.Points(particleGeometry, particleMaterial)
  scene.add(particles)

  const glowCanvas = document.createElement('canvas')
  glowCanvas.width = 512
  glowCanvas.height = 512
  const glowCtx = glowCanvas.getContext('2d')
  if (glowCtx) {
    const glowGradient = glowCtx.createRadialGradient(256, 256, 10, 256, 256, 256)
    glowGradient.addColorStop(0, 'rgba(139,92,246,.32)')
    glowGradient.addColorStop(0.4, 'rgba(53,230,255,.12)')
    glowGradient.addColorStop(1, 'rgba(0,0,0,0)')
    glowCtx.fillStyle = glowGradient
    glowCtx.fillRect(0, 0, 512, 512)
  }
  const glowTexture = new three.CanvasTexture(glowCanvas)
  const glowMaterial = new three.SpriteMaterial({
    map: glowTexture,
    transparent: true,
    opacity: 0.9,
    blending: three.AdditiveBlending,
    depthWrite: false,
  })
  disposables.push(glowTexture, glowMaterial)
  const glow = new three.Sprite(glowMaterial)
  glow.scale.set(8.8, 8.8, 1)
  glow.position.z = -1.5
  scene.add(glow)

  function resize() {
    if (!container.value || !renderer || !camera) return
    const width = container.value.clientWidth
    const height = container.value.clientHeight
    renderer.setSize(width, height, false)
    camera.aspect = width / Math.max(1, height)
    camera.updateProjectionMatrix()
  }

  resizeObserver = new ResizeObserver(resize)
  resizeObserver.observe(host)
  resize()

  function onPointerMove(event: PointerEvent) {
    pointerX = (event.clientX / window.innerWidth - 0.5) * 2
    pointerY = (event.clientY / window.innerHeight - 0.5) * 2
  }
  function onScroll() {
    scrollY = window.scrollY
  }
  window.addEventListener('pointermove', onPointerMove, { passive: true })
  window.addEventListener('scroll', onScroll, { passive: true })
  detach = () => {
    window.removeEventListener('pointermove', onPointerMove)
    window.removeEventListener('scroll', onScroll)
  }

  intersectionObserver = new IntersectionObserver(
    (entries) => {
      visible = entries[0]?.isIntersecting ?? true
    },
    { threshold: 0.02 },
  )
  intersectionObserver.observe(host)

  const clock = new three.Clock()
  function animate() {
    frame = requestAnimationFrame(animate)
    if (!renderer || !scene || !camera || !world) return
    const elapsed = clock.getElapsedTime()
    if (visible) {
      if (!reduced) {
        world.rotation.y = -0.18 + Math.sin(elapsed * 0.22) * 0.065 + pointerX * 0.045
        world.rotation.z = 0.04 + Math.sin(elapsed * 0.22) * 0.012
        world.rotation.x = -0.28 + pointerY * 0.06 + Math.min(0.18, scrollY * 0.00012)
        world.position.x += (pointerX * 0.16 - world.position.x) * 0.035
        if (record) record.rotation.z = elapsed * 0.075
        if (particles) {
          particles.rotation.y = elapsed * 0.008
          particles.rotation.z = Math.sin(elapsed * 0.12) * 0.02
        }
        camera.position.x += (pointerX * 0.28 - camera.position.x) * 0.025
        camera.position.y += (-pointerY * 0.18 + 0.1 - camera.position.y) * 0.025
        camera.lookAt(0, 0, 0)
      }
      renderer.render(scene, camera)
    }
  }
  animate()
})
</script>

<template>
  <div class="vinyl-shell">
    <div ref="container" class="vinyl-canvas" aria-hidden="true"></div>
    <span class="scene-ring ring-a" aria-hidden="true"></span>
    <span class="scene-ring ring-b" aria-hidden="true"></span>
    <div class="scene-hud" aria-hidden="true">
      <span>OBJECT 001 / CHROME DISC</span>
      <span>33⅓ RPM · 2026</span>
    </div>
    <div class="scene-caption" aria-hidden="true">
      <span>SIDE A</span>
      <i></i>
      <span>BILLBOARD JAPAN ATLAS</span>
    </div>
  </div>
</template>

<style scoped>
.vinyl-shell {
  position: relative;
  width: 100%;
  aspect-ratio: 1 / 1;
  min-height: 420px;
  isolation: isolate;
}

.vinyl-canvas {
  position: absolute;
  inset: 0;
  z-index: 2;
  pointer-events: none;
}

.vinyl-canvas :deep(canvas) {
  width: 100% !important;
  height: 100% !important;
  filter: drop-shadow(0 28px 70px rgba(0, 0, 0, 0.55));
}

.scene-ring {
  position: absolute;
  z-index: 1;
  top: 50%;
  left: 50%;
  border: 1px solid rgba(232, 236, 244, 0.09);
  border-radius: 50%;
  pointer-events: none;
}

.ring-a {
  width: 92%;
  height: 42%;
  transform: translate(-50%, -50%) rotate(-18deg);
  border-color: rgba(53, 230, 255, 0.14);
  box-shadow: 0 0 80px rgba(53, 230, 255, 0.04);
}

.ring-b {
  width: 112%;
  height: 58%;
  transform: translate(-50%, -50%) rotate(24deg);
  border-color: rgba(255, 45, 111, 0.1);
}

.scene-hud {
  position: absolute;
  z-index: 3;
  right: 4%;
  bottom: 8%;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.14em;
  line-height: 1.4;
  pointer-events: none;
}

.scene-caption {
  position: absolute;
  z-index: 3;
  left: 4%;
  bottom: 8%;
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
  pointer-events: none;
}

.scene-caption span:first-child {
  color: var(--magenta-soft);
}

.scene-caption i {
  display: block;
  width: 28px;
  height: 1px;
  background: linear-gradient(90deg, var(--cyan), transparent);
}

@media (max-width: 900px) {
  .vinyl-shell {
    min-height: 330px;
    max-width: 560px;
    margin-inline: auto;
  }
}
</style>