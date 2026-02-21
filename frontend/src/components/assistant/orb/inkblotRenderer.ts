// Helper for noise-based particle movement


export interface InkblotParams {
  time: number
  speed: number
  scale: number
  warpStrength: number
  warpScale: number
  threshold: number
  edgeSoftness: number
  invert: boolean
  seed: number
  aspectRatio: number
  color: [number, number, number] // [r, g, b] 0..1
  symmetry: boolean
  radialSpeed?: number
  focusCount?: number
  focusPointA?: [number, number]
  focusPointB?: [number, number]
  focusStrength?: number
  quality?: number
}

const VERTEX_SHADER = `
attribute vec2 position;
varying vec2 vUv;
void main() {
  vUv = position * 0.5 + 0.5;
  gl_Position = vec4(position, 0.0, 1.0);
}
`

const FRAGMENT_SHADER = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif

uniform float uTime;
uniform float uScale;
uniform float uWarpStrength;
uniform float uWarpScale;
uniform float uThreshold;
uniform float uEdgeSoftness;
uniform float uSeed;
uniform vec3 uColor;
uniform float uSymmetry;
uniform float uRadialSpeed;
uniform float uFocusCount;
uniform vec2 uFocusA;
uniform vec2 uFocusB;
uniform float uFocusStrength;
uniform float uQuality;

varying vec2 vUv;

