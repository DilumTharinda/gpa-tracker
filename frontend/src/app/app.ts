import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { ApiService } from './core/api.service';
import { SessionService } from './core/session.service';
import { ThemeService } from './core/theme.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App implements OnInit {
  private readonly api = inject(ApiService);
  readonly session = inject(SessionService);
  readonly theme = inject(ThemeService);
  readonly userEmail = signal<string | null>(null);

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
  }
}
