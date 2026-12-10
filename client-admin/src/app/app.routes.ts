import { Routes } from '@angular/router';
import { authGuard, guestGuard } from './core/auth.guard';

export const routes: Routes = [
  {
    path: 'login',
    canActivate: [guestGuard],
    loadComponent: () => import('./features/auth/login.component').then((m) => m.LoginComponent),
  },
  {
    path: '',
    canActivate: [authGuard],
    loadComponent: () => import('./layout/admin-shell.component').then((m) => m.AdminShellComponent),
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'overview' },
      {
        path: 'overview',
        loadComponent: () => import('./features/overview/overview.component').then((m) => m.OverviewComponent),
      },
      {
        path: 'users',
        loadComponent: () => import('./features/users/users.component').then((m) => m.UsersComponent),
      },
      {
        path: 'organizations',
        loadComponent: () => import('./features/organizations/organizations.component').then((m) => m.OrganizationsComponent),
      },
      {
        path: 'organizations/:id',
        loadComponent: () => import('./features/organizations/details/organization-details.component').then((m) => m.OrganizationDetailsComponent),
      },
      {
        path: 'invitations',
        loadComponent: () => import('./features/invitations/invitations.component').then((m) => m.InvitationsComponent),
      },
    ],
  },
  { path: '**', redirectTo: '' },
];
