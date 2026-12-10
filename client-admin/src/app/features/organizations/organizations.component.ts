import { Component, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { AdminDataService } from '../../core/services/admin-data.service';
import { organizationInitials } from '../../core/models/admin.models';
import { IconComponent } from '../../shared/icon/icon.component';
import { TranslatePipe } from '../../shared/translate.pipe';

@Component({
  selector: 'app-organizations',
  imports: [FormsModule, IconComponent, TranslatePipe],
  templateUrl: './organizations.component.html',
  styleUrl: './organizations.component.scss',
})
export class OrganizationsComponent {
  readonly organizationInitials = organizationInitials;
  readonly min = Math.min;
  readonly search = signal('');
  readonly sort = signal('name-asc');
  readonly page = signal(1);
  readonly pageSize = 9;

  readonly filteredOrganizations = computed(() => {
    const query = this.search().trim().toLowerCase();
    const organizations = this.data.organizations().filter((organization) =>
      `${organization.name} ${organization.slug} ${organization.id}`.toLowerCase().includes(query),
    );
    return organizations.sort((a, b) => {
      switch (this.sort()) {
        case 'name-desc': return b.name.localeCompare(a.name);
        case 'newest': return b.id - a.id;
        case 'oldest': return a.id - b.id;
        case 'slug': return a.slug.localeCompare(b.slug);
        default: return a.name.localeCompare(b.name);
      }
    });
  });
  readonly pageCount = computed(() => Math.max(1, Math.ceil(this.filteredOrganizations().length / this.pageSize)));
  readonly visibleOrganizations = computed(() => {
    const page = Math.min(this.page(), this.pageCount());
    return this.filteredOrganizations().slice((page - 1) * this.pageSize, page * this.pageSize);
  });

  constructor(readonly data: AdminDataService, private readonly router: Router) {
    this.data.load();
  }

  updateSearch(value: string): void {
    this.search.set(value);
    this.page.set(1);
  }

  openOrganization(id: number): void {
    void this.router.navigate(['/organizations', id]);
  }

  avatarClass(id: number): string {
    return `avatar-${id % 4}`;
  }
}
