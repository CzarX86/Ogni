<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'

const props = defineProps({
  size: {
    type: Number,
    default: 120
  },
  active: {
    type: Boolean,
    default: true
  }
})

const canvasRef = ref<HTMLCanvasElement | null>(null)
let ctx: CanvasRenderingContext2D | null = null
let animationFrameId: number
let lastFrameTime = 0
const FRAME_INTERVAL = 1000 / 30

// Physics State
let particles: Particle[] = []
let attractors: Attractor[] = []

// Constants tuned for small scale
const PARTICLE_COUNT = 50 // Optimized for performance

const FRICTION = 0.92
const MAX_SPEED = 1.2
const MAX_FORCE = 0.08
const ATTRACTOR_STRENGTH = 0.05
const NOISE_SCALE = 0.02

// --- Noise ---
const perm = new Uint8Array(256)
for(let i=0; i<256; i++) perm[i] = i
for(let i=0; i<256; i++) {
  const j = Math.floor(Math.random() * 256)
  const tmp = perm[i]!
  perm[i] = perm[j]!
  perm[j] = tmp
}
function fastNoise(x: number, y: number) {
  const xi = Math.floor(x) & 255
  const yi = Math.floor(y) & 255
  const pYi = perm[yi]!
  const pIndex = (xi + pYi) & 255
  return (perm[pIndex]! % 256) / 255 - 0.5
}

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
  pos: Vector; vel: Vector; offset: number
  constructor(w: number, h: number) {
    this.pos = new Vector(w/2, h/2) // Start center
    this.vel = new Vector(0,0)
    this.offset = Math.random() * 1000
  }
  update(w: number, h: number) {
    const angle = fastNoise(this.pos.x * 0.01 + this.offset, this.pos.y * 0.01) * Math.PI * 4
    this.vel.add(new Vector(Math.cos(angle), Math.sin(angle)).mult(0.05))
    this.vel.normalize().mult(0.8)
    this.pos.add(this.vel)

    // Keep within bounds (face shape approx)
    const centerX = w/2, centerY = h/2, radius = w * 0.35
    const dist = Math.hypot(this.pos.x - centerX, this.pos.y - centerY)
    if (dist > radius) {
       // Gentle push back
       const angleToCenter = Math.atan2(centerY - this.pos.y, centerX - this.pos.x)
       this.vel.add(new Vector(Math.cos(angleToCenter), Math.sin(angleToCenter)).mult(0.1))
    }
  }
}

class Particle {
  pos: Vector; vel: Vector; acc: Vector
  size: number; color: string; maxSpeed: number

  constructor(w: number, h: number) {
    this.pos = new Vector(Math.random() * w, Math.random() * h)
    this.vel = new Vector(0,0); this.acc = new Vector(0,0)
    // Slightly larger particles to compensate for lower count
    this.size = Math.random() * 7 + 4 
    this.maxSpeed = MAX_SPEED + Math.random() * 0.5
    this.color = '#020617'
  }

  applyForce(force: Vector) { this.acc.add(force) }

  update(w: number, h: number) {
    // 1. Seek Attractors (Optimized: No Allocations)
    let closestDistSq = Infinity
    let targetX = 0
    let targetY = 0
    let found = false

    // Manual loop checking to avoid allocating Vector/Array objects
    for (let i = 0; i < attractors.length; i++) {
        const a = attractors[i]
        if (!a) continue
        
        // Check direct position
        const dx = a.pos.x - this.pos.x
        const dy = a.pos.y - this.pos.y
        const dSq = dx * dx + dy * dy
        
        if(dSq < closestDistSq) {
            closestDistSq = dSq
            targetX = a.pos.x
            targetY = a.pos.y
            found = true
        }

        // Check mirror position (w - x)
        const mx = w - a.pos.x
        const my = a.pos.y
        const mdx = mx - this.pos.x
        const mdy = my - this.pos.y
        const mdSq = mdx * mdx + mdy * mdy

        if(mdSq < closestDistSq) {
            closestDistSq = mdSq
            targetX = mx
            targetY = my
            found = true
        }
    }
    
    if (found) {
       // Steer towards target
       const desiredX = targetX - this.pos.x
       const desiredY = targetY - this.pos.y
       
       // Normalize & Scale to MaxSpeed
       const desiredMag = Math.sqrt(desiredX*desiredX + desiredY*desiredY)
       if (desiredMag > 0) {
           const scale = this.maxSpeed / desiredMag
           const steerX = (desiredX * scale) - this.vel.x
           const steerY = (desiredY * scale) - this.vel.y
           
           // Limit to MaxForce
           const steerMag = Math.sqrt(steerX*steerX + steerY*steerY)
           if (steerMag > MAX_FORCE) {
               const steerScale = MAX_FORCE / steerMag
               this.acc.x += steerX * steerScale * ATTRACTOR_STRENGTH
               this.acc.y += steerY * steerScale * ATTRACTOR_STRENGTH
           } else {
               this.acc.x += steerX * ATTRACTOR_STRENGTH
               this.acc.y += steerY * ATTRACTOR_STRENGTH
           }
       }
    }
    
    // 2. Cohesion/Flow
    const angle = fastNoise(this.pos.x * NOISE_SCALE, this.pos.y * NOISE_SCALE) * Math.PI * 4
    this.acc.x += Math.cos(angle) * 0.05
    this.acc.y += Math.sin(angle) * 0.05
    
    // Physics
    this.vel.add(this.acc); this.vel.mult(FRICTION); this.pos.add(this.vel); this.acc.mult(0)
    
    // Circle Constraint
    const centerX = w/2, centerY = h/2, radius = w * 0.45
    const dist = Math.hypot(this.pos.x - centerX, this.pos.y - centerY)
    if(dist > radius) {
       const angle = Math.atan2(this.pos.y - centerY, this.pos.x - centerX)
       this.pos.x = centerX + Math.cos(angle) * radius
       this.pos.y = centerY + Math.sin(angle) * radius
       this.vel.mult(-0.5)
    }
  }

