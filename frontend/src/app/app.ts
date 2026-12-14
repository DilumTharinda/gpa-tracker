import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { ApiService } from './core/api.service';
import { SessionService } from './core/session.service';
import { ThemeService } from './core/theme.service';
import { TurnstileGateComponent } from './shared/turnstile-gate.component';

const TURNSTILE_SESSION_KEY = 'gpa_turnstile_verified';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive, TurnstileGateComponent],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App implements OnInit {
  private readonly api = inject(ApiService);
  readonly session = inject(SessionService);
  readonly theme = inject(ThemeService);
  readonly userEmail = signal<string | null>(null);

  readonly turnstileSiteKey = signal<string | null>(null);
  readonly turnstileRequired = signal(false);

  readonly navItems = [
    { path: '/', label: 'Dashboard', exact: true },
    { path: '/results', label: 'Results', exact: false },
    { path: '/planner', label: 'Planner', exact: false },
    { path: '/eligibility', label: 'Eligibility', exact: false },
    { path: '/settings', label: 'Settings', exact: false },
  ];

  ngOnInit(): void {
    this.api.getMe().subscribe({
      next: (me) => this.userEmail.set(me.email),
      error: () => {},
    });

    if (!this.isVerifiedInSession()) {
      this.api.getTurnstileConfig().subscribe({
        next: (cfg) => {
          if (cfg.enabled && cfg.site_key) {
            this.turnstileSiteKey.set(cfg.site_key);
            this.turnstileRequired.set(true);
          }
        },
        error: () => {},
      });
    }
  }

  onTurnstileVerified(): void {
    try {
      sessionStorage.setItem(TURNSTILE_SESSION_KEY, '1');
    } catch {
      // Ignore storage errors
    }
    this.turnstileRequired.set(false);
  }

  private isVerifiedInSession(): boolean {
    try {
      return sessionStorage.getItem(TURNSTILE_SESSION_KEY) === '1';
    } catch {
      return false;
    }
  }
}
