import { Component, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { AdminDataService } from '../../core/services/admin-data.service';
import { userInitials } from '../../core/models/admin.models';
import { IconComponent } from '../../shared/icon/icon.component';
import { TranslatePipe } from '../../shared/translate.pipe';

@Component({
  selector: 'app-users',
  imports: [FormsModule, IconComponent, TranslatePipe],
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

  constructor(readonly data: AdminDataService, route: ActivatedRoute) {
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
    this.copied.set(false);
    this.selectedId.set(id);
  }

  copyEmail(email: string): void {
    void navigator.clipboard.writeText(email).then(() => this.copied.set(true));
  }
}