vec3 mod289(vec3 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
vec2 mod289(vec2 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
vec3 permute(vec3 x) { return mod289(((x*34.0)+1.0)*x); }

float snoise(vec2 v) {
  const vec4 C = vec4(0.211324865405187, 0.366025403784439, -0.577350269189626, 0.024390243902439);
  vec2 i  = floor(v + dot(v, C.yy) );
  vec2 x0 = v -   i + dot(i, C.xx);
  vec2 i1;
  i1 = (x0.x > x0.y) ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
  vec4 x12 = x0.xyxy + C.xxzz;
  x12.xy -= i1;
  i = mod289(i);
  vec3 p = permute( permute( i.y + vec3(0.0, i1.y, 1.0 )) + i.x + vec3(0.0, i1.x, 1.0 ));
  vec3 m = max(0.5 - vec3(dot(x0,x0), dot(x12.xy,x12.xy), dot(x12.zw,x12.zw)), 0.0);
  m = m*m ; m = m*m ;
  vec3 x = 2.0 * fract(p * C.www) - 1.0;
  vec3 h = abs(x) - 0.5;
  vec3 ox = floor(x + 0.5);
  vec3 a0 = x - ox;
  m *= 1.79284291400159 - 0.85373472095314 * ( a0*a0 + h*h );
  vec3 g;
  g.x  = a0.x  * x0.x  + h.x  * x0.y;
  g.yz = a0.yz * x12.xz + h.yz * x12.yw;
  return 130.0 * dot(m, g);
}

float fbm(vec2 st) {
    float value = 0.0;
    float amplitude = 0.5;
    for (int i = 0; i < 4; i++) {
        value += amplitude * snoise(st);
        st *= 2.0;
        amplitude *= 0.5;
    }
    return value;
}

  float fbmFast(vec2 st) {
    float value = 0.0;
    float amplitude = 0.5;
    for (int i = 0; i < 2; i++) {
      value += amplitude * snoise(st);
      st *= 2.0;
      amplitude *= 0.5;
    }
    return value;
  }

  float sampleFbm(vec2 st) {
    return uQuality < 0.55 ? fbmFast(st) : fbm(st);
  }

vec2 applyFocusShift(vec2 point) {
    vec2 totalShift = vec2(0.0);
    float totalWeight = 0.0;
    float strength = max(0.0, uFocusStrength);

    vec2 deltaA = point - uFocusA;
    float distA = max(length(deltaA), 0.0001);
    float weightA = exp(-distA * 6.0);
    totalShift += (deltaA / distA) * weightA;
    totalWeight += weightA;

    if (uFocusCount > 1.5) {
        vec2 deltaB = point - uFocusB;
        float distB = max(length(deltaB), 0.0001);
        float weightB = exp(-distB * 6.0);
        totalShift += (deltaB / distB) * weightB;
        totalWeight += weightB;
    }

    if (totalWeight <= 0.0) return point;
    return point - (totalShift / totalWeight) * (0.03 * strength);
}

void main() {
    vec2 st = vUv;
    
    // Bilateral Symmetry
    if (uSymmetry > 0.5) {
        st.x = abs(st.x - 0.5) + 0.5;
    }

    st = applyFocusShift(st);

    // Subtle radial drift (used by Rorschach variant)
    if (uQuality > 0.4 && abs(uRadialSpeed) > 0.0001) {
        vec2 center = uFocusA;
        if (uFocusCount > 1.5) {
            float distA = distance(st, uFocusA);
            float distB = distance(st, uFocusB);
            center = distA < distB ? uFocusA : uFocusB;
        }
        vec2 dir = st - center;
        float dist = length(dir);
        float angle = atan(dir.y, dir.x);
        float radial = dist - uTime * uRadialSpeed;
        st.x += cos(angle) * (radial * 0.03);
        st.y += sin(angle) * (radial * 0.03);

        float noise = sampleFbm(vec2(angle * 3.0, uTime * 0.35)) * 0.35;
        st -= normalize(dir) * noise * (uWarpStrength * 0.12) * smoothstep(0.0, 0.6, dist);
    }

    float flow = uTime;
    
    vec2 q = vec2(0.);
    q.x = sampleFbm( st * uWarpScale + vec2(flow, flow * 1.2) + uSeed);
    q.y = sampleFbm( st * uWarpScale + vec2(4.3, 2.8) + vec2(flow * 0.8, flow) + uSeed);

    vec2 r = vec2(0.);
    r.x = sampleFbm( st * uScale + uWarpStrength * q + vec2(1.7, 9.2) + 0.15 * flow );
    r.y = sampleFbm( st * uScale + uWarpStrength * q + vec2(8.3, 2.8) + 0.126 * flow );

    float f = sampleFbm(st * uScale + r);
    float val = (f + 1.0) * 0.5;
    float mask = smoothstep(uThreshold - uEdgeSoftness, uThreshold + uEdgeSoftness, val);
    
    vec3 color = uColor;
    float alpha = mask;
    
    gl_FragColor = vec4(color, alpha);
}
`

export class InkblotRenderer {
  private canvas: HTMLCanvasElement
  private gl: WebGLRenderingContext | null = null
  private program: WebGLProgram | null = null
  private positions: WebGLBuffer | null = null
  private locations: Record<string, WebGLUniformLocation | number | null> = {}
  

  
  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas
    this.initWebGL()
  }

  private initWebGL() {
    this.gl = this.canvas.getContext('webgl', { 
        alpha: true, 
        antialias: false,
        preserveDrawingBuffer: false 
    })
    
    if (!this.gl) {
        console.warn('WebGL not supported, falling back to 2D canvas.')
        return
    }

    const program = this.createProgram(VERTEX_SHADER, FRAGMENT_SHADER)
    if (!program) return
    this.program = program

    this.gl.useProgram(program)
    
    const positionLocation = this.gl.getAttribLocation(program, "position")
    this.locations.position = positionLocation

    const uniforms = ['uTime', 'uScale', 'uWarpStrength', 'uWarpScale', 'uThreshold', 'uEdgeSoftness', 'uSeed', 'uColor', 'uSymmetry', 'uRadialSpeed', 'uFocusCount', 'uFocusA', 'uFocusB', 'uFocusStrength', 'uQuality']
    uniforms.forEach(u => {
        this.locations[u] = this.gl!.getUniformLocation(program, u)
    })

    this.positions = this.gl.createBuffer()
    this.gl.bindBuffer(this.gl.ARRAY_BUFFER, this.positions)
    this.gl.bufferData(this.gl.ARRAY_BUFFER, new Float32Array([
      -1, -1, 1, -1, -1, 1,
      -1, 1, 1, -1, 1, 1,
    ]), this.gl.STATIC_DRAW)
    
    this.gl.enable(this.gl.BLEND)
    this.gl.blendFunc(this.gl.SRC_ALPHA, this.gl.ONE_MINUS_SRC_ALPHA)
  }

  private createShader(type: number, source: string): WebGLShader | null {
    if (!this.gl) return null
    const shader = this.gl.createShader(type)
    if (!shader) return null
    this.gl.shaderSource(shader, source)
    this.gl.compileShader(shader)
    if (!this.gl.getShaderParameter(shader, this.gl.COMPILE_STATUS)) {
        console.error('Shader error:', this.gl.getShaderInfoLog(shader))
        this.gl.deleteShader(shader)
        return null
    }
    return shader
  }

  private createProgram(vsSource: string, fsSource: string): WebGLProgram | null {
    if (!this.gl) return null
    const vs = this.createShader(this.gl.VERTEX_SHADER, vsSource)
    const fs = this.createShader(this.gl.FRAGMENT_SHADER, fsSource)
    if (!vs || !fs) return null

    const program = this.gl.createProgram()
    if (!program) return null

    this.gl.attachShader(program, vs)
    this.gl.attachShader(program, fs)
    this.gl.linkProgram(program)

    if (!this.gl.getProgramParameter(program, this.gl.LINK_STATUS)) {
        console.error('Link error:', this.gl.getProgramInfoLog(program))
        return null
    }
    return program
  }

  public render(params: InkblotParams) {
    if (this.gl && this.program && this.positions) {
        this.renderWebGL(params)
    } else {
        this.render2D(params)
    }
  }

  private renderWebGL(params: InkblotParams) {
    const gl = this.gl!
    const quality = Math.max(0, Math.min(1, params.quality ?? 1))
    gl.viewport(0, 0, this.canvas.width, this.canvas.height)
    gl.clear(gl.COLOR_BUFFER_BIT)
    gl.useProgram(this.program!)
    
    gl.bindBuffer(gl.ARRAY_BUFFER, this.positions!)
    const posLoc = this.locations.position as number
    gl.enableVertexAttribArray(posLoc)
    gl.vertexAttribPointer(posLoc, 2, gl.FLOAT, false, 0, 0)

    gl.uniform1f(this.locations.uTime as WebGLUniformLocation, params.time)
    gl.uniform1f(this.locations.uScale as WebGLUniformLocation, params.scale)
    gl.uniform1f(this.locations.uWarpStrength as WebGLUniformLocation, params.warpStrength)
    gl.uniform1f(this.locations.uWarpScale as WebGLUniformLocation, params.warpScale)
    gl.uniform1f(this.locations.uThreshold as WebGLUniformLocation, params.threshold)
    gl.uniform1f(this.locations.uEdgeSoftness as WebGLUniformLocation, params.edgeSoftness)
    gl.uniform1f(this.locations.uSeed as WebGLUniformLocation, params.seed)
    gl.uniform3f(this.locations.uColor as WebGLUniformLocation, params.color[0], params.color[1], params.color[2])
    gl.uniform1f(this.locations.uSymmetry as WebGLUniformLocation, params.symmetry ? 1.0 : 0.0)
    gl.uniform1f(this.locations.uRadialSpeed as WebGLUniformLocation, params.radialSpeed || 0.0)
    gl.uniform1f(this.locations.uFocusCount as WebGLUniformLocation, params.focusCount || 1.0)
    gl.uniform2f(
      this.locations.uFocusA as WebGLUniformLocation,
      params.focusPointA?.[0] ?? 0.5,
      params.focusPointA?.[1] ?? 0.5,
    )
    gl.uniform2f(
      this.locations.uFocusB as WebGLUniformLocation,
      params.focusPointB?.[0] ?? params.focusPointA?.[0] ?? 0.5,
      params.focusPointB?.[1] ?? params.focusPointA?.[1] ?? 0.5,
    )
    gl.uniform1f(this.locations.uFocusStrength as WebGLUniformLocation, params.focusStrength ?? 1.0)
    gl.uniform1f(this.locations.uQuality as WebGLUniformLocation, quality)

    gl.drawArrays(gl.TRIANGLES, 0, 6)
  }

  private render2D(params: InkblotParams) {
    const ctx = this.canvas.getContext('2d')
    if (!ctx) return
    const { width, height } = this.canvas
    // Keep edges less jagged when the app falls back to 2D on older devices.
    ctx.imageSmoothingEnabled = true
    try {
      ;(ctx as any).imageSmoothingQuality = 'high'
    } catch {
      // imageSmoothingQuality is not supported everywhere.
    }
    ctx.clearRect(0, 0, width, height)
    
    const centerX = width / 2
    const centerY = height / 2

    const radius = Math.min(width, height) * 0.35
    
    const drawBlot = (ctx: CanvasRenderingContext2D, isMirrored: boolean) => {
        ctx.save()
        ctx.translate(centerX, centerY)
        if (isMirrored) ctx.scale(-1, 1)
        ctx.rotate(params.time * 0.2)
        ctx.beginPath()
        const points = 12
        for (let i = 0; i <= points; i++) {
            const angle = (i / points) * Math.PI * 2
            let offset = Math.sin(angle * 3 + params.time) * (params.warpStrength * 25) + 
                           Math.cos(angle * 2 - params.time * 1.5) * (params.warpStrength * 20)

            const r = radius + offset
            const x = Math.cos(angle) * r
            const y = Math.sin(angle) * r
            if (i === 0) ctx.moveTo(x, y)
            else ctx.lineTo(x, y)
        }
        ctx.closePath()
        const r = Math.round(params.color[0] * 255)
        const g = Math.round(params.color[1] * 255)
        const b = Math.round(params.color[2] * 255)
        ctx.fillStyle = `rgb(${r}, ${g}, ${b})`
        ctx.globalAlpha = 0.8
        ctx.fill()
        ctx.restore()
    }

    if (params.symmetry) {
        drawBlot(ctx, false)
        drawBlot(ctx, true)
    } else {
        drawBlot(ctx, false)
    }
  }
  
  public dispose() {
    if (this.gl && this.program) {
        this.gl.deleteProgram(this.program)
        if (this.positions) this.gl.deleteBuffer(this.positions)
    }
  }
}
