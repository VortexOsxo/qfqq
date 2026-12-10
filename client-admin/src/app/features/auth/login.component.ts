import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../../core/services/auth.service';
import { IconComponent } from '../../shared/icon/icon.component';
import { TranslatePipe } from '../../shared/translate.pipe';
import { TranslationService } from '../../core/services/translation.service';

@Component({
  selector: 'app-login',
  imports: [FormsModule, IconComponent, TranslatePipe],
  templateUrl: './login.component.html',
  styleUrl: './login.component.scss',
})
export class LoginComponent {
  password = '';
  readonly showPassword = signal(false);
  readonly loading = signal(false);
  readonly error = signal('');

  constructor(private readonly auth: AuthService, private readonly router: Router, readonly i18n: TranslationService) {}

  login(): void {
    if (!this.password || this.loading()) return;

    this.loading.set(true);
    this.error.set('');
    this.auth.login(this.password).subscribe({
      next: () => void this.router.navigate(['/overview']),
      error: () => {
        this.error.set('The password you entered is incorrect. Please try again.');
        this.loading.set(false);
      },
    });
  }
}
