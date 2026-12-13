import { Injectable, signal } from '@angular/core';
import { forkJoin, map, of, switchMap } from 'rxjs';
import { Organization, User } from '../models/admin.models';
import { AdminApiService } from './admin-api.service';

@Injectable({ providedIn: 'root' })
export class AdminDataService {
  readonly users = signal<User[]>([]);
  readonly organizations = signal<Organization[]>([]);
  readonly loading = signal(false);
  readonly loaded = signal(false);
  readonly error = signal('');
  private reloadPending = false;

  constructor(private readonly api: AdminApiService) {}

  load(force = false): void {
    if (this.loading() || (this.loaded() && !force)) return;

    this.loading.set(true);
    this.error.set('');

    forkJoin({
      users: this.api.getUsers(),
      organizations: this.api.getOrganizations(),
    }).pipe(
      switchMap(({ users, organizations }) => forkJoin({
        userOrganizations: users.length
          ? forkJoin(users.map((user) => this.api.getUserOrganizations(user.id)))
          : of([] as Organization[][]),
        payingStatuses: organizations.length
          ? forkJoin(organizations.map((organization) => this.api.getOrganizationPayingStatus(organization.id)))
          : of([] as { accessStatus: Organization['accessStatus'] }[]),
      }).pipe(
        map(({ userOrganizations, payingStatuses }) => ({
          organizations: organizations.map((organization, index) => ({
            ...organization,
            isPaying: payingStatuses[index].accessStatus === 'paidAccess',
            accessStatus: payingStatuses[index].accessStatus,
          })),
          users: users.map((user, index) => ({
            ...user,
            organizationId: userOrganizations[index][0]?.id ?? null,
            organizationName: userOrganizations[index][0]?.name ?? null,
          })),
        })),
      )),
    ).subscribe({
      next: ({ users, organizations }) => {
        if (this.reloadPending) {
          this.reloadPending = false;
          this.loading.set(false);
          this.load(true);
          return;
        }
        this.users.set(users);
        this.organizations.set(organizations);
        this.loaded.set(true);
        this.loading.set(false);
      },
      error: () => {
        if (this.reloadPending) {
          this.reloadPending = false;
          this.loading.set(false);
          this.load(true);
          return;
        }
        this.error.set('We couldn’t load your data. Check your connection and try again.');
        this.loading.set(false);
      },
    });
  }

  refreshAfterDeletion(): void {
    if (this.loading()) {
      this.reloadPending = true;
    } else {
      this.load(true);
    }
  }
}
