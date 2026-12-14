import {
  AfterViewInit,
  Component,
  ElementRef,
  OnDestroy,
  inject,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';
import { ApiService } from '../core/api.service';
import { extractErrorMessage } from '../core/error.interceptor';
import { ThemeService } from '../core/theme.service';

interface TurnstileApi {
  render: (
    container: HTMLElement,
    options: {
      sitekey: string;
      theme?: 'light' | 'dark' | 'auto';
      callback: (token: string) => void;
      'error-callback'?: () => void;
      'expired-callback'?: () => void;
    }
  ) => string;
  reset: (widgetId?: string) => void;
  remove: (widgetId?: string) => void;
}

declare global {
  interface Window {
    turnstile?: TurnstileApi;
  }
}

const SCRIPT_ID = 'cf-turnstile-script';
const SCRIPT_SRC = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';

@Component({
  selector: 'app-turnstile-gate',
  standalone: true,
  template: `
    <div class="gate-screen">
      <div class="gate-card card">
        <div class="gate-brand">GPA Tracker</div>
        <h1 class="gate-title">Verify you are human</h1>
        <p class="gate-sub">
          Complete the security check below to review the security of your connection before
          proceeding.
        </p>

        @if (error()) {
          <div class="alert alert-danger" role="alert">{{ error() }}</div>
        }

        <div class="widget-wrap">
          <div #widgetHost></div>
        </div>

        @if (verifying()) {
          <p class="muted status-text">Verifying your session…</p>
        }
      </div>
    </div>
  `,
  styles: `
    .gate-screen {
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 1.5rem;
      background: var(--bg);
    }
    .gate-card {
      width: 100%;
      max-width: 440px;
      padding: 1.75rem;
    }
    .gate-brand {
      font-weight: 800;
      font-size: 1rem;
      color: var(--primary);
      margin-bottom: 0.35rem;
    }
    .gate-title {
      margin: 0 0 0.5rem;
      font-size: 1.4rem;
    }
    .gate-sub {
      margin: 0 0 1.25rem;
      color: var(--text-muted);
      font-size: 0.92rem;
    }
    .widget-wrap {
      min-height: 68px;
      display: flex;
      align-items: center;
    }
    .status-text {
      margin: 0.75rem 0 0;
      font-size: 0.88rem;
    }
  `,
})
export class TurnstileGateComponent implements AfterViewInit, OnDestroy {
  private readonly api = inject(ApiService);
  private readonly theme = inject(ThemeService);

  readonly siteKey = input.required<string>();
  readonly verified = output<void>();

  readonly widgetHost = viewChild.required<ElementRef<HTMLElement>>('widgetHost');
  readonly verifying = signal(false);
  readonly error = signal<string | null>(null);

  private widgetId: string | null = null;

  ngAfterViewInit(): void {
    this.loadScript().then(
      () => this.renderWidget(),
      () => this.error.set('Could not load Cloudflare Turnstile. Please refresh the page.')
    );
  }

  ngOnDestroy(): void {
    if (this.widgetId && window.turnstile) {
      window.turnstile.remove(this.widgetId);
    }
  }

  private loadScript(): Promise<void> {
    if (window.turnstile) {
      return Promise.resolve();
    }
    return new Promise((resolve, reject) => {
      const existing = document.getElementById(SCRIPT_ID) as HTMLScriptElement | null;
      if (existing) {
        existing.addEventListener('load', () => resolve(), { once: true });
        existing.addEventListener('error', () => reject(), { once: true });
        return;
      }
      const script = document.createElement('script');
      script.id = SCRIPT_ID;
      script.src = SCRIPT_SRC;
      script.async = true;
      script.defer = true;
      script.onload = () => resolve();
      script.onerror = () => reject();
      document.head.appendChild(script);
    });
  }

  private renderWidget(): void {
    if (!window.turnstile) {
      this.error.set('Turnstile failed to initialize.');
      return;
    }
    this.widgetId = window.turnstile.render(this.widgetHost().nativeElement, {
      sitekey: this.siteKey(),
      theme: this.theme.theme(),
      callback: (token: string) => this.onToken(token),
      'error-callback': () => {
        this.error.set('Verification widget encountered an error. Please try again.');
      },
      'expired-callback': () => {
        this.error.set('Verification expired. Please complete the check again.');
      },
    });
  }

  private onToken(token: string): void {
    this.verifying.set(true);
    this.error.set(null);
    this.api.verifyTurnstile(token).subscribe({
      next: (res) => {
        this.verifying.set(false);
        if (res.verified) {
          this.verified.emit();
        } else {
          this.error.set('Verification failed. Please try again.');
          if (this.widgetId && window.turnstile) window.turnstile.reset(this.widgetId);
        }
      },
      error: (err) => {
        this.verifying.set(false);
        this.error.set(extractErrorMessage(err, 'Verification failed. Please try again.'));
        if (this.widgetId && window.turnstile) window.turnstile.reset(this.widgetId);
      },
    });
  }
}
