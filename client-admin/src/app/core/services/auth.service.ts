import { Injectable, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, tap } from 'rxjs';

const TOKEN_KEY = 'qfqq_admin_token';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly tokenState = signal(localStorage.getItem(TOKEN_KEY));
  readonly isAuthenticated = this.tokenState.asReadonly();

  constructor(private readonly http: HttpClient) {}

  get token(): string | null {
    return this.tokenState();
  }

  login(password: string): Observable<{ token: string }> {
    return this.http.post<{ token: string }>('/auth/admin-login', { password }).pipe(
      tap(({ token }) => {
        localStorage.setItem(TOKEN_KEY, token);
        this.tokenState.set(token);
      }),
    );
  }

  logout(): void {
    localStorage.removeItem(TOKEN_KEY);
    this.tokenState.set(null);
  }
}
