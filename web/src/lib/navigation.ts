export const ROLE_LABELS: Record<string, string> = {
  LAB_HEAD: 'Laboratory Head',
  LAB_ADMIN: 'Laboratory Admin',
  PROJECT_LEAD: 'Project Lead',
  PROJECT_COORDINATOR: 'Project Coordinator',
}

const ROLE_ORDER = ['LAB_HEAD', 'LAB_ADMIN', 'PROJECT_LEAD', 'PROJECT_COORDINATOR']

export type NavItem = {
  label: string
  to: string
  phase: string | null
}

const NAV: Record<string, NavItem[]> = {
  LAB_HEAD: [
    { label: 'Overview', to: '/', phase: null },
    { label: 'Inventory', to: '/inventory', phase: 'Phase 3' },
    { label: 'Projects', to: '/projects', phase: 'Phase 4' },
    { label: 'Requisitions', to: '/requisitions', phase: 'Phase 5' },
    { label: 'Reports', to: '/reports', phase: 'Phase 10' },
    { label: 'People', to: '/people', phase: 'Phase 2' },
  ],
  LAB_ADMIN: [
    { label: 'Overview', to: '/', phase: null },
    { label: 'Inventory', to: '/inventory', phase: 'Phase 3' },
    { label: 'Projects', to: '/projects', phase: 'Phase 4' },
    { label: 'Approvals', to: '/requisitions', phase: 'Phase 5' },
    { label: 'Reports', to: '/reports', phase: 'Phase 10' },
    { label: 'People', to: '/people', phase: 'Phase 2' },
  ],
  PROJECT_LEAD: [
    { label: 'Overview', to: '/', phase: null },
    { label: 'Catalogue', to: '/catalogue', phase: 'Phase 3' },
    { label: 'Requisitions', to: '/requisitions', phase: 'Phase 5' },
    { label: 'Allocations', to: '/allocations', phase: 'Phase 6' },
    { label: 'Distribution', to: '/distribution', phase: 'Phase 7' },
  ],
  PROJECT_COORDINATOR: [
    { label: 'Overview', to: '/', phase: null },
    { label: 'My chemicals', to: '/my-chemicals', phase: 'Phase 7' },
    { label: 'Usage', to: '/usage', phase: 'Phase 8' },
    { label: 'Safety data', to: '/sds', phase: 'Phase 9' },
  ],
}

export function primaryRole(roleCodes: string[]): string {
  return ROLE_ORDER.find((role) => roleCodes.includes(role)) ?? roleCodes[0] ?? 'LAB_HEAD'
}

export function navigationFor(roleCodes: string[]): NavItem[] {
  return NAV[primaryRole(roleCodes)] ?? NAV.LAB_HEAD
}
