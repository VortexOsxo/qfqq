import { Component, computed, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { AdminApiService } from '../../../core/services/admin-api.service';
import { AdminDataService } from '../../../core/services/admin-data.service';
import { organizationInitials, organizationStatusLabel, userInitials, OrganizationInvitation } from '../../../core/models/admin.models';
import { IconComponent } from '../../../shared/icon/icon.component';
import { TranslatePipe } from '../../../shared/translate.pipe';

@Component({
  selector: 'app-organization-details',
  imports: [RouterLink, IconComponent, TranslatePipe],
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

  readonly organization = computed(() => this.data.organizations().find((organization) => organization.id === this.organizationId) ?? null);
  readonly users = computed(() => this.data.users()
    .filter((user) => user.organizationId === this.organizationId)
    .sort((a, b) => `${a.firstName} ${a.lastName}`.localeCompare(`${b.firstName} ${b.lastName}`)));
  readonly organizationInvitations = computed(() => this.invitations()
    .filter((invitation) => invitation.orgId === this.organizationId)
    .sort((a, b) => a.email.localeCompare(b.email)));

  constructor(
    readonly data: AdminDataService,
    private readonly api: AdminApiService,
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

  avatarClass(): string {
    return `avatar-${this.organizationId % 4}`;
  }
}
