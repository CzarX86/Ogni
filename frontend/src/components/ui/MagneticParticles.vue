<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useUIPreferences } from '../../composables/useUIPreferences'

const { preferences } = useUIPreferences()
const canvasRef = ref<HTMLCanvasElement | null>(null)
let ctx: CanvasRenderingContext2D | null = null
let animationFrameId: number
let particles: Particle[] = []

// --- Physics Constants ---
const PARTICLE_COUNT = 150 // Reduced for elegance
const MOUSE_RADIUS = 250
const FRICTION = 0.98 // Smoother
const MAX_SPEED = 1.5 // Slower
const MAX_FORCE = 0.03
const ATTRACTOR_STRENGTH = 0.05
const NOISE_SCALE = 0.003
const SYMMETRY = false // Rorschach effect REMOVED

// --- Simple Noise Generator (Pseudo-random) ---
const perm = new Uint8Array(256)
for(let i=0; i<256; i++) perm[i] = i
for(let i=0; i<256; i++) {
  const j = Math.floor(Math.random() * 256)
  const tmp = perm[i]!
  perm[i] = perm[j]!
  perm[j] = tmp
}
function fastNoise(x: number, y: number) {
  // Very simplified noise for efficiency
  const xi = Math.floor(x) & 255
  const yi = Math.floor(y) & 255
  const pYi = perm[yi]!
  const pIndex = (xi + pYi) & 255 // Mask to avoid overflow
  return (perm[pIndex]! % 256) / 255 - 0.5
}

// --- Classes ---

class Vector {
  x: number; y: number
  constructor(x = 0, y = 0) { this.x = x; this.y = y }
  add(v: Vector) { this.x += v.x; this.y += v.y; return this }
  sub(v: Vector) { this.x -= v.x; this.y -= v.y; return this }
  mult(n: number) { this.x *= n; this.y *= n; return this }
  mag() { return Math.sqrt(this.x*this.x + this.y*this.y) }
  normalize() {
    const m = this.mag()
    if (m !== 0) { this.mult(1/m) }
    return this
  }
}

class Attractor {
  pos: Vector
  vel: Vector
  offset: number
  constructor(w: number, h: number) {
    this.pos = new Vector(Math.random() * w, Math.random() * h)
    this.vel = new Vector((Math.random()-0.5), (Math.random()-0.5))
    this.offset = Math.random() * 1000
  }
  update(w: number, h: number) {
    // Wander using noise
    const angle = fastNoise(this.pos.x * 0.001 + this.offset, this.pos.y * 0.001) * Math.PI * 4
    this.vel.add(new Vector(Math.cos(angle), Math.sin(angle)).mult(0.05))
    this.vel.normalize().mult(1.5) // Constant wander speed
    
    this.pos.add(this.vel)

    // Bounce off edges
    if (this.pos.x < 0 || this.pos.x > w) this.vel.x *= -1
    if (this.pos.y < 0 || this.pos.y > h) this.vel.y *= -1
  }
}

let attractors: Attractor[] = []

const GRAVITY_STRENGTH = 0.5 // Strength of particle-to-particle gravity

class Particle {
  pos: Vector
  vel: Vector
  acc: Vector
  size: number
  color: string
  maxSpeed: number
  isHeavy: boolean

  constructor(w: number, h: number) {
    this.pos = new Vector(Math.random() * w, Math.random() * h)
    this.vel = new Vector(0,0)
    this.acc = new Vector(0,0)
    
    // Bimodal distribution: 10% Heavy, 90% Light
    if (Math.random() > 0.9) {
      this.size = Math.random() * 15 + 15 // Big "Suns"
      this.isHeavy = true
      this.maxSpeed = MAX_SPEED * 0.5 // Heavy move slower
    } else {
      this.size = Math.random() * 6 + 4 // Small "Planets"
      this.isHeavy = false
      this.maxSpeed = MAX_SPEED + Math.random()
    }
    
    this.color = '#020617'
  }

