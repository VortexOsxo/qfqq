import { Component, computed } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { AdminDataService } from '../../core/services/admin-data.service';
import { organizationInitials, userInitials } from '../../core/models/admin.models';
import { IconComponent } from '../../shared/icon/icon.component';
import { TranslatePipe } from '../../shared/translate.pipe';

@Component({
  selector: 'app-overview',
  imports: [DecimalPipe, RouterLink, IconComponent, TranslatePipe],
  templateUrl: './overview.component.html',
  styleUrl: './overview.component.scss',
})
export class OverviewComponent {
  readonly userInitials = userInitials;
  readonly organizationInitials = organizationInitials;
  readonly recentUsers = computed(() => [...this.data.users()].sort((a, b) => b.id - a.id).slice(0, 5));
  readonly recentOrganizations = computed(() => [...this.data.organizations()].sort((a, b) => b.id - a.id).slice(0, 5));
  readonly averageUsers = computed(() => {
    const count = this.data.organizations().length;
    return count ? this.data.users().length / count : 0;
  });

  constructor(readonly data: AdminDataService) {
    this.data.load();
  }
}
