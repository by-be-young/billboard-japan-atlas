<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type * as ThreeTypes from 'three'
import type { ResolvedMilestone } from '@/lib/types'

const props = defineProps<{ events: ResolvedMilestone[] }>()
const emit = defineEmits<{
  select: [event: ResolvedMilestone]
  hover: [event: ResolvedMilestone | null]
}>()

const container = ref<HTMLElement | null>(null)
let renderer: ThreeTypes.WebGLRenderer | null = null
let scene: ThreeTypes.Scene | null = null
let camera: ThreeTypes.PerspectiveCamera | null = null
let controls: import('three/addons/controls/OrbitControls.js').OrbitControls | null = null
let dataGroup: ThreeTypes.Group | null = null
let particleField: ThreeTypes.Points | null = null
let frame = 0
let resizeObserver: ResizeObserver | null = null
let disposed = false
let detach: (() => void) | null = null
let raycaster: ThreeTypes.Raycaster | null = null
let pointer: ThreeTypes.Vector2 | null = null
let glowTexture: ThreeTypes.Texture | null = null
let lastHoverKey = ''
let stepMeshes: ThreeTypes.Mesh[] = []
const pulseSteps: ThreeTypes.Mesh[] = []
const disposables: Array<{ dispose: () => void }> = []

function colorFor(threshold: number) {
  if (threshold <= 1) return 0x35e6ff
  if (threshold === 2) return 0x3dffb5
  if (threshold === 3) return 0x8b5cf6
  if (threshold <= 5) return 0xff2d6f
  if (threshold <= 8) return 0xff7a4d
  return 0xffb347
}

/** Deterministic pseudo-random in [0, 1) used to fan out events sharing (weeks, threshold, year). */
function hash01(n: number) {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453
  return x - Math.floor(x)
}

function makeGlowTexture(three: typeof import('three')) {
  const canvas = document.createElement('canvas')
  canvas.width = 128
  canvas.height = 128
  const ctx = canvas.getContext('2d')
  if (!ctx) return null
  const gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
  gradient.addColorStop(0, 'rgba(255,255,255,.95)')
  gradient.addColorStop(0.2, 'rgba(255,255,255,.7)')
  gradient.addColorStop(0.55, 'rgba(255,255,255,.16)')
  gradient.addColorStop(1, 'rgba(255,255,255,0)')
  ctx.fillStyle = gradient
  ctx.fillRect(0, 0, 128, 128)
  const texture = new three.CanvasTexture(canvas)
  texture.colorSpace = three.SRGBColorSpace
  return texture
}

function disposeTree(object: ThreeTypes.Object3D) {
  object.traverse((child) => {
    const mesh = child as ThreeTypes.Mesh
    mesh.geometry?.dispose?.()
    const material = mesh.material
    if (Array.isArray(material)) material.forEach((item) => item.dispose())
    else material?.dispose?.()
  })
}

function rebuild() {
  if (!dataGroup || !scene || !threeModule) return
  const three = threeModule
  for (const child of [...dataGroup.children]) {
    dataGroup.remove(child)
    disposeTree(child)
  }
  pulseSteps.length = 0
  stepMeshes = []
  lastHoverKey = ''
  if (!props.events.length) return

  const events = props.events
  const years = events.map((event) => Number(event.date.slice(0, 4)))
  const minYear = Math.min(...years)
  const maxYear = Math.max(...years)
  const maxWeeks = Math.max(...events.map((event) => event.weeks), 20)
  const maxThreshold = Math.max(...events.map((event) => event.threshold), 1)
  const xMin = Math.log2(2)
  const xMax = Math.log2(maxWeeks + 2)
  const zSpan = Math.max(1, maxYear - minYear)
  const yStep = 0.96
  const maxY = 0.16 + (maxThreshold - 1) * yStep

  const levels = [...new Set(events.map((event) => event.threshold))].sort((a, b) => a - b)
  const ringGeometry = new three.RingGeometry(4.04, 4.07, 120)
  for (const threshold of levels) {
    const ringMaterial = new three.MeshBasicMaterial({
      color: colorFor(threshold),
      transparent: true,
      opacity: 0.14,
      side: three.DoubleSide,
      blending: three.AdditiveBlending,
      depthWrite: false,
    })
    const ring = new three.Mesh(ringGeometry, ringMaterial)
    ring.rotation.x = -Math.PI / 2
    ring.position.y = 0.14 + (threshold - 1) * yStep
    dataGroup.add(ring)
  }

  // All 507 resolved events are rendered with shared geometry and one material per colour band,
  // one merged LineSegments for stems and one Points cloud for glows — keeps draw calls low.
  const boxGeometry = new three.BoxGeometry(0.36, 0.11, 0.36)
  const materials = new Map<number, ThreeTypes.MeshStandardMaterial>()
  const stemPositions = new Float32Array(events.length * 6)
  const stemColors = new Float32Array(events.length * 6)
  const glowPositions = new Float32Array(events.length * 3)
  const glowColors = new Float32Array(events.length * 3)
  const color = new three.Color()

  events.forEach((event, index) => {
    const x =
      -3.55 +
      ((Math.log2(event.weeks + 1) - xMin) / (xMax - xMin)) * 7.1 +
      (hash01(index * 2 + 1) - 0.5) * 0.5
    const y = 0.16 + (event.threshold - 1) * yStep
    const year = Number(event.date.slice(0, 4))
    const z =
      -1.4 +
      ((year - minYear) / zSpan) * 2.8 +
      (hash01(index * 2 + 2) - 0.5) * 0.62
    const hex = colorFor(event.threshold)
    color.setHex(hex)

    stemPositions.set([x, 0.1, z, x, y, z], index * 6)
    stemColors.set([color.r, color.g, color.b, color.r, color.g, color.b], index * 6)
    glowPositions.set([x, y + 0.02, z], index * 3)
    glowColors.set([color.r, color.g, color.b], index * 3)

    let material = materials.get(hex)
    if (!material) {
      material = new three.MeshStandardMaterial({
        color: hex,
        emissive: hex,
        emissiveIntensity: 1.45,
        metalness: 0.58,
        roughness: 0.24,
      })
      materials.set(hex, material)
    }

    const step = new three.Mesh(boxGeometry, material)
    step.position.set(x, y, z)
    step.userData.event = event
    step.userData.baseY = y
    step.userData.phase = index
    dataGroup?.add(step)
    pulseSteps.push(step)
    stepMeshes.push(step)
  })

  const stemGeometry = new three.BufferGeometry()
  stemGeometry.setAttribute('position', new three.BufferAttribute(stemPositions, 3))
  stemGeometry.setAttribute('color', new three.BufferAttribute(stemColors, 3))
  const stemMaterial = new three.LineBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.32,
    blending: three.AdditiveBlending,
    depthWrite: false,
  })
  dataGroup.add(new three.LineSegments(stemGeometry, stemMaterial))

  if (glowTexture) {
    const glowGeometry = new three.BufferGeometry()
    glowGeometry.setAttribute('position', new three.BufferAttribute(glowPositions, 3))
    glowGeometry.setAttribute('color', new three.BufferAttribute(glowColors, 3))
    const glowMaterial = new three.PointsMaterial({
      map: glowTexture,
      size: 0.82,
      sizeAttenuation: true,
      vertexColors: true,
      transparent: true,
      opacity: 0.5,
      blending: three.AdditiveBlending,
      depthWrite: false,
    })
    const glowPoints = new three.Points(glowGeometry, glowMaterial)
    glowPoints.renderOrder = 2
    dataGroup.add(glowPoints)
  }

  if (camera && controls) {
    const focusY = Math.min(4.1, Math.max(2.1, maxY * 0.42))
    camera.position.set(8.2, focusY + 4.2, 11)
    controls.target.set(0, focusY, 0)
    controls.update()
  }
}

// Populated once the dynamic import resolves; rebuild() runs after that.
let threeModule: typeof import('three') | null = null

function cleanup() {
  disposed = true
  cancelAnimationFrame(frame)
  detach?.()
  detach = null
  resizeObserver?.disconnect()
  for (const item of disposables) item.dispose()
  controls?.dispose()
  const canvas = renderer?.domElement
  renderer?.dispose()
  if (canvas?.parentElement) canvas.parentElement.removeChild(canvas)
  renderer = null
}

onBeforeUnmount(cleanup)

watch(
  () => props.events,
  () => rebuild(),
)

