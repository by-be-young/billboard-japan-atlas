<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type * as ThreeTypes from 'three'

const props = defineProps<{
  ranks: Array<number | null>
  points: Array<number | null>
  dates: string[]
}>()

const container = ref<HTMLElement | null>(null)
let renderer: ThreeTypes.WebGLRenderer | null = null
let scene: ThreeTypes.Scene | null = null
let camera: ThreeTypes.PerspectiveCamera | null = null
let controls: import('three/addons/controls/OrbitControls.js').OrbitControls | null = null
let dataGroup: ThreeTypes.Group | null = null
let starField: ThreeTypes.Points | null = null
let threeModule: typeof import('three') | null = null
let frame = 0
let disposed = false
let resizeObserver: ResizeObserver | null = null
const disposables: Array<{ dispose: () => void }> = []

function disposeTree(object: ThreeTypes.Object3D) {
  object.traverse((child) => {
    const mesh = child as ThreeTypes.Mesh
    mesh.geometry?.dispose?.()
    const material = mesh.material
    if (Array.isArray(material)) material.forEach((item) => item.dispose())
    else material?.dispose?.()
  })
}

function colorAt(index: number, total: number) {
  const t = total <= 1 ? 1 : index / (total - 1)
  const cyan = { r: 0.208, g: 0.902, b: 1 }
  const magenta = { r: 1, g: 0.176, b: 0.435 }
  return {
    r: cyan.r + (magenta.r - cyan.r) * t,
    g: cyan.g + (magenta.g - cyan.g) * t,
    b: cyan.b + (magenta.b - cyan.b) * t,
  }
}

function rebuild() {
  if (!dataGroup || !scene || !threeModule) return
  const three = threeModule
  for (const child of [...dataGroup.children]) {
    dataGroup.remove(child)
    disposeTree(child)
  }

  const n = props.ranks.length
  const valid = props.ranks
    .map((rank, index) => ({ rank, index }))
    .filter((item): item is { rank: number; index: number } => item.rank !== null)
  if (!valid.length) return

  const centerIndex = (valid[0].index + valid[valid.length - 1].index) / 2
  const points: ThreeTypes.Vector3[] = []
  valid.forEach(({ rank, index }, order) => {
    const angle = -Math.PI * 0.32 + index * 1.02
    const radius = 0.95 + (rank / 100) * 1.75
    const y = (index - centerIndex) * 0.78
    points.push(new three.Vector3(Math.cos(angle) * radius, y, Math.sin(angle) * radius))

    const color = colorAt(order, valid.length)
    const sphereGeometry = new three.SphereGeometry(rank <= 3 ? 0.12 : 0.082, 18, 14)
    const sphereMaterial = new three.MeshBasicMaterial({
      color: new three.Color(color.r, color.g, color.b),
    })
    const sphere = new three.Mesh(sphereGeometry, sphereMaterial)
    sphere.position.copy(points[points.length - 1])
    dataGroup?.add(sphere)

    const ringGeometry = new three.TorusGeometry(radius, 0.0045, 8, 96)
    const ringMaterial = new three.MeshBasicMaterial({
      color: new three.Color(color.r, color.g, color.b),
      transparent: true,
      opacity: 0.18,
      blending: three.AdditiveBlending,
    })
    const ring = new three.Mesh(ringGeometry, ringMaterial)
    ring.rotation.x = Math.PI / 2
    ring.position.y = y
    dataGroup?.add(ring)
  })

  if (points.length > 1) {
    const curve = new three.CatmullRomCurve3(points, false, 'catmullrom', 0.28)
    const tubeGeometry = new three.TubeGeometry(curve, 160, 0.012, 8, false)
    const tubeMaterial = new three.MeshBasicMaterial({
      color: 0x35e6ff,
      transparent: true,
      opacity: 0.78,
      blending: three.AdditiveBlending,
    })
    const tube = new three.Mesh(tubeGeometry, tubeMaterial)
    dataGroup.add(tube)
  }

  const axisGeometry = new three.BufferGeometry()
  axisGeometry.setAttribute(
    'position',
    new three.BufferAttribute(new Float32Array([0, -n * 0.42, 0, 0, n * 0.42, 0]), 3),
  )
  const axisMaterial = new three.LineBasicMaterial({
    color: 0xe8ecf4,
    transparent: true,
    opacity: 0.1,
  })
  const axis = new three.Line(axisGeometry, axisMaterial)
  dataGroup.add(axis)
}

