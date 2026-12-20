import * as THREE from 'three'

// Simple deterministic PRNG so every planet looks identical across reloads
function mulberry32(seed) {
  let a = seed >>> 0
  return function () {
    a |= 0
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

const cache = new Map()

function makeCanvas(w = 512, h = 256) {
  const c = document.createElement('canvas')
  c.width = w
  c.height = h
  return c
}

function toTexture(canvas, srgb = true) {
  const tex = new THREE.CanvasTexture(canvas)
  tex.wrapS = THREE.RepeatWrapping
  tex.wrapT = THREE.ClampToEdgeWrapping
  if (srgb) tex.colorSpace = THREE.SRGBColorSpace
  tex.anisotropy = 4
  tex.needsUpdate = true
  return tex
}

export function getSunTexture() {
  if (cache.has('sun')) return cache.get('sun')
  const c = makeCanvas(512, 256)
  const ctx = c.getContext('2d')
  const rng = mulberry32(42)

  const grad = ctx.createLinearGradient(0, 0, 0, 256)
  grad.addColorStop(0, '#FF7B00')
  grad.addColorStop(0.5, '#FFD045')
  grad.addColorStop(1, '#FF6A00')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 512, 256)

  for (let i = 0; i < 420; i++) {
    const x = rng() * 512
    const y = rng() * 256
    const r = 4 + rng() * 20
    const g = ctx.createRadialGradient(x, y, 0, x, y, r)
    if (rng() > 0.42) {
      g.addColorStop(0, 'rgba(255, 250, 200, 0.55)')
      g.addColorStop(1, 'rgba(255, 160, 20, 0)')
    } else {
      g.addColorStop(0, 'rgba(180, 48, 0, 0.45)')
      g.addColorStop(1, 'rgba(255, 100, 0, 0)')
    }
    ctx.fillStyle = g
    ctx.beginPath()
    ctx.arc(x, y, r, 0, Math.PI * 2)
    ctx.fill()
  }

  const tex = toTexture(c, true)
  cache.set('sun', tex)
  return tex
}

export function getGlowSpriteTexture(inner, mid, outer) {
  const key = `glow-${inner}-${mid}`
  if (cache.has(key)) return cache.get(key)
  const c = makeCanvas(256, 256)
  const ctx = c.getContext('2d')
  const g = ctx.createRadialGradient(128, 128, 6, 128, 128, 128)
  g.addColorStop(0, inner)
  g.addColorStop(0.32, mid)
  g.addColorStop(1, outer)
  ctx.fillStyle = g
  ctx.fillRect(0, 0, 256, 256)
  const tex = toTexture(c, true)
  cache.set(key, tex)
  return tex
}

export function getPlanetTexture(type, seed = 1) {
  const key = `planet-${type}-${seed}`
  if (cache.has(key)) return cache.get(key)
  const c = makeCanvas(512, 256)
  const ctx = c.getContext('2d')
  const rng = mulberry32(seed * 997 + 13)

  if (type === 'earth') {
    const ocean = ctx.createLinearGradient(0, 0, 0, 256)
    ocean.addColorStop(0, '#0D2F6B')
    ocean.addColorStop(0.5, '#1253A4')
    ocean.addColorStop(1, '#0C2B5E')
    ctx.fillStyle = ocean
    ctx.fillRect(0, 0, 512, 256)

    // Continents
    for (let i = 0; i < 42; i++) {
      const x = rng() * 512
      const y = 36 + rng() * 184
      const rx = 18 + rng() * 44
      const ry = 10 + rng() * 26
      ctx.fillStyle = rng() > 0.35 ? '#2D7D46' : '#8C7A4D'
      ctx.beginPath()
      ctx.ellipse(x, y, rx, ry, rng() * Math.PI, 0, Math.PI * 2)
      ctx.fill()
    }
    // Polar ice caps
    ctx.fillStyle = 'rgba(235, 245, 255, 0.85)'
    ctx.fillRect(0, 0, 512, 16)
    ctx.fillRect(0, 240, 512, 16)
  } else if (type === 'earth-clouds') {
    ctx.clearRect(0, 0, 512, 256)
    for (let i = 0; i < 75; i++) {
      const x = rng() * 512
      const y = 20 + rng() * 216
      const rx = 16 + rng() * 46
      const ry = 5 + rng() * 13
      ctx.fillStyle = `rgba(255, 255, 255, ${0.18 + rng() * 0.32})`
      ctx.beginPath()
      ctx.ellipse(x, y, rx, ry, (rng() - 0.5) * 0.4, 0, Math.PI * 2)
      ctx.fill()
    }
  } else if (type === 'mars') {
    const bg = ctx.createLinearGradient(0, 0, 0, 256)
    bg.addColorStop(0, '#8A3A20')
    bg.addColorStop(0.5, '#C45A32')
    bg.addColorStop(1, '#7D321B')
    ctx.fillStyle = bg
    ctx.fillRect(0, 0, 512, 256)

    for (let i = 0; i < 90; i++) {
      const x = rng() * 512
      const y = rng() * 256
      const r = 3 + rng() * 16
      ctx.fillStyle = rng() > 0.5 ? 'rgba(92, 32, 16, 0.38)' : 'rgba(232, 134, 82, 0.28)'
      ctx.beginPath()
      ctx.arc(x, y, r, 0, Math.PI * 2)
      ctx.fill()
    }
    ctx.fillStyle = 'rgba(240, 224, 214, 0.5)'
    ctx.fillRect(0, 0, 512, 8)
  } else if (type === 'jupiter') {
    const palette = ['#D8B48E', '#B77D52', '#EFE0CA', '#9C5C3B', '#C99B72', '#E5CEAF', '#874D32']
    let y = 0
    let idx = 0
    while (y < 256) {
      const bandH = 12 + rng() * 24
      ctx.fillStyle = palette[idx % palette.length]
      ctx.fillRect(0, y, 512, bandH + 2)
      y += bandH
      idx++
    }
    for (let i = 0; i < 40; i++) {
      ctx.fillStyle = rng() > 0.5 ? 'rgba(255,244,225,0.16)' : 'rgba(110,55,30,0.2)'
      ctx.beginPath()
      ctx.ellipse(rng() * 512, rng() * 256, 30 + rng() * 60, 4 + rng() * 7, 0, 0, Math.PI * 2)
      ctx.fill()
    }
    // Great storm oval
    const sg = ctx.createRadialGradient(320, 152, 4, 320, 152, 34)
    sg.addColorStop(0, '#B9472B')
    sg.addColorStop(0.6, '#D9744A')
    sg.addColorStop(1, 'rgba(217, 116, 74, 0)')
    ctx.fillStyle = sg
    ctx.beginPath()
    ctx.ellipse(320, 152, 36, 18, 0, 0, Math.PI * 2)
    ctx.fill()
  } else if (type === 'saturn') {
    const palette = ['#E8D6A4', '#CBB37B', '#F2E5BE', '#B89E68', '#DFCA93']
    let y = 0
    let idx = 0
    while (y < 256) {
      const h = 10 + rng() * 22
      ctx.fillStyle = palette[idx % palette.length]
      ctx.fillRect(0, y, 512, h + 2)
      y += h
      idx++
    }
    for (let i = 0; i < 28; i++) {
      ctx.fillStyle = 'rgba(255,250,230,0.16)'
      ctx.fillRect(0, rng() * 256, 512, 3 + rng() * 5)
    }
  } else if (type === 'neptune') {
    const bg = ctx.createLinearGradient(0, 0, 0, 256)
    bg.addColorStop(0, '#12296E')
    bg.addColorStop(0.5, '#1F4FB8')
    bg.addColorStop(1, '#0F215A')
    ctx.fillStyle = bg
    ctx.fillRect(0, 0, 512, 256)
    for (let i = 0; i < 36; i++) {
      ctx.fillStyle = rng() > 0.45 ? 'rgba(92, 210, 255, 0.22)' : 'rgba(24, 52, 130, 0.35)'
      ctx.beginPath()
      ctx.ellipse(rng() * 512, rng() * 256, 40 + rng() * 70, 3 + rng() * 6, 0, 0, Math.PI * 2)
      ctx.fill()
    }
  } else {
    // Rocky moon-like planet
    ctx.fillStyle = '#7C838E'
    ctx.fillRect(0, 0, 512, 256)
    for (let i = 0; i < 120; i++) {
      const x = rng() * 512
      const y = rng() * 256
      const r = 3 + rng() * 14
      ctx.fillStyle = rng() > 0.5 ? 'rgba(58, 63, 72, 0.45)' : 'rgba(176, 184, 196, 0.32)'
      ctx.beginPath()
      ctx.arc(x, y, r, 0, Math.PI * 2)
      ctx.fill()
    }
  }

  const tex = toTexture(c, true)
  cache.set(key, tex)
  return tex
}

export function getSaturnRingTexture() {
  if (cache.has('saturn-ring')) return cache.get('saturn-ring')
  const c = makeCanvas(512, 32)
  const ctx = c.getContext('2d')
  const grad = ctx.createLinearGradient(0, 0, 512, 0)
  grad.addColorStop(0.0, 'rgba(180, 158, 118, 0.0)')
  grad.addColorStop(0.14, 'rgba(220, 198, 150, 0.55)')
  grad.addColorStop(0.38, 'rgba(240, 224, 180, 0.85)')
  grad.addColorStop(0.48, 'rgba(160, 140, 102, 0.12)') // Cassini division
  grad.addColorStop(0.55, 'rgba(226, 204, 156, 0.78)')
  grad.addColorStop(0.82, 'rgba(196, 174, 130, 0.42)')
  grad.addColorStop(1.0, 'rgba(180, 158, 118, 0.0)')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 512, 32)
  const tex = toTexture(c, true)
  tex.wrapS = THREE.ClampToEdgeWrapping
  cache.set('saturn-ring', tex)
  return tex
}