onMounted(async () => {
  if (!container.value) return
  const three = await import('three')
  const { OrbitControls } = await import('three/addons/controls/OrbitControls.js')
  const { RoomEnvironment } = await import('three/addons/environments/RoomEnvironment.js')
  if (disposed || !container.value) return
  threeModule = three
  glowTexture = makeGlowTexture(three)
  if (glowTexture) disposables.push(glowTexture)

  const host = container.value
  scene = new three.Scene()
  camera = new three.PerspectiveCamera(42, 1, 0.1, 100)
  camera.position.set(7.2, 6.1, 9.2)
  renderer = new three.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.8))
  renderer.setClearColor(0x000000, 0)
  renderer.outputColorSpace = three.SRGBColorSpace
  renderer.toneMapping = three.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.1
  host.appendChild(renderer.domElement)

  const pmrem = new three.PMREMGenerator(renderer)
  const environment = new RoomEnvironment()
  scene.environment = pmrem.fromScene(environment, 0.05).texture
  pmrem.dispose()

  scene.add(new three.AmbientLight(0xdfe8ff, 1.3))
  const lightA = new three.PointLight(0xff2d6f, 36, 22, 2)
  lightA.position.set(-5, 4, 6)
  scene.add(lightA)
  const lightB = new three.PointLight(0x35e6ff, 30, 22, 2)
  lightB.position.set(6, 2, -3)
  scene.add(lightB)
  const key = new three.DirectionalLight(0xffffff, 2.2)
  key.position.set(4, 8, 5)
  scene.add(key)

  const grid = new three.GridHelper(16, 28, 0x3a4254, 0x171c28)
  const gridMaterial = grid.material as ThreeTypes.Material
  gridMaterial.transparent = true
  gridMaterial.opacity = 0.34
  grid.position.y = -0.08
  scene.add(grid)

  const platform = new three.Mesh(
    new three.RingGeometry(4.9, 5.02, 96),
    new three.MeshBasicMaterial({
      color: 0x35e6ff,
      transparent: true,
      opacity: 0.14,
      side: three.DoubleSide,
      blending: three.AdditiveBlending,
    }),
  )
  platform.rotation.x = -Math.PI / 2
  platform.position.y = -0.06
  scene.add(platform)

  const starCount = 900
  const starPositions = new Float32Array(starCount * 3)
  for (let i = 0; i < starCount; i += 1) {
    starPositions[i * 3] = (Math.random() - 0.5) * 24
    starPositions[i * 3 + 1] = Math.random() * 12 - 0.5
    starPositions[i * 3 + 2] = (Math.random() - 0.5) * 20
  }
  const starGeometry = new three.BufferGeometry()
  starGeometry.setAttribute('position', new three.BufferAttribute(starPositions, 3))
  const starMaterial = new three.PointsMaterial({
    color: 0x9aa3b5,
    size: 0.018,
    transparent: true,
    opacity: 0.52,
    depthWrite: false,
    blending: three.AdditiveBlending,
  })
  disposables.push(starGeometry, starMaterial)
  particleField = new three.Points(starGeometry, starMaterial)
  scene.add(particleField)

  dataGroup = new three.Group()
  scene.add(dataGroup)

  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.065
  controls.enablePan = false
  controls.autoRotate = true
  controls.autoRotateSpeed = 0.48
  controls.minDistance = 7
  controls.maxDistance = 18
  controls.minPolarAngle = Math.PI * 0.17
  controls.maxPolarAngle = Math.PI * 0.48
  controls.target.set(0, 2.15, 0)
  controls.update()

  raycaster = new three.Raycaster()
  pointer = new three.Vector2()

  function onPointerMove(event: PointerEvent) {
    if (!renderer || !camera || !raycaster || !pointer) return
    const rect = renderer.domElement.getBoundingClientRect()
    pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1
    pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1
    raycaster.setFromCamera(pointer, camera)
    const hits = raycaster.intersectObjects(stepMeshes, false)
    const found = (hits[0]?.object.userData.event as ResolvedMilestone | undefined) ?? null
    const hoverKey = found ? `${found.song_id}-${found.threshold}-${found.date}` : ''
    if (hoverKey !== lastHoverKey) {
      lastHoverKey = hoverKey
      emit('hover', found)
    }
    renderer.domElement.style.cursor = found ? 'pointer' : 'grab'
  }

  function onClick() {
    if (!renderer || !camera || !raycaster || !pointer) return
    raycaster.setFromCamera(pointer, camera)
    const hits = raycaster.intersectObjects(stepMeshes, false)
    const hit = hits[0]?.object.userData.event as ResolvedMilestone | undefined
    if (hit) emit('select', hit)
  }

  renderer.domElement.addEventListener('pointermove', onPointerMove)
  renderer.domElement.addEventListener('click', onClick)
  detach = () => {
    renderer?.domElement.removeEventListener('pointermove', onPointerMove)
    renderer?.domElement.removeEventListener('click', onClick)
  }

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

  rebuild()

  function animate() {
    frame = requestAnimationFrame(animate)
    if (!renderer || !scene || !camera) return
    controls?.update()
    const time = performance.now() * 0.001
    for (const step of pulseSteps) {
      const baseY = step.userData.baseY as number
      const phase = step.userData.phase as number
      step.position.y = baseY + Math.sin(time * 1.25 + phase * 0.8) * 0.024
      step.scale.setScalar(1 + Math.sin(time * 1.65 + phase * 0.7) * 0.03)
    }
    if (particleField) particleField.rotation.y += 0.00035
    renderer.render(scene, camera)
  }
  animate()
})
</script>

<template>
  <div class="ladder-scene">
    <div ref="container" class="ladder-canvas" aria-hidden="true"></div>
    <div class="scene-axis" aria-hidden="true">
      <span>Y / THRESHOLD ↑</span>
      <span>Z / YEAR</span>
      <span>X / WEEKS →</span>
    </div>
    <div class="scene-help" aria-hidden="true">拖拽旋转 · 滚轮缩放 · 点击阶梯</div>
  </div>
</template>

<style scoped>
.ladder-scene {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: 480px;
  overflow: hidden;
}

.ladder-canvas {
  position: absolute;
  inset: 0;
}

.ladder-canvas :deep(canvas) {
  width: 100% !important;
  height: 100% !important;
  cursor: grab;
}

.ladder-canvas :deep(canvas):active {
  cursor: grabbing;
}

.scene-axis,
.scene-help {
  position: absolute;
  z-index: 2;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
  pointer-events: none;
}

.scene-axis {
  inset: 16px 16px auto;
  display: flex;
  justify-content: space-between;
  gap: 20px;
}

.scene-help {
  right: 16px;
  bottom: 14px;
}
</style>