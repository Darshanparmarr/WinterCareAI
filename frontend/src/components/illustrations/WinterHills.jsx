// Decorative winter landscape: layered snowy hills with pine trees.
// Purely visual, so it is hidden from screen readers.

const PINES = [
  { x: 96, y: 168, s: 1 },
  { x: 128, y: 176, s: 0.75 },
  { x: 1180, y: 150, s: 1.1 },
  { x: 1218, y: 160, s: 0.8 },
  { x: 1250, y: 170, s: 0.6 },
  { x: 690, y: 196, s: 0.7 },
]

function Pine({ x, y, s }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <rect x="-2" y="18" width="4" height="10" fill="var(--color-frost-700)" opacity="0.55" />
      <path d="M0 -26 L16 4 H-16 Z" fill="var(--color-frost-400)" />
      <path d="M0 -12 L20 20 H-20 Z" fill="var(--color-frost-400)" />
      <path d="M0 -26 L6 -15 H-6 Z" fill="var(--color-cream-50)" />
    </g>
  )
}

export default function WinterHills({ className }) {
  return (
    <svg
      viewBox="0 0 1440 260"
      preserveAspectRatio="xMidYMax slice"
      className={className}
      aria-hidden="true"
      focusable="false"
    >
      <path
        d="M0 150 C180 92 360 96 540 132 S900 190 1080 142 S1320 84 1440 112 V260 H0 Z"
        fill="var(--color-frost-100)"
      />
      {PINES.map((pine) => (
        <Pine key={`${pine.x}-${pine.y}`} {...pine} />
      ))}
      <path
        d="M0 202 C200 158 420 164 620 192 S1000 232 1200 194 S1380 172 1440 182 V260 H0 Z"
        fill="var(--color-frost-200)"
        opacity="0.6"
      />
      <path d="M0 232 C240 208 520 216 760 233 S1180 252 1440 228 V260 H0 Z" fill="var(--color-cream-100)" />
    </svg>
  )
}
