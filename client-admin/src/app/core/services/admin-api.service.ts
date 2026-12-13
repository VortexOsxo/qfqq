import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { map, Observable } from 'rxjs';
import { Organization, OrganizationAccessStatus, OrganizationInvitation, User } from '../models/admin.models';

@Injectable({ providedIn: 'root' })
export class AdminApiService {
  constructor(private readonly http: HttpClient) {}

  getUsers(): Observable<User[]> {
    return this.http.get<User[]>('/users/all');
  }

  deleteUser(userId: number): Observable<void> {
    return this.http.delete<void>(`/admin-api/users/${userId}`);
  }

  getUserOrganizations(userId: number): Observable<Organization[]> {
    return this.http.get<Organization[]>(`/users/${userId}/orgs`);
  }

  getOrganizationPayingStatus(organizationId: number): Observable<{ accessStatus: OrganizationAccessStatus }> {
    return this.http.get<{ accessStatus: OrganizationAccessStatus }>(`/organizations/${organizationId}/paying`);
  }

  updateOrganizationPayingStatus(organizationId: number, isPaying: boolean): Observable<{ accessStatus: OrganizationAccessStatus }> {
    return this.http.patch<{ accessStatus: OrganizationAccessStatus }>(`/organizations/${organizationId}/paying`, { isPaying });
  }

  getInvitations(): Observable<OrganizationInvitation[]> {
    return this.http.get<OrganizationInvitation[]>('/organizations/invitations/all');
  }

  getOrganizations(): Observable<Organization[]> {
    return this.http.get<Array<[number, string, string]> | Organization[]>('/organizations/all').pipe(
      map((organizations) =>
        organizations.map((organization) =>
          Array.isArray(organization)
            ? { id: organization[0], slug: organization[1], name: organization[2] }
            : organization,
        ),
      ),
    );
  }

  deleteOrganization(organizationId: number): Observable<void> {
    return this.http.delete<void>(`/admin-api/organizations/${organizationId}`);
  }
}
