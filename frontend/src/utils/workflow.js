// Lifecycle statuses. Values must match the backend enums (Phase 3).

export const DONATION_FLOW = [
  { status: 'PENDING', label: 'Pending', description: 'Submitted by the donor and classified by AI. Waiting for an admin to review.' },
  { status: 'APPROVED', label: 'Approved', description: 'Verified by an admin. The items become available inventory for matching.' },
  { status: 'ASSIGNED', label: 'Assigned', description: 'Allocated to an approved request, with a volunteer assigned for pickup.' },
  { status: 'COLLECTED', label: 'Collected', description: 'Picked up from the donor by the volunteer.' },
  { status: 'DELIVERED', label: 'Delivered', description: 'Handed over to the relief organization and recorded.' },
]

export const DONATION_EXITS = [
  { status: 'REJECTED', label: 'Rejected', description: 'Not accepted by an admin; the donor sees the reason.' },
  { status: 'CANCELLED', label: 'Cancelled', description: 'Withdrawn by the donor before collection.' },
]

export const REQUEST_FLOW = [
  { status: 'SUBMITTED', label: 'Submitted', description: 'Posted by a verified relief organization with items, quantities and location.' },
  { status: 'UNDER_REVIEW', label: 'Under review', description: 'An admin reviews the request alongside its AI priority analysis.' },
  { status: 'APPROVED', label: 'Approved', description: 'Eligible for matching. WinterCare AI recommends donations to fulfill it.' },
  { status: 'PARTIALLY_FULFILLED', label: 'Partially fulfilled', description: 'Some items delivered; the remaining quantity stays open for matching.' },
  { status: 'FULFILLED', label: 'Fulfilled', description: 'Every requested quantity has actually been delivered.' },
]
