/**
 * Browser-side Ed25519 signature verification using WebCrypto (public key only — never private keys).
 * Falls back cleanly with an explicit capability status when the browser runtime lacks Ed25519 WebCrypto.
 */

function b64UrlToBytes(b64) {
  const norm = String(b64 || '').replace(/-/g, '+').replace(/_/g, '/')
  const pad = norm.length % 4 === 0 ? norm : norm + '='.repeat(4 - (norm.length % 4))
  const bin = atob(pad)
  const out = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i += 1) out[i] = bin.charCodeAt(i)
  return out
}

function pemToSpkiBytes(pem) {
  const b64 = String(pem || '')
    .replace(/-----BEGIN PUBLIC KEY-----/g, '')
    .replace(/-----END PUBLIC KEY-----/g, '')
    .replace(/\s+/g, '')
  return b64UrlToBytes(b64)
}

export async function verifyEd25519InBrowser({ canonicalPayload, signatureB64, publicKeyPem }) {
  if (typeof globalThis === 'undefined' || !globalThis.crypto?.subtle) {
    return { supported: false, verified: false, reason: 'WebCrypto SubtleCrypto unavailable in this runtime.' }
  }
  try {
    const spki = pemToSpkiBytes(publicKeyPem)
    const key = await globalThis.crypto.subtle.importKey('spki', spki, { name: 'Ed25519' }, false, ['verify'])
    const sig = b64UrlToBytes(signatureB64)
    const data = new TextEncoder().encode(canonicalPayload)
    const ok = await globalThis.crypto.subtle.verify('Ed25519', key, sig, data)
    return { supported: true, verified: Boolean(ok), method: 'WebCrypto-Ed25519-SPKI' }
  } catch (err) {
    return { supported: false, verified: false, reason: err?.message || 'Browser Ed25519 not supported.' }
  }
}
