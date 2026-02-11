const host = document.getElementById("viewport");
if (!host) {
  throw new Error("Container #viewport nao encontrado.");
}

const hud = document.querySelector(".hud");
const runtimeStatus = document.createElement("small");
runtimeStatus.className = "runtime-status";
runtimeStatus.textContent = "Inicializando renderer...";
hud?.appendChild(runtimeStatus);

function setStatus(message, isError = false) {
  runtimeStatus.textContent = message;
  runtimeStatus.classList.toggle("error", isError);
}

const stateTuning = {
  idle: {
    speed: 0.02,
    warp: 0.45,
    threshold: 0.56,
    radialSpeed: 0.0,
    color: [0.03, 0.03, 0.03],
    glow: 0.35,
  },
  listening: {
    speed: 0.12,
    warp: 0.75,
    threshold: 0.52,
    radialSpeed: 0.5,
    color: [0.0, 0.0, 0.0],
    glow: 0.45,
  },
  thinking: {
    speed: 0.15,
    warp: 0.95,
    threshold: 0.58,
    radialSpeed: 0.2,
    color: [0.1, 0.1, 0.1],
    glow: 0.48,
  },
  speaking: {
    speed: -0.14,
    warp: 0.85,
    threshold: 0.53,
    radialSpeed: 0.8,
    color: [0.0, 0.0, 0.0],
    glow: 0.55,
  },
  success: {
    speed: 0.05,
    warp: 0.4,
    threshold: 0.5,
    radialSpeed: 0.0,
    color: [0.0, 0.1, 0.0],
    glow: 0.66,
  },
  error: {
    speed: 0.2,
    warp: 1.2,
    threshold: 0.6,
    radialSpeed: 2.0,
    color: [0.2, 0.0, 0.0],
    glow: 0.5,
  },
};

function hasWebGLSupport() {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(canvas.getContext("webgl2") || canvas.getContext("webgl"));
  } catch {
    return false;
  }
}

async function loadThreeModule() {
  const candidates = [
    "https://unpkg.com/three@0.161.0/build/three.module.js",
    "https://cdn.jsdelivr.net/npm/three@0.161.0/build/three.module.js",
  ];

  let lastError = null;
  for (const url of candidates) {
    try {
      return await import(url);
    } catch (err) {
      lastError = err;
    }
  }
  throw lastError ?? new Error("Falha ao importar three.module.js");
}