  applyForce(force: Vector) {
    this.acc.add(force)
  }

  seek(target: Vector, strength = 1) {
    const desired = new Vector(target.x - this.pos.x, target.y - this.pos.y)
    const d = desired.mag()
    desired.normalize()
    if (d < 100) {
       desired.mult(this.maxSpeed * (d/100))
    } else {
       desired.mult(this.maxSpeed)
    }
    const steer = desired.sub(this.vel)
    const steerMag = steer.mag()
    if (steerMag > MAX_FORCE) steer.normalize().mult(MAX_FORCE)
    this.applyForce(steer.mult(strength))
  }

  update(w: number, h: number, mouse: {x: number, y: number}, isInteracting: boolean, heavyParticles: Particle[]) {
    // 0. Particle Gravity (Small particles attracted to Large ones)
    if (!this.isHeavy) {
      heavyParticles.forEach(heavy => {
        const dx = heavy.pos.x - this.pos.x
        const dy = heavy.pos.y - this.pos.y
        const distSq = dx*dx + dy*dy
        
        // Attraction range (visual range)
        if (distSq < 200 * 200 && distSq > 100) { 
          const f = GRAVITY_STRENGTH * (heavy.size / 10) / Math.sqrt(distSq)
          const force = new Vector(dx, dy).normalize().mult(f)
          this.applyForce(force)
        }
      })
    }

    // 1. Find Closest Attractor
    let closest = attractors[0]
    let recordDist = Infinity
    
    const targets: Vector[] = []
    attractors.forEach(a => {
      targets.push(a.pos)
      if (SYMMETRY) targets.push(new Vector(w - a.pos.x, a.pos.y))
    })

    targets.forEach(target => {
      const d = Math.hypot(this.pos.x - target.x, this.pos.y - target.y)
      if (d < recordDist) {
        recordDist = d
        closest = { pos: target } as any
      }
    })

    if (closest) {
      this.seek(closest.pos, ATTRACTOR_STRENGTH)
    }

    // 2. Flow Field / Noise
    const angle = fastNoise(this.pos.x * NOISE_SCALE, this.pos.y * NOISE_SCALE) * Math.PI * 4
    const flow = new Vector(Math.cos(angle), Math.sin(angle)).mult(0.02)
    this.applyForce(flow)

    // 3. Mouse Interaction
    const d = Math.hypot(this.pos.x - mouse.x, this.pos.y - mouse.y)
    
    if (d < MOUSE_RADIUS) {
      if (isInteracting) {
         const repulse = new Vector(this.pos.x - mouse.x, this.pos.y - mouse.y)
         repulse.normalize().mult(0.5)
         this.applyForce(repulse)
      } else {
         const swirl = new Vector(-(this.pos.y - mouse.y), this.pos.x - mouse.x)
         swirl.normalize().mult(0.02)
         this.applyForce(swirl)
      }
    }

    // Physics Update
    this.vel.add(this.acc)
    this.vel.mult(FRICTION)
    this.pos.add(this.vel)
    this.acc.mult(0)

    // Edges
    if (this.pos.x > w) this.pos.x = 0;
    if (this.pos.x < 0) this.pos.x = w;
    if (this.pos.y > h) this.pos.y = 0;
    if (this.pos.y < 0) this.pos.y = h;
  }
  
  draw(width: number) {
     if (!ctx) return
     ctx.beginPath()
     ctx.arc(this.pos.x, this.pos.y, this.size, 0, Math.PI * 2)
     ctx.fillStyle = this.color
     ctx.fill()
 
     if (SYMMETRY) {
       ctx.beginPath()
       ctx.arc(width - this.pos.x, this.pos.y, this.size, 0, Math.PI * 2)
       ctx.fillStyle = this.color
       ctx.fill()
     }
  }
}

// --- Main State ---

const mouse = { x: -1000, y: -1000 }
const isInteracting = ref(false)
let heavyParticles: Particle[] = []

