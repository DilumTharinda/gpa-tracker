import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';
import { SessionService } from './session.service';

export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  const session = inject(SessionService);

  return next(req).pipe(
    catchError((err: unknown) => {
      if (err instanceof HttpErrorResponse && req.url.startsWith('/api')) {
        // Cloudflare Access session expiry can manifest as 401 or an opaque CORS/redirect status 0.
        if (err.status === 0 || err.status === 401) {
          session.markSessionExpired();
        }
      }
      return throwError(() => err);
    })
  );
};

export function extractErrorMessage(err: unknown, fallback = 'Something went wrong.'): string {
  if (err instanceof HttpErrorResponse) {
    const body = err.error;
    if (body && typeof body === 'object' && 'error' in body && body.error?.message) {
      return String(body.error.message);
    }
    if (err.status === 0 || err.status === 401) {
      return 'Your session expired. Please reload to sign in again.';
    }
    if (err.status) {
      const hint =
        typeof window !== 'undefined' && window.location.hostname === 'localhost'
          ? ' Check that the local API server is running on port 8787.'
          : '';
      return `Request failed (HTTP ${err.status}${err.statusText ? ' ' + err.statusText : ''}).${hint}`;
    }
  }
  return fallback;
}