function smoothExp(current, target, speed, dt) {
  const factor = 1 - Math.exp(-speed * dt);
  return current + (target - current) * factor;
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function texturePromise(THREE, path) {
  return new Promise((resolve, reject) => {
    const loader = new THREE.TextureLoader();
    loader.load(path, resolve, undefined, reject);
  });
}

async function boot() {
  if (!hasWebGLSupport()) {
    setStatus("WebGL indisponivel neste navegador/dispositivo.", true);
    return;
  }

  setStatus("Carregando Three.js...");
  let THREE;
  try {
    THREE = await loadThreeModule();
  } catch (error) {
    console.error(error);
    setStatus("Falha ao baixar Three.js (CDN/rede).", true);
    return;
  }

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x05070e);

  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 20);
  camera.position.set(0, 0.02, 4.05);
  camera.lookAt(0, 0, 0);

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
  } catch (error) {
    console.error(error);
    setStatus("Falha ao iniciar WebGLRenderer.", true);
    return;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(host.clientWidth, host.clientHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.06;
  host.appendChild(renderer.domElement);

  const ambient = new THREE.AmbientLight(0xffffff, 0.85);
  const keyLight = new THREE.DirectionalLight(0xbad8ff, 0.7);
  keyLight.position.set(2.2, 2.1, 2.6);
  const fillLight = new THREE.DirectionalLight(0xd8fff4, 0.35);
  fillLight.position.set(-1.8, -1.2, 2.1);
  scene.add(ambient, keyLight, fillLight);

  let fabricTexture;
  try {
    fabricTexture = await texturePromise(THREE, "./assets/rorschach_fabric_v2.png");
  } catch (error) {
    console.error(error);
    setStatus("Falha ao carregar textura de tecido.", true);
    return;
  }

  fabricTexture.colorSpace = THREE.SRGBColorSpace;
  fabricTexture.wrapS = THREE.RepeatWrapping;
  fabricTexture.wrapT = THREE.RepeatWrapping;
  fabricTexture.repeat.set(1.25, 1.25);

  let currentState = "idle";
  let target = { ...stateTuning[currentState] };
  const current = { ...target };

  const orbGroup = new THREE.Group();
  scene.add(orbGroup);

  const coreGeometry = new THREE.SphereGeometry(1.0, 128, 128);
  const coreMaterial = new THREE.MeshStandardMaterial({
    map: fabricTexture,
    color: 0xf5f2eb,
    roughness: 0.94,
    metalness: 0.02,
  });
  const coreSphere = new THREE.Mesh(coreGeometry, coreMaterial);
  coreSphere.renderOrder = 1;
  orbGroup.add(coreSphere);

  const blotGeometry = new THREE.SphereGeometry(1.002, 128, 128);
  const blotMaterial = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0.0 },
      uSpeed: { value: current.speed },
      uScale: { value: 1.4 },
      uWarpStrength: { value: current.warp },
      uWarpScale: { value: 1.5 },
      uThreshold: { value: current.threshold },
      uEdgeSoftness: { value: 0.08 },
      uSeed: { value: 42.0 },
      uRadialSpeed: { value: current.radialSpeed },
      uInkColor: { value: new THREE.Color(...current.color) },
      uGlow: { value: current.glow },
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vWorldPos;
      void main() {
        vUv = uv;
        vNormal = normalize(normalMatrix * normal);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      precision highp float;

      uniform float uTime;
      uniform float uSpeed;
      uniform float uScale;
      uniform float uWarpStrength;
      uniform float uWarpScale;
      uniform float uThreshold;
      uniform float uEdgeSoftness;
      uniform float uSeed;
      uniform float uRadialSpeed;
      uniform vec3 uInkColor;
      uniform float uGlow;

      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vWorldPos;

      vec3 mod289(vec3 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
      vec2 mod289(vec2 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
      vec3 permute(vec3 x) { return mod289(((x * 34.0) + 1.0) * x); }

      float snoise(vec2 v) {
        const vec4 C = vec4(0.2113248654, 0.3660254038, -0.5773502692, 0.0243902439);
        vec2 i = floor(v + dot(v, C.yy));
        vec2 x0 = v - i + dot(i, C.xx);
        vec2 i1 = (x0.x > x0.y) ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
        vec4 x12 = x0.xyxy + C.xxzz;
        x12.xy -= i1;
        i = mod289(i);
        vec3 p = permute(permute(i.y + vec3(0.0, i1.y, 1.0)) + i.x + vec3(0.0, i1.x, 1.0));
        vec3 m = max(0.5 - vec3(dot(x0, x0), dot(x12.xy, x12.xy), dot(x12.zw, x12.zw)), 0.0);
        m = m * m;
        m = m * m;
        vec3 x = 2.0 * fract(p * C.www) - 1.0;
        vec3 h = abs(x) - 0.5;
        vec3 ox = floor(x + 0.5);
        vec3 a0 = x - ox;
        m *= 1.792842914 - 0.853734721 * (a0 * a0 + h * h);
        vec3 g;
        g.x = a0.x * x0.x + h.x * x0.y;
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

      void main() {
        vec2 st = vUv;
        st.x = abs(st.x - 0.5) + 0.5;

        vec2 center = vec2(0.5);
        vec2 dir = st - center;
        float dist = length(vUv - center);
        float angle = atan(dir.y, dir.x);
        float t = uTime * uSpeed;

        if (uRadialSpeed > 0.0) {
          float radial = length(dir) - uTime * uRadialSpeed;
          st.x += cos(angle) * (radial * 0.03);
          st.y += sin(angle) * (radial * 0.03);
        }

        vec2 q;
        q.x = fbm(st * uWarpScale + vec2(t, t * 1.2) + uSeed);
        q.y = fbm(st * uWarpScale + vec2(4.3, 2.8) + vec2(t * 0.8, t) + uSeed);

        vec2 r;
        r.x = fbm(st * uScale + uWarpStrength * q + vec2(1.7, 9.2) + 0.15 * t);
        r.y = fbm(st * uScale + uWarpStrength * q + vec2(8.3, 2.8) + 0.126 * t);

        float f = fbm(st * uScale + r);
        float val = (f + 1.0) * 0.5;
        float mask = smoothstep(uThreshold - uEdgeSoftness, uThreshold + uEdgeSoftness, val);
        float vignette = smoothstep(0.90, 0.18, dist);
        float ink = mask * vignette;

        vec3 normal = normalize(vNormal);
        vec3 viewDir = normalize(cameraPosition - vWorldPos);
        float fresnel = pow(1.0 - max(dot(normal, viewDir), 0.0), 1.8);

        float darkness = 1.0 - ink * (0.82 + uGlow * 0.08);
        darkness -= fresnel * 0.06;
        vec3 multiplyColor = vec3(clamp(darkness, 0.05, 1.0));
        multiplyColor *= mix(1.0, 0.92, dot(uInkColor, vec3(0.33)));
        gl_FragColor = vec4(multiplyColor, ink * 0.95);
      }
    `,
    blending: THREE.MultiplyBlending,
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const blotSphere = new THREE.Mesh(blotGeometry, blotMaterial);
  blotSphere.renderOrder = 2;
  orbGroup.add(blotSphere);

  const glassGeometry = new THREE.SphereGeometry(1.06, 128, 128);
  const glassMaterial = new THREE.ShaderMaterial({
    uniforms: {
      uStrength: { value: current.glow },
      uTint: { value: new THREE.Color(0xeef7ff) },
    },
    vertexShader: `
      varying vec3 vNormal;
      varying vec3 vWorldPos;
      void main() {
        vNormal = normalize(normalMatrix * normal);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform float uStrength;
      uniform vec3 uTint;
      varying vec3 vNormal;
      varying vec3 vWorldPos;
      void main() {
        vec3 n = normalize(vNormal);
        vec3 v = normalize(cameraPosition - vWorldPos);
        float fresnel = pow(1.0 - max(dot(n, v), 0.0), 2.6);
        float glint = pow(max(dot(reflect(-v, n), normalize(vec3(-0.3, 0.8, 0.55))), 0.0), 28.0);
        vec3 color = uTint * (0.12 + fresnel * 0.85) + vec3(glint * 0.85);
        float alpha = 0.08 + fresnel * (0.28 + uStrength * 0.2) + glint * 0.26;
        gl_FragColor = vec4(color, alpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    side: THREE.FrontSide,
  });
  const glassSphere = new THREE.Mesh(glassGeometry, glassMaterial);
  glassSphere.renderOrder = 3;
  orbGroup.add(glassSphere);

  const glowGeometry = new THREE.SphereGeometry(1.085, 96, 96);
  const glowMaterial = new THREE.ShaderMaterial({
    uniforms: {
      uGlow: { value: current.glow },
    },
    vertexShader: `
      varying vec3 vNormal;
      varying vec3 vWorldPos;
      void main() {
        vNormal = normalize(normalMatrix * normal);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform float uGlow;
      varying vec3 vNormal;
      varying vec3 vWorldPos;
      void main() {
        vec3 n = normalize(vNormal);
        vec3 v = normalize(cameraPosition - vWorldPos);
        float fresnel = pow(1.0 - max(dot(n, v), 0.0), 2.3);
        float alpha = fresnel * uGlow * 0.30;
        gl_FragColor = vec4(vec3(0.84, 0.95, 1.0), alpha);
      }
    `,
    blending: THREE.AdditiveBlending,
    transparent: true,
    depthWrite: false,
    side: THREE.BackSide,
  });
  const glowSphere = new THREE.Mesh(glowGeometry, glowMaterial);
  glowSphere.renderOrder = 4;
  orbGroup.add(glowSphere);

  const shadowGeometry = new THREE.CircleGeometry(1.27, 72);
  const shadowMaterial = new THREE.MeshBasicMaterial({
    color: 0x000000,
    transparent: true,
    opacity: 0.22,
  });
  const floorShadow = new THREE.Mesh(shadowGeometry, shadowMaterial);
  floorShadow.rotation.x = -Math.PI * 0.5;
  floorShadow.position.y = -1.35;
  floorShadow.scale.set(1.0, 0.78, 1.0);
  scene.add(floorShadow);

  let hoverBoost = 0.0;
  let zoomLevel = 0.68;
  let targetZoomLevel = 0.68;
  renderer.domElement.addEventListener("pointerenter", () => {
    hoverBoost = 0.14;
  });
  renderer.domElement.addEventListener("pointerleave", () => {
    hoverBoost = 0.0;
  });
  renderer.domElement.addEventListener("pointerdown", () => {
    hoverBoost = 0.28;
  });
  renderer.domElement.addEventListener(
    "wheel",
    (event) => {
      event.preventDefault();
      targetZoomLevel = clamp(targetZoomLevel - event.deltaY * 0.0009, 0.52, 1.2);
    },
    { passive: false }
  );

  function setState(next) {
    if (!stateTuning[next]) return;
    currentState = next;
    target = { ...stateTuning[next] };
    const buttons = document.querySelectorAll(".state-buttons button");
    buttons.forEach((button) => {
      button.classList.toggle("active", button.dataset.state === next);
    });
  }

  document.querySelectorAll(".state-buttons button").forEach((button) => {
    button.addEventListener("click", () => {
      setState(button.dataset.state);
    });
  });

  function resize() {
    const width = host.clientWidth || 1;
    const height = host.clientHeight || 1;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height);
  }
  window.addEventListener("resize", resize);
  resize();

  const clock = new THREE.Clock();
  let pulseTime = 0;

  function animate() {
    const dt = Math.min(clock.getDelta(), 0.033);
    const elapsed = clock.elapsedTime;
    pulseTime += dt;

    current.speed = smoothExp(current.speed, target.speed, 4.0, dt);
    current.warp = smoothExp(current.warp, target.warp, 4.0, dt);
    current.threshold = smoothExp(current.threshold, target.threshold, 4.0, dt);
    current.radialSpeed = smoothExp(current.radialSpeed, target.radialSpeed, 4.0, dt);
    current.glow = smoothExp(current.glow, target.glow, 3.0, dt);
    current.color[0] = smoothExp(current.color[0], target.color[0], 4.0, dt);
    current.color[1] = smoothExp(current.color[1], target.color[1], 4.0, dt);
    current.color[2] = smoothExp(current.color[2], target.color[2], 4.0, dt);
    hoverBoost = smoothExp(hoverBoost, 0.0, 3.4, dt);

    zoomLevel = smoothExp(zoomLevel, targetZoomLevel, 10.0, dt);
    const idlePulse = currentState === "idle" ? 1.0 + Math.sin(pulseTime * 1.5) * 0.02 : 1.0;
    const speakingPulse = currentState === "speaking" ? 1.0 + Math.sin(elapsed * 8.0) * 0.02 : 1.0;
    orbGroup.scale.setScalar(zoomLevel * idlePulse * speakingPulse * (1.0 + hoverBoost * 0.1));
    orbGroup.rotation.y = Math.sin(elapsed * 0.08) * 0.012;
    orbGroup.rotation.x = Math.sin(elapsed * 0.05) * 0.008;

    blotMaterial.uniforms.uTime.value = elapsed;
    blotMaterial.uniforms.uSpeed.value = current.speed;
    blotMaterial.uniforms.uWarpStrength.value = current.warp + hoverBoost * 0.2;
    blotMaterial.uniforms.uThreshold.value = current.threshold;
    blotMaterial.uniforms.uRadialSpeed.value = current.radialSpeed;
    blotMaterial.uniforms.uGlow.value = current.glow + hoverBoost * 0.12;
    blotMaterial.uniforms.uInkColor.value.setRGB(
      current.color[0],
      current.color[1],
      current.color[2]
    );

    glassMaterial.uniforms.uStrength.value = current.glow + hoverBoost * 0.22;
    glowMaterial.uniforms.uGlow.value = current.glow + hoverBoost * 0.22;
    shadowMaterial.opacity = 0.16 + current.glow * 0.1;
    floorShadow.scale.set(zoomLevel * 1.1, zoomLevel * 0.84, 1.0);

    renderer.render(scene, camera);
    requestAnimationFrame(animate);
  }

  setStatus("Orb visual oficial (tecido + rorschach + vidro).");
  animate();
}

boot().catch((error) => {
  console.error(error);
  setStatus("Erro inesperado ao iniciar sandbox.", true);
});