const initParticles = (width: number, height: number) => {
  particles = []
  heavyParticles = []
  attractors = []
  
  for (let i = 0; i < 3; i++) {
    attractors.push(new Attractor(width, height))
  }

  for (let i = 0; i < PARTICLE_COUNT; i++) {
    const p = new Particle(width, height)
    particles.push(p)
    if (p.isHeavy) heavyParticles.push(p)
  }
}

const animate = () => {
  if (!ctx || !canvasRef.value) return
  const w = canvasRef.value.width
  const h = canvasRef.value.height
  
  ctx.clearRect(0, 0, w, h)
  
  attractors.forEach(a => a.update(w, h))

  particles.forEach(p => {
    p.update(w, h, mouse, isInteracting.value, heavyParticles)
    p.draw(w)
  })

  animationFrameId = requestAnimationFrame(animate)
}

const handleMouseMove = (e: MouseEvent) => {
  mouse.x = e.clientX
  mouse.y = e.clientY
  
  if (!preferences.value.enableDepthEffect) {
     isInteracting.value = false
     return
  }
  
  const target = e.target as HTMLElement
  const interactiveSelectors = ['BUTTON', 'A', 'INPUT', 'SELECT', 'TEXTAREA', '[role="button"]']
  isInteracting.value = !!(target.closest(interactiveSelectors.join(',')) || target.classList.contains('card') || target.closest('.card'))
}

const handleResize = () => {
  if (!canvasRef.value) return
  canvasRef.value.width = window.innerWidth
  canvasRef.value.height = window.innerHeight
  initParticles(window.innerWidth, window.innerHeight)
}

const handlePoke = (e: MouseEvent) => {
  if (!preferences.value.enableDepthEffect) return
  
  const clickX = e.clientX
  const clickY = e.clientY
  const POKE_RADIUS = 400
  const POKE_FORCE = 50

  particles.forEach(p => {
    const dx = p.pos.x - clickX
    const dy = p.pos.y - clickY
    const dist = Math.sqrt(dx*dx + dy*dy)

    if (dist < POKE_RADIUS) {
      const forceMsg = (POKE_RADIUS - dist) / POKE_RADIUS
      const force = new Vector(dx, dy).normalize().mult(forceMsg * POKE_FORCE)
      p.applyForce(force)
    }
  })
}

onMounted(() => {
  if (canvasRef.value) {
    ctx = canvasRef.value.getContext('2d')
    canvasRef.value.width = window.innerWidth
    canvasRef.value.height = window.innerHeight
    
    initParticles(window.innerWidth, window.innerHeight)
    animate()
    
    window.addEventListener('mousemove', handleMouseMove)
    window.addEventListener('mousedown', handlePoke)
    window.addEventListener('resize', handleResize)
  }
})

onUnmounted(() => {
  cancelAnimationFrame(animationFrameId)
  window.removeEventListener('mousemove', handleMouseMove)
  window.removeEventListener('mousedown', handlePoke)
  window.removeEventListener('resize', handleResize)
})
</script>

<template>
  <div class="fixed inset-0 z-[-1] pointer-events-none overflow-hidden">
    <svg class="hidden">
      <defs>
        <filter id="goo">
          <!-- Lower deviation = sharper, less watery -->
          <feGaussianBlur in="SourceGraphic" stdDeviation="10" result="blur" />
          <!-- Higher contrast alpha = harder edges/surface tension -->
          <feColorMatrix in="blur" mode="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 19 -9" result="goo" />
          <feComposite in="SourceGraphic" in2="goo" operator="atop"/>
        </filter>
      </defs>
    </svg>
    
    <canvas 
      ref="canvasRef" 
      class="w-full h-full filter-[url(#goo)] transition-all duration-700 ease-out"
      :class="isInteracting ? 'opacity-40 scale-95 blur-[1px]' : 'opacity-60 scale-100 blur-0'"
    />
  </div>
</template>
