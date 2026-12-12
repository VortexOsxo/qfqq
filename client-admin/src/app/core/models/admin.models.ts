export interface User {
  id: number;
  firstName: string;
  lastName: string;
  email: string;
  organizationId?: number | null;
  organizationName?: string | null;
}

export type OrganizationAccessStatus = 'paidAccess' | 'freeTrialAccess' | 'noAccess';

export interface Organization {
  id: number;
  slug: string;
  name: string;
  isPaying?: boolean;
  accessStatus?: OrganizationAccessStatus;
}

export function organizationStatusLabel(organization: Organization): string {
  if (organization.accessStatus === 'paidAccess') return 'Paying';
  if (organization.accessStatus === 'noAccess') return 'Free trial expired';
  return 'Free trial';
}

export interface OrganizationInvitation {
  orgId: number;
  email: string;
  roleId: number;
}

export function userInitials(user: Pick<User, 'firstName' | 'lastName'>): string {
  return `${user.firstName.charAt(0)}${user.lastName.charAt(0)}`.toUpperCase();
}

export function organizationInitials(organization: Pick<Organization, 'name'>): string {
  return organization.name
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word.charAt(0))
    .join('')
    .toUpperCase();
}
