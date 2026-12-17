import { Boxes, ClipboardList, HandHeart, Route, Sparkles, Truck, Users } from 'lucide-react'
import { ROLES } from './roles'

const { DONOR, VOLUNTEER, ORGANIZATION, ADMIN } = ROLES

/**
 * Sections of the signed-in app (/app/<path>).
 * Single source of truth for the sidebar AND the role-based route guards.
 * `label` and `description` may be a string or an object keyed by role.
 */
export const APP_SECTIONS = [
  {
    path: 'donations',
    icon: HandHeart,
    roles: [DONOR, ADMIN],
    label: { [DONOR]: 'My donations', [ADMIN]: 'Donations' },
    description: {
      [DONOR]:
        'Describe what you would like to give in plain language. WinterCare AI structures it, and you can follow approval, pickup and delivery.',
      [ADMIN]: 'Review incoming donations, check the AI classification, and approve or reject them.',
    },
  },
  {
    path: 'requests',
    icon: ClipboardList,
    roles: [ORGANIZATION, ADMIN],
    label: 'Relief requests',
    description: {
      [ORGANIZATION]: 'Tell us what your community needs - items, quantities, location and urgency - and track fulfillment.',
      [ADMIN]: 'Review relief requests and their AI priority analysis before approving them.',
    },
  },
  {
    path: 'matching',
    icon: Sparkles,
    roles: [ADMIN, ORGANIZATION],
    label: { [ADMIN]: 'AI matching', [ORGANIZATION]: 'Matches' },
    description: {
      [ADMIN]: 'Ranked donation-to-request recommendations with match scores and explanations, ready for your approval.',
      [ORGANIZATION]: 'See which donations WinterCare AI recommends for your requests, and why.',
    },
  },
  {
    path: 'tasks',
    icon: Truck,
    roles: [VOLUNTEER],
    label: 'My tasks',
    description: 'Accept pickup and delivery assignments, update their status from the field and see your activity history.',
  },
  {
    path: 'distribution',
    icon: Route,
    roles: [ADMIN],
    label: 'Distribution',
    description: 'Track every approved allocation from pickup to delivery.',
  },
  {
    path: 'inventory',
    icon: Boxes,
    roles: [ADMIN],
    label: 'Inventory',
    description: 'Approved, unallocated winter essentials by category, quantity and condition.',
  },
  {
    path: 'users',
    icon: Users,
    roles: [ADMIN],
    label: 'Users & organizations',
    description: 'Manage accounts and verify relief organizations before they can receive donations.',
  },
]

/** Resolve a value that may be per-role ({ donor: 'x', admin: 'y' }) or shared ('x'). */
export function forRole(value, role) {
  return typeof value === 'string' ? value : value[role]
}

/** Sections visible to a role, in sidebar order. */
export function sectionsFor(role) {
  return APP_SECTIONS.filter((section) => section.roles.includes(role))
}
