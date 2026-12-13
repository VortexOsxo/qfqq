import { Component, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { AdminDataService } from '../../core/services/admin-data.service';
import { AdminApiService } from '../../core/services/admin-api.service';
import { userInitials } from '../../core/models/admin.models';
import { DeleteConfirmationComponent } from '../../shared/delete-confirmation/delete-confirmation.component';
import { IconComponent } from '../../shared/icon/icon.component';
import { TranslatePipe } from '../../shared/translate.pipe';

@Component({
  selector: 'app-users',
  imports: [FormsModule, IconComponent, TranslatePipe, DeleteConfirmationComponent],
  templateUrl: './users.component.html',
  styleUrl: './users.component.scss',
})
export class UsersComponent {
  readonly userInitials = userInitials;
  readonly min = Math.min;
  readonly search = signal('');
  readonly organization = signal('all');
  readonly sort = signal('name-asc');
  readonly page = signal(1);
  readonly pageSize = 10;
  readonly selectedId = signal<number | null>(null);
  readonly copied = signal(false);
  readonly deleting = signal(false);
  readonly confirmingDeletion = signal(false);
  readonly deleteError = signal('');

  readonly filteredUsers = computed(() => {
    const query = this.search().trim().toLowerCase();
    const organization = this.organization();
    const users = this.data.users().filter((user) =>
      (organization === 'all' ||
        (organization === 'none' && user.organizationId === null) ||
        user.organizationId === Number(organization)) &&
      `${user.firstName} ${user.lastName} ${user.email} ${user.id}`.toLowerCase().includes(query),
    );
    return users.sort((a, b) => {
      switch (this.sort()) {
        case 'name-desc': return `${b.firstName} ${b.lastName}`.localeCompare(`${a.firstName} ${a.lastName}`);
        case 'newest': return b.id - a.id;
        case 'oldest': return a.id - b.id;
        case 'email': return a.email.localeCompare(b.email);
        default: return `${a.firstName} ${a.lastName}`.localeCompare(`${b.firstName} ${b.lastName}`);
      }
    });
  });
  readonly pageCount = computed(() => Math.max(1, Math.ceil(this.filteredUsers().length / this.pageSize)));
  readonly visibleUsers = computed(() => {
    const page = Math.min(this.page(), this.pageCount());
    return this.filteredUsers().slice((page - 1) * this.pageSize, page * this.pageSize);
  });
  readonly selectedUser = computed(() => this.data.users().find((user) => user.id === this.selectedId()) ?? null);

  constructor(readonly data: AdminDataService, private readonly api: AdminApiService, route: ActivatedRoute) {
    this.data.load();
    route.queryParamMap.subscribe((params) => {
      const id = Number(params.get('user'));
      if (id) this.selectedId.set(id);
    });
  }

  updateSearch(value: string): void {
    this.search.set(value);
    this.page.set(1);
  }

  updateOrganization(value: string): void {
    this.organization.set(value);
    this.page.set(1);
  }

  clearFilters(): void {
    this.search.set('');
    this.organization.set('all');
    this.page.set(1);
  }

  openUser(id: number): void {
    if (this.deleting()) return;
    this.copied.set(false);
    this.deleteError.set('');
    this.selectedId.set(id);
  }

  openDeleteConfirmation(): void {
    this.deleteError.set('');
    this.confirmingDeletion.set(true);
  }

  deleteUser(confirmation: string): void {
    const user = this.selectedUser();
    if (!this.confirmingDeletion() || !user || confirmation !== user.email || user.organizationId !== null || this.deleting() || this.data.loading()) return;

    this.deleting.set(true);
    this.deleteError.set('');
    this.api.deleteUser(user.id).subscribe({
      next: () => {
        this.confirmingDeletion.set(false);
        this.data.users.update((users) => users.filter((item) => item.id !== user.id));
        this.page.set(Math.min(this.page(), this.pageCount()));
        if (this.selectedId() === user.id) this.selectedId.set(null);
        this.deleting.set(false);
        this.data.refreshAfterDeletion();
      },
      error: () => {
        this.deleteError.set('We couldn’t delete the user. They must not belong to an organization. Please refresh and try again.');
        this.deleting.set(false);
      },
    });
  }

  copyEmail(email: string): void {
    void navigator.clipboard.writeText(email).then(() => this.copied.set(true));
  }
}