  draw(width: number) {
     if(!ctx) return
     ctx.beginPath()
     ctx.arc(this.pos.x, this.pos.y, this.size, 0, Math.PI * 2)
     ctx.fillStyle = this.color
     ctx.fill()
     
     // Symmetry
     ctx.beginPath()
     ctx.arc(width - this.pos.x, this.pos.y, this.size, 0, Math.PI * 2)
     ctx.fillStyle = this.color
     ctx.fill()
  }
}

const init = (w: number, h: number) => {
    particles = []; attractors = []
    for(let i=0; i<2; i++) attractors.push(new Attractor(w, h))
    for(let i=0; i<PARTICLE_COUNT; i++) particles.push(new Particle(w, h))
}

const animate = (timestamp: number) => {
   if(!ctx || !canvasRef.value) return
   if (document.hidden) {
     if (props.active) animationFrameId = requestAnimationFrame(animate)
     return
   }
   if (timestamp - lastFrameTime < FRAME_INTERVAL) {
     if (props.active) animationFrameId = requestAnimationFrame(animate)
     return
   }
   lastFrameTime = timestamp
   const w = canvasRef.value.width, h = canvasRef.value.height
   ctx.clearRect(0, 0, w, h)
   
   attractors.forEach(a => a.update(w, h))
   particles.forEach(p => { p.update(w, h); p.draw(w) })
   
   if(props.active) animationFrameId = requestAnimationFrame(animate)
}

watch(() => props.size, () => {
    if(canvasRef.value) {
        canvasRef.value.width = props.size
        canvasRef.value.height = props.size
        init(props.size, props.size)
    }
})

onMounted(() => {
    if(canvasRef.value) {
        canvasRef.value.width = props.size
        canvasRef.value.height = props.size
        ctx = canvasRef.value.getContext('2d')
        init(props.size, props.size)
        animationFrameId = requestAnimationFrame(animate)
    }
})

onUnmounted(() => cancelAnimationFrame(animationFrameId))
</script>

<template>
  <div 
    class="relative rounded-full bg-slate-100 overflow-hidden shadow-inner border border-slate-200"
    :style="{ width: props.size + 'px', height: props.size + 'px' }"
  >
    <!-- Filter with fixed dimensions to ensure registration -->
    <svg class="absolute w-0 h-0 invisible">
      <defs>
        <filter id="avatar-goo">
          <feGaussianBlur in="SourceGraphic" stdDeviation="1.5" result="blur" />
          <feColorMatrix in="blur" mode="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 18 -7" result="goo" />
          <feComposite in="SourceGraphic" in2="goo" operator="atop"/>
        </filter>
      </defs>
    </svg>

    <!-- Canvas -->
    <canvas 
        ref="canvasRef" 
        class="w-full h-full filter-[url(#avatar-goo)]"
    />
    
    <!-- Optional Mask Overlay/Texture if needed -->
    <div class="absolute inset-0 pointer-events-none mix-blend-multiply opacity-20 bg-[url('https://www.transparenttextures.com/patterns/fabric-of-squares.png')]"></div>
  </div>
</template>
