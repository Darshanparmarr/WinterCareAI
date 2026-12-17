import { BuildingComplex, HandHeart, ShieldCheck, Truck } from 'lucide-react'

// Role identifiers - must match the backend's role values (Phase 3).
export const ROLES = {
  DONOR: 'donor',
  VOLUNTEER: 'volunteer',
  ORGANIZATION: 'organization',
  ADMIN: 'admin',
}

export const ROLE_META = {
  [ROLES.DONOR]: {
    label: 'Donor',
    icon: HandHeart,
    summary: 'Give blankets, jackets and other winter essentials, and follow them all the way to delivery.',
  },
  [ROLES.VOLUNTEER]: {
    label: 'Volunteer',
    icon: Truck,
    summary: 'Pick up approved donations and deliver them to relief organizations near you.',
  },
  [ROLES.ORGANIZATION]: {
    label: 'Relief organization',
    icon: BuildingComplex,
    summary: 'Post what your community needs and receive AI-recommended matches from verified donations.',
  },
  [ROLES.ADMIN]: {
    label: 'Administrator',
    icon: ShieldCheck,
    summary: 'Verify organizations, approve donations and review every AI recommendation before it is acted on.',
  },
}

// Admin accounts are created by the platform, never through public registration.
export const SELF_REGISTER_ROLES = [ROLES.DONOR, ROLES.VOLUNTEER, ROLES.ORGANIZATION]
