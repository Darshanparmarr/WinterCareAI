import { useId, useMemo, useState } from 'react'
import { cn } from '../../utils/cn'
import { COLD_WAVE_LEVELS, LEVEL_FILL, formatTemp } from '../../utils/coldwave'
import ColdWaveBadge from '../weather/ColdWaveBadge'
import { GRATICULE, HEIGHT, INSET, LABEL_SIDE, WIDTH, arcPath, needRadius, project } from './geo'

const STOCK = '#059669' // emerald-600
const FLOW_STYLE = {
  delivered: { stroke: '#059669', dash: undefined, label: 'Delivered' },
  on_the_way: { stroke: '#3f5b75', dash: '6 5', label: 'On the way' },
  proposed: { stroke: '#2a2e35', dash: '2 5', label: 'Proposed by AI, awaiting approval' },
}
const FLOW_ORDER = ['delivered', 'on_the_way', 'proposed']

function flowWidth(units) {
  return 1.5 + Math.sqrt(units) * 0.55
}

function isActive(city) {
  return city.units_needed || city.units_in_stock || city.units_delivered || city.units_on_the_way
}

/** The one figure printed under an active city's name. */
function headline(city) {
  if (city.units_needed) return `needs ${city.units_needed}`
  if (city.units_in_stock) return `${city.units_in_stock} in stock`
  if (city.units_on_the_way) return `${city.units_on_the_way} on the way`
  if (city.units_delivered) return `${city.units_delivered} delivered`
  return null
}

function describeCity(city) {
  const parts = [`${city.city}: ${COLD_WAVE_LEVELS[city.level]?.label ?? city.label}.`]
  if (city.units_needed) {
    parts.push(
      `Needs ${city.units_needed} items for ${city.open_requests} open ${city.open_requests === 1 ? 'request' : 'requests'}${
        city.people_waiting ? `, ${city.people_waiting} people` : ''
      }.`,
    )
  }
  if (city.units_in_stock) parts.push(`${city.units_in_stock} donated items in stock.`)
  if (city.units_delivered) parts.push(`${city.units_delivered} delivered here.`)
  if (city.units_on_the_way) parts.push(`${city.units_on_the_way} on the way here.`)
  return parts.join(' ')
}

function describeFlow(flow) {
  const where = flow.from_city === flow.to_city ? `within ${flow.from_city}` : `${flow.from_city} to ${flow.to_city}`
  return `${flow.units} ${flow.categories.join(', ').toLowerCase()} ${where}: ${FLOW_STYLE[flow.status].label.toLowerCase()}.`
}

/** Marker sizes: `r` sized by need (0 when none), `m` the dot drawn, `body` with the stock ring. */
function cityGeometry(city, localFlows) {
  const r = needRadius(city.units_needed)
  const m = r || (city.level !== 'normal' ? 5 : isActive(city) ? 4 : 3)
  const body = city.units_in_stock > 0 ? m + 4.75 : m
  const outer = localFlows ? body + 3.5 + localFlows * 4 : body
  return { ...project(city.latitude, city.longitude), r, m, body, outer }
}

/** Ring radius of the n-th flow that starts and ends in the same city (n from 1). */
function localRingRadius(point, n) {
  return point.body + 2 + n * 4
}

/** A flow's curve, from the edge of one city's marker to the edge of the other's. */
function flowArc(from, to) {
  return arcPath(from, to, from.body + 2, to.body + 3)
}

function labelPlacement(side, x, y, outer) {
  const gap = outer + 4
  switch (side) {
    case 'left':
      return { x: x - gap, y: y + 3.5, anchor: 'end' }
    case 'right-up':
      return { x: x + gap, y: y - 3, anchor: 'start' }
    case 'right-down':
      return { x: x + gap, y: y + 10, anchor: 'start' }
    case 'below':
      return { x, y: y + gap + 8, anchor: 'middle' }
    default:
      return { x: x + gap, y: y + 3.5, anchor: 'start' }
  }
}

function Tooltip({ target, children }) {
  const left = (target.x / WIDTH) * 100
  const top = (target.y / HEIGHT) * 100
  const below = target.y < HEIGHT * 0.22
  const shiftX = target.x > WIDTH * 0.66 ? '-100%' : target.x < WIDTH * 0.34 ? '0%' : '-50%'
  return (
    <div
      className="pointer-events-none absolute z-10 w-60 rounded-xl border border-cream-300 bg-white/95 p-3 text-xs shadow-lg backdrop-blur"
      style={{
        left: `${left}%`,
        top: `${top}%`,
        transform: `translate(${shiftX}, ${below ? '18px' : 'calc(-100% - 18px)'})`,
      }}
      role="status"
    >
      {children}
    </div>
  )
}

