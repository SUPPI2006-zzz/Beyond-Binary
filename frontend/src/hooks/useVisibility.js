import { useEffect, useRef, useState } from 'react'

export function useInView(options = { threshold: 0.15 }) {
  const ref = useRef(null)
  const [inView, setInView] = useState(false)

  useEffect(() => {
    const node = ref.current
    if (!node || typeof IntersectionObserver === 'undefined') {
      setInView(true)
      return undefined
    }
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        setInView(true)
      } else if (options.triggerOnce === false) {
        setInView(false)
      }
    }, options)
    observer.observe(node)
    return () => observer.disconnect()
  }, [options.threshold, options.triggerOnce]) // eslint-disable-line react-hooks/exhaustive-deps

  return [ref, inView]
}

export function usePageVisibility() {
  const [visible, setVisible] = useState(() =>
    typeof document === 'undefined' ? true : document.visibilityState === 'visible',
  )

  useEffect(() => {
    if (typeof document === 'undefined') return undefined
    const handle = () => setVisible(document.visibilityState === 'visible')
    document.addEventListener('visibilitychange', handle)
    return () => document.removeEventListener('visibilitychange', handle)
  }, [])

  return visible
}
