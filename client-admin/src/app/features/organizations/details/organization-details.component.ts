import { Component, computed, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { AdminApiService } from '../../../core/services/admin-api.service';
import { AdminDataService } from '../../../core/services/admin-data.service';
import { organizationInitials, organizationStatusLabel, userInitials, OrganizationInvitation } from '../../../core/models/admin.models';
import { DeleteConfirmationComponent } from '../../../shared/delete-confirmation/delete-confirmation.component';
import { IconComponent } from '../../../shared/icon/icon.component';
import { TranslatePipe } from '../../../shared/translate.pipe';

@Component({
  selector: 'app-organization-details',
  imports: [RouterLink, IconComponent, TranslatePipe, DeleteConfirmationComponent],
  templateUrl: './organization-details.component.html',
  styleUrl: './organization-details.component.scss',
})
export class OrganizationDetailsComponent {
  readonly organizationInitials = organizationInitials;
  readonly organizationStatusLabel = organizationStatusLabel;
  readonly userInitials = userInitials;
  readonly organizationId: number;
  readonly invitations = signal<OrganizationInvitation[]>([]);
  readonly invitationsLoading = signal(false);
  readonly invitationsError = signal('');
  readonly payingLoading = signal(false);
  readonly payingError = signal('');
  readonly deleting = signal(false);
  readonly confirmingDeletion = signal(false);
  readonly deleteError = signal('');

  readonly organization = computed(() => this.data.organizations().find((organization) => organization.id === this.organizationId) ?? null);
  readonly deleteBlockReason = computed(() => {
    const organization = this.organization();
    if (!organization) return '';
    if (organization.isPaying === true) return 'Paying organizations cannot be deleted.';
    if (organization.isPaying !== false) return 'The paying status is unavailable. Refresh data before deleting this organization.';
    return '';
  });
  readonly users = computed(() => this.data.users()
    .filter((user) => user.organizationId === this.organizationId)
    .sort((a, b) => `${a.firstName} ${a.lastName}`.localeCompare(`${b.firstName} ${b.lastName}`)));
  readonly organizationInvitations = computed(() => this.invitations()
    .filter((invitation) => invitation.orgId === this.organizationId)
    .sort((a, b) => a.email.localeCompare(b.email)));

  constructor(
    readonly data: AdminDataService,
    private readonly api: AdminApiService,
    private readonly router: Router,
    route: ActivatedRoute,
  ) {
    this.organizationId = Number(route.snapshot.paramMap.get('id'));
    this.data.load();
    this.loadInvitations();
  }

  refresh(): void {
    this.data.load(true);
    this.loadInvitations(true);
  }

  loadInvitations(force = false): void {
    if (this.invitationsLoading() || (this.invitations().length && !force)) return;
    this.invitationsLoading.set(true);
    this.invitationsError.set('');
    this.api.getInvitations().subscribe({
      next: (invitations) => {
        this.invitations.set(invitations);
        this.invitationsLoading.set(false);
      },
      error: () => {
        this.invitationsError.set('We couldn’t load the organization invitations.');
        this.invitationsLoading.set(false);
      },
    });
  }

  togglePaying(): void {
    const organization = this.organization();
    if (!organization || this.payingLoading()) return;

    const isPaying = !organization.isPaying;
    this.payingLoading.set(true);
    this.payingError.set('');
    this.api.updateOrganizationPayingStatus(this.organizationId, isPaying).subscribe({
      next: ({ accessStatus }) => {
        this.data.organizations.update((organizations) => organizations.map((item) =>
          item.id === this.organizationId ? { ...item, isPaying, accessStatus } : item,
        ));
        this.payingLoading.set(false);
      },
      error: () => {
        this.payingError.set('We couldn’t update the paying status. Please try again.');
        this.payingLoading.set(false);
      },
    });
  }

  openDeleteConfirmation(): void {
    if (this.deleteBlockReason()) return;
    this.deleteError.set('');
    this.confirmingDeletion.set(true);
  }

  deleteOrganization(confirmation: string): void {
    const organization = this.organization();
    if (!this.confirmingDeletion() || !organization || this.deleteBlockReason() || confirmation !== organization.name || this.deleting() || this.payingLoading() || this.data.loading()) return;

    this.deleting.set(true);
    this.deleteError.set('');
    this.api.deleteOrganization(organization.id).subscribe({
      next: () => {
        this.confirmingDeletion.set(false);
        this.data.organizations.update((organizations) => organizations.filter((item) => item.id !== organization.id));
        this.data.users.update((users) => users.map((user) =>
          user.organizationId === organization.id ? { ...user, organizationId: undefined, organizationName: null } : user,
        ));
        this.deleting.set(false);
        this.data.refreshAfterDeletion();
        void this.router.navigate(['/organizations']);
      },
      error: () => {
        this.deleteError.set('We couldn’t delete the organization. Paying organizations cannot be deleted. Refresh data and try again.');
        this.deleting.set(false);
      },
    });
  }

  avatarClass(): string {
    return `avatar-${this.organizationId % 4}`;
  }
}