watch(
  () => [props.ranks, props.points, props.dates],
  () => rebuild(),
  { deep: true },
)

function cleanup() {
  disposed = true
  cancelAnimationFrame(frame)
  resizeObserver?.disconnect()
  for (const item of disposables) item.dispose()
  controls?.dispose()
  const canvas = renderer?.domElement
  renderer?.dispose()
  if (canvas?.parentElement) canvas.parentElement.removeChild(canvas)
  renderer = null
}

onBeforeUnmount(cleanup)

onMounted(async () => {
  if (!container.value) return
  const three = await import('three')
  const { OrbitControls } = await import('three/addons/controls/OrbitControls.js')
  const { RoomEnvironment } = await import('three/addons/environments/RoomEnvironment.js')
  if (disposed || !container.value) return
  threeModule = three

  const host = container.value
  scene = new three.Scene()
  camera = new three.PerspectiveCamera(42, 1, 0.1, 100)
  camera.position.set(3.8, 2.3, 5.4)
  renderer = new three.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.8))
  renderer.setClearColor(0x000000, 0)
  renderer.outputColorSpace = three.SRGBColorSpace
  renderer.toneMapping = three.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.18
  host.appendChild(renderer.domElement)

  const pmrem = new three.PMREMGenerator(renderer)
  const environment = new RoomEnvironment()
  scene.environment = pmrem.fromScene(environment, 0.05).texture
  pmrem.dispose()

  scene.add(new three.AmbientLight(0xdfe8ff, 1.4))
  const lightA = new three.PointLight(0x35e6ff, 30, 18, 2)
  lightA.position.set(4, 3, 4)
  scene.add(lightA)
  const lightB = new three.PointLight(0xff2d6f, 25, 18, 2)
  lightB.position.set(-4, -2, 3)
  scene.add(lightB)

  const starCount = 520
  const starPositions = new Float32Array(starCount * 3)
  for (let i = 0; i < starCount; i += 1) {
    starPositions[i * 3] = (Math.random() - 0.5) * 13
    starPositions[i * 3 + 1] = (Math.random() - 0.5) * 9
    starPositions[i * 3 + 2] = (Math.random() - 0.5) * 10
  }
  const starGeometry = new three.BufferGeometry()
  starGeometry.setAttribute('position', new three.BufferAttribute(starPositions, 3))
  const starMaterial = new three.PointsMaterial({
    color: 0x9aa3b5,
    size: 0.018,
    transparent: true,
    opacity: 0.5,
    depthWrite: false,
    blending: three.AdditiveBlending,
  })
  disposables.push(starGeometry, starMaterial)
  starField = new three.Points(starGeometry, starMaterial)
  scene.add(starField)

  dataGroup = new three.Group()
  scene.add(dataGroup)

  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.07
  controls.enablePan = false
  controls.autoRotate = true
  controls.autoRotateSpeed = 0.65
  controls.minDistance = 3.2
  controls.maxDistance = 10
  controls.minPolarAngle = Math.PI * 0.16
  controls.maxPolarAngle = Math.PI * 0.58
  controls.target.set(0, 0, 0)
  controls.update()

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
    if (starField) starField.rotation.y += 0.00045
    renderer.render(scene, camera)
  }
  animate()
})
</script>

<template>
  <div class="helix-scene">
    <div ref="container" class="helix-canvas" aria-hidden="true"></div>
    <div class="helix-caption" aria-hidden="true">
      <span>RANK ORBIT</span>
      <span>INVERTED / 1—100</span>
    </div>
  </div>
</template>

<style scoped>
.helix-scene {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: 420px;
}

.helix-canvas {
  position: absolute;
  inset: 0;
}

.helix-canvas :deep(canvas) {
  width: 100% !important;
  height: 100% !important;
  cursor: grab;
}

.helix-canvas :deep(canvas):active {
  cursor: grabbing;
}

.helix-caption {
  position: absolute;
  z-index: 2;
  right: 18px;
  bottom: 14px;
  display: flex;
  gap: 14px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
  pointer-events: none;
}

.helix-caption span:first-child {
  color: var(--cyan);
}
</style>