/**
 * Warmth Map geometry: an equirectangular projection of the supported cities, drawn without
 * national or state borders. Longitude is scaled by cos(30°) so distances look right at
 * north Indian latitudes. The three north-eastern cities sit in an inset with its own scale
 * (top right), so the western Himalaya and the plains, where most cities are, stay legible.
 */

const K = Math.cos((30 * Math.PI) / 180)

const MAIN = { lon0: 73.9, lon1: 81.9, lat0: 25.9, lat1: 34.8, scale: 64 }
export const WIDTH = Math.round((MAIN.lon1 - MAIN.lon0) * K * MAIN.scale) // 443
export const HEIGHT = Math.round((MAIN.lat1 - MAIN.lat0) * MAIN.scale) // 570

const INSET_SCALE = 40
const INSET_BOUNDS = { lon0: 87.8, lon1: 92.3, lat0: 25.1, lat1: 27.9 }
export const INSET = {
  ...INSET_BOUNDS,
  width: Math.round((INSET_BOUNDS.lon1 - INSET_BOUNDS.lon0) * K * INSET_SCALE),
  height: Math.round((INSET_BOUNDS.lat1 - INSET_BOUNDS.lat0) * INSET_SCALE),
  x: 0,
  y: 10,
}
INSET.x = WIDTH - INSET.width - 10

export function project(latitude, longitude) {
  if (longitude > INSET.lon0 - 1) {
    return {
      x: INSET.x + (longitude - INSET.lon0) * K * INSET_SCALE,
      y: INSET.y + (INSET.lat1 - latitude) * INSET_SCALE,
      inset: true,
    }
  }
  return { x: (longitude - MAIN.lon0) * K * MAIN.scale, y: (MAIN.lat1 - latitude) * MAIN.scale, inset: false }
}

/** Faint latitude/longitude lines every 2° (the only reference lines: no borders). */
export const GRATICULE = {
  latitudes: [28, 30, 32, 34].map((lat) => ({ lat, y: (MAIN.lat1 - lat) * MAIN.scale })),
  longitudes: [76, 78, 80].map((lon) => ({ lon, x: (lon - MAIN.lon0) * K * MAIN.scale })),
}

/** Which side of its marker each city's label sits on, so close neighbours do not collide. */
export const LABEL_SIDE = {
  Srinagar: 'right',
  Jammu: 'right',
  Leh: 'left',
  Dharamshala: 'left',
  Manali: 'right',
  Shimla: 'right',
  Chandigarh: 'left',
  Mussoorie: 'right-up',
  Dehradun: 'right-down',
  Nainital: 'right',
  Delhi: 'right',
  Jaipur: 'right',
  Lucknow: 'left',
  Gangtok: 'right-up',
  Darjeeling: 'right-down',
  Shillong: 'left',
}

/** Marker radius: area grows with the items still needed. */
export function needRadius(units) {
  return units > 0 ? 5 + Math.sqrt(units) * 1.7 : 0
}

/**
 * A gentle curve from a to b, bending left of the direction of travel. Each end is trimmed
 * along the curve (by trimStart and trimEnd) so it stops at the marker's edge. Short hops bend
 * more, so a flow between neighbouring cities still reads as an arrow.
 */
export function arcPath(a, b, trimStart = 0, trimEnd = 0) {
  const dx = b.x - a.x
  const dy = b.y - a.y
  const length = Math.hypot(dx, dy) || 1
  const bend = length < 40 ? Math.max(12, length * 0.45) : Math.min(70, length * 0.28)
  const c = { x: (a.x + b.x) / 2 + (dy / length) * bend, y: (a.y + b.y) / 2 - (dx / length) * bend }
  const towards = (from, to, distance) => {
    const span = Math.hypot(to.x - from.x, to.y - from.y) || 1
    const t = Math.min(distance / span, 0.45)
    return { x: from.x + (to.x - from.x) * t, y: from.y + (to.y - from.y) * t }
  }
  const start = towards(a, c, trimStart)
  const end = towards(b, c, trimEnd)
  const f = (n) => n.toFixed(1)
  return {
    d: `M${f(start.x)},${f(start.y)} Q${f(c.x)},${f(c.y)} ${f(end.x)},${f(end.y)}`,
    mid: { x: (start.x + 2 * c.x + end.x) / 4, y: (start.y + 2 * c.y + end.y) / 4 },
  }
}