function CityTooltip({ city }) {
  const rows = [
    ['Still needed', city.units_needed, city.open_requests ? `${city.open_requests} open · ${city.people_waiting} people` : null],
    ['In stock here', city.units_in_stock],
    ['Delivered here', city.units_delivered],
    ['On the way here', city.units_on_the_way],
  ].filter(([, value]) => value)
  return (
    <>
      <p className="font-semibold text-charcoal-900">
        {city.city}
        {city.state !== city.city && <span className="font-normal text-charcoal-500"> · {city.state}</span>}
      </p>
      <div className="mt-1.5">
        {COLD_WAVE_LEVELS[city.level]?.icon ? (
          <ColdWaveBadge outlook={city} showDates={false} showSource={false} />
        ) : (
          <span className="text-charcoal-500">
            No cold wave{city.coldest_low_c != null ? ` · coldest night ${formatTemp(city.coldest_low_c)}` : ''}
          </span>
        )}
      </div>
      {rows.length > 0 ? (
        <dl className="mt-2 space-y-1">
          {rows.map(([label, value, note]) => (
            <div key={label} className="flex items-baseline justify-between gap-3">
              <dt className="text-charcoal-500">
                {label}
                {note && <span className="block text-[11px] text-charcoal-400">{note}</span>}
              </dt>
              <dd className="font-semibold text-charcoal-900 tabular-nums">{value}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="mt-2 text-charcoal-500">No requests, stock or deliveries here yet.</p>
      )}
    </>
  )
}

function FlowTooltip({ flow }) {
  return (
    <>
      <p className="font-semibold text-charcoal-900">
        {flow.from_city === flow.to_city ? `Within ${flow.from_city}` : `${flow.from_city} → ${flow.to_city}`}
      </p>
      <p className="mt-1 text-sm font-semibold text-charcoal-900 tabular-nums">
        {flow.units} <span className="text-xs font-normal text-charcoal-500">{flow.categories.join(', ').toLowerCase()}</span>
      </p>
      <p className="mt-1 flex items-center gap-1.5 text-charcoal-600">
        <svg width="18" height="6" aria-hidden="true">
          <line x1="0" y1="3" x2="18" y2="3" stroke={FLOW_STYLE[flow.status].stroke} strokeWidth="2" strokeDasharray={FLOW_STYLE[flow.status].dash} />
        </svg>
        {FLOW_STYLE[flow.status].label}
      </p>
    </>
  )
}

export function MapLegend({ showProposed, className }) {
  return (
    <div className={cn('flex flex-wrap gap-x-5 gap-y-2 text-xs text-charcoal-500', className)}>
      <span className="inline-flex flex-wrap items-center gap-x-2.5 gap-y-1">
        Colour:
        {['normal', 'watch', 'cold_wave', 'severe_cold_wave'].map((level) => (
          <span key={level} className="inline-flex items-center gap-1 whitespace-nowrap">
            <span className="size-2.5 rounded-full" style={{ background: LEVEL_FILL[level] }} aria-hidden="true" />
            {level === 'normal' ? 'no cold wave' : COLD_WAVE_LEVELS[level].label.toLowerCase()}
          </span>
        ))}
      </span>
      <span className="whitespace-nowrap">Size: items still needed</span>
      <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
        <span className="size-3 rounded-full border-2" style={{ borderColor: STOCK }} aria-hidden="true" />
        donated items in stock
      </span>
      {FLOW_ORDER.filter((status) => showProposed || status !== 'proposed').map((status) => (
        <span key={status} className="inline-flex items-center gap-1.5 whitespace-nowrap">
          <svg width="20" height="6" aria-hidden="true">
            <line x1="0" y1="3" x2="20" y2="3" stroke={FLOW_STYLE[status].stroke} strokeWidth="2.5" strokeDasharray={FLOW_STYLE[status].dash} />
          </svg>
          {FLOW_STYLE[status].label.toLowerCase()}
        </span>
      ))}
    </div>
  )
}

function MapTable({ cities }) {
  const rows = cities.filter(isActive)
  return (
    <details className="group mt-3 text-sm">
      <summary className="cursor-pointer text-xs font-semibold text-orange-700 hover:text-orange-800">Show the map as a table</summary>
      <div className="mt-2 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="text-charcoal-500">
            <tr>
              {['City', 'Cold wave', 'Still needed', 'In stock', 'Delivered', 'On the way'].map((h) => (
                <th key={h} scope="col" className="py-1 pr-3 font-medium">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-cream-200 tabular-nums">
            {rows.map((city) => (
              <tr key={city.city}>
                <th scope="row" className="py-1 pr-3 font-medium text-charcoal-900">
                  {city.city}
                </th>
                <td className="py-1 pr-3">{COLD_WAVE_LEVELS[city.level]?.label ?? city.label}</td>
                <td className="py-1 pr-3">{city.units_needed}</td>
                <td className="py-1 pr-3">{city.units_in_stock}</td>
                <td className="py-1 pr-3">{city.units_delivered}</td>
                <td className="py-1 pr-3">{city.units_on_the_way}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}

/**
 * The Warmth Map: every supported city, sized by what it still needs and coloured by its
 * cold-wave outlook, with lines showing where donated items have gone, are going, or (for
 * admins) are proposed to go. Pure SVG, no borders. `data` is a /warmth-map response.
 */
export default function WarmthMap({ data, className }) {
  const uid = useId().replaceAll(':', '')
  const [active, setActive] = useState(null) // { kind: 'city' | 'flow', key }

  const points = useMemo(() => {
    const local = {}
    for (const flow of data.flows) {
      if (flow.from_city === flow.to_city) local[flow.to_city] = (local[flow.to_city] ?? 0) + 1
    }
    return Object.fromEntries(data.cities.map((city) => [city.city, cityGeometry(city, local[city.city] ?? 0)]))
  }, [data.cities, data.flows])
  const showProposed = data.flows.some((flow) => flow.status === 'proposed')
  const flows = [...data.flows].sort((a, b) => FLOW_ORDER.indexOf(a.status) - FLOW_ORDER.indexOf(b.status))
  // Larger bubbles first, so smaller ones stay on top and clickable.
  const cities = [...data.cities].sort((a, b) => b.units_needed - a.units_needed)
  const localRings = {}

  const activeCity = active?.kind === 'city' ? data.cities.find((c) => c.city === active.key) : null
  const activeFlow = active?.kind === 'flow' ? data.flows[active.key] : null
  const handlers = (target) => ({
    onMouseEnter: () => setActive(target),
    onMouseLeave: () => setActive(null),
    onFocus: () => setActive(target),
    onBlur: () => setActive(null),
  })

  return (
    <figure className={cn('m-0', className)}>
      <div className="relative">
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className="block h-auto w-full" role="group" aria-label="Warmth map of the cities WinterCare covers">
          <defs>
            <linearGradient id={`${uid}-sky`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#e3ecf3" />
              <stop offset="0.55" stopColor="#f3f7fa" />
              <stop offset="1" stopColor="#faf6ee" />
            </linearGradient>
            {Object.entries(FLOW_STYLE).map(([status, style]) => (
              <marker
                key={status}
                id={`${uid}-arrow-${status}`}
                viewBox="0 0 10 10"
                refX="7"
                refY="5"
                markerWidth="8"
                markerHeight="8"
                markerUnits="userSpaceOnUse"
                orient="auto"
              >
                <path d="M0,1 L9,5 L0,9 Z" fill={style.stroke} />
              </marker>
            ))}
          </defs>

          <rect width={WIDTH} height={HEIGHT} rx="18" fill={`url(#${uid}-sky)`} />

          {/* Latitude and longitude every 2° are the only reference lines. */}
          <g stroke="#c9d9e6" strokeWidth="0.75" strokeDasharray="2 4" aria-hidden="true">
            {GRATICULE.latitudes.map(({ lat, y }) => (
              <line key={lat} x1="0" x2={WIDTH} y1={y} y2={y} />
            ))}
            {GRATICULE.longitudes.map(({ lon, x }) => (
              <line key={lon} x1={x} x2={x} y1="0" y2={HEIGHT} />
            ))}
          </g>
          <g fill="#8aa6bf" fontSize="8.5" aria-hidden="true">
            {GRATICULE.latitudes.map(({ lat, y }) => (
              <text key={lat} x="6" y={y - 3}>
                {lat}°N
              </text>
            ))}
            {GRATICULE.longitudes.map(({ lon, x }) => (
              <text key={lon} x={x + 3} y={HEIGHT - 6}>
                {lon}°E
              </text>
            ))}
          </g>

          <g aria-hidden="true">
            <rect x={INSET.x} y={INSET.y} width={INSET.width} height={INSET.height} rx="10" fill="#fdfbf7" fillOpacity="0.85" stroke="#c9d9e6" />
            <text x={INSET.x + 8} y={INSET.y + INSET.height - 7} fontSize="8.5" fill="#8aa6bf">
              North-east (inset, own scale)
            </text>
          </g>

          {/* Flows: delivered, then on the way, then proposed (on top). */}
          <g fill="none" strokeLinecap="round">
            {flows.map((flow) => {
              const index = data.flows.indexOf(flow)
              const style = FLOW_STYLE[flow.status]
              const from = points[flow.from_city]
              const to = points[flow.to_city]
              if (!from || !to) return null
              const width = flowWidth(flow.units)
              const highlighted = active?.kind === 'flow' && active.key === index
              const animated = flow.status !== 'delivered'
              if (flow.from_city === flow.to_city) {
                const ring = (localRings[flow.to_city] = (localRings[flow.to_city] ?? 0) + 1)
                const r = localRingRadius(to, ring)
                return (
                  <g key={index} tabIndex={0} aria-label={describeFlow(flow)} className="outline-none" {...handlers({ kind: 'flow', key: index })}>
                    <circle cx={to.x} cy={to.y} r={r} stroke="transparent" strokeWidth="8" />
                    <circle
                      cx={to.x}
                      cy={to.y}
                      r={r}
                      stroke={style.stroke}
                      strokeWidth={highlighted ? width + 1.5 : Math.min(width, 3)}
                      strokeDasharray={style.dash}
                      strokeOpacity={highlighted ? 1 : 0.8}
                      className={cn(animated && 'motion-safe:animate-dash-flow')}
                    />
                  </g>
                )
              }
              const path = flowArc(from, to)
              return (
                <g key={index} tabIndex={0} aria-label={describeFlow(flow)} className="outline-none" {...handlers({ kind: 'flow', key: index })}>
                  <path d={path.d} stroke="transparent" strokeWidth="14" />
                  <path
                    d={path.d}
                    stroke={style.stroke}
                    strokeWidth={highlighted ? width + 1.5 : width}
                    strokeDasharray={style.dash}
                    strokeOpacity={highlighted ? 1 : 0.85}
                    markerEnd={`url(#${uid}-arrow-${flow.status})`}
                    className={cn(animated && 'motion-safe:animate-dash-flow')}
                  />
                </g>
              )
            })}
          </g>

          {/* Cities */}
          {cities.map((city) => {
            const { x, y, r, m: markerR } = points[city.city]
            const fill = r || city.level !== 'normal' ? LEVEL_FILL[city.level] : isActive(city) ? '#5c616a' : '#a3a7ae'
            const highlighted = active?.kind === 'city' && active.key === city.city
            return (
              <g
                key={city.city}
                tabIndex={0}
                aria-label={describeCity(city)}
                className="cursor-default outline-none"
                {...handlers({ kind: 'city', key: city.city })}
              >
                {city.level === 'severe_cold_wave' && (
                  <circle
                    cx={x}
                    cy={y}
                    r={markerR + 3}
                    fill={LEVEL_FILL.severe_cold_wave}
                    fillOpacity="0.35"
                    className="origin-center [transform-box:fill-box] motion-safe:animate-ping"
                    aria-hidden="true"
                  />
                )}
                <circle cx={x} cy={y} r={markerR + 8} fill="transparent" />
                {city.units_in_stock > 0 && (
                  <circle cx={x} cy={y} r={markerR + 3.5} fill="none" stroke={STOCK} strokeWidth="2.5" />
                )}
                <circle cx={x} cy={y} r={markerR} fill={fill} fillOpacity={r ? 0.9 : 1} stroke="#ffffff" strokeWidth={r ? 2 : 1.5} />
                {highlighted && <circle cx={x} cy={y} r={markerR + 7} fill="none" stroke="#1c1f24" strokeWidth="1.5" />}
              </g>
            )
          })}

          {/* Labels last, with a halo, so lines never cover them. */}
          <g pointerEvents="none" aria-hidden="true" stroke="#faf6ee" strokeWidth="3" paintOrder="stroke" strokeLinejoin="round">
            {data.cities.map((city) => {
              const { x, y, outer } = points[city.city]
              const place = labelPlacement(LABEL_SIDE[city.city], x, y, outer)
              const figure = headline(city)
              return (
                <g key={city.city}>
                  <text
                    x={place.x}
                    y={place.y}
                    textAnchor={place.anchor}
                    fontSize="11"
                    fontWeight={isActive(city) ? 600 : 400}
                    fill={isActive(city) ? '#1c1f24' : '#868b93'}
                  >
                    {city.city}
                  </text>
                  {figure && (
                    <text x={place.x} y={place.y + 11} textAnchor={place.anchor} fontSize="9.5" fill="#3a3f47" className="tabular-nums">
                      {figure}
                    </text>
                  )}
                </g>
              )
            })}
          </g>
        </svg>

        {activeCity && (
          <Tooltip target={points[activeCity.city]}>
            <CityTooltip city={activeCity} />
          </Tooltip>
        )}
        {activeFlow && (
          <Tooltip
            target={
              activeFlow.from_city === activeFlow.to_city
                ? points[activeFlow.to_city]
                : flowArc(points[activeFlow.from_city], points[activeFlow.to_city]).mid
            }
          >
            <FlowTooltip flow={activeFlow} />
          </Tooltip>
        )}
      </div>
      <figcaption className="mt-3">
        <MapLegend showProposed={showProposed} />
        <MapTable cities={data.cities} />
      </figcaption>
    </figure>
  )
}
