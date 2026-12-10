import { Component, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AdminApiService } from '../../core/services/admin-api.service';
import { AdminDataService } from '../../core/services/admin-data.service';
import { OrganizationInvitation } from '../../core/models/admin.models';
import { IconComponent } from '../../shared/icon/icon.component';
import { TranslatePipe } from '../../shared/translate.pipe';

@Component({
  selector: 'app-invitations',
  imports: [FormsModule, IconComponent, TranslatePipe],
  templateUrl: './invitations.component.html',
  styleUrl: './invitations.component.scss',
})
export class InvitationsComponent {
  readonly min = Math.min;
  readonly invitations = signal<OrganizationInvitation[]>([]);
  readonly loading = signal(false);
  readonly loaded = signal(false);
  readonly error = signal('');
  readonly search = signal('');
  readonly organization = signal('all');
  readonly sort = signal('email');
  readonly page = signal(1);
  readonly pageSize = 10;
  readonly copiedEmail = signal('');

  readonly filteredInvitations = computed(() => {
    const query = this.search().trim().toLowerCase();
    const organization = this.organization();
    const invitations = this.invitations().filter((invitation) =>
      (organization === 'all' || invitation.orgId === Number(organization)) &&
      `${invitation.email} ${this.organizationName(invitation)} ${invitation.roleId}`.toLowerCase().includes(query),
    );
    return invitations.sort((a, b) => {
      switch (this.sort()) {
        case 'organization': return this.organizationName(a).localeCompare(this.organizationName(b)) || a.email.localeCompare(b.email);
        case 'role': return a.roleId - b.roleId || a.email.localeCompare(b.email);
        default: return a.email.localeCompare(b.email);
      }
    });
  });
  readonly pageCount = computed(() => Math.max(1, Math.ceil(this.filteredInvitations().length / this.pageSize)));
  readonly visibleInvitations = computed(() => {
    const page = Math.min(this.page(), this.pageCount());
    return this.filteredInvitations().slice((page - 1) * this.pageSize, page * this.pageSize);
  });

  constructor(private readonly api: AdminApiService, readonly data: AdminDataService) {
    this.data.load();
    this.load();
  }

  load(force = false): void {
    if (this.loading() || (this.loaded() && !force)) return;
    this.loading.set(true);
    this.error.set('');
    this.api.getInvitations().subscribe({
      next: (invitations) => {
        this.invitations.set(invitations);
        this.loaded.set(true);
        this.loading.set(false);
      },
      error: () => {
        this.error.set('We couldn’t load the invitations. Check your connection and try again.');
        this.loading.set(false);
      },
    });
  }

  updateSearch(value: string): void {
    this.search.set(value);
    this.page.set(1);
  }

  clearFilters(): void {
    this.search.set('');
    this.organization.set('all');
    this.page.set(1);
  }

  copyEmail(email: string): void {
    void navigator.clipboard.writeText(email).then(() => this.copiedEmail.set(email));
  }

  organizationName(invitation: OrganizationInvitation): string {
    return this.data.organizations().find((organization) => organization.id === invitation.orgId)?.name ?? `Organization #${invitation.orgId}`;
  }

  emailInitials(email: string): string {
    return email.slice(0, 2).toUpperCase();
  }
}
