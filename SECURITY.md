# Security

## Reporting a problem

Please do **not** open a public issue for security problems. Use GitHub's
**Report a vulnerability** button (Security tab → Advisories), or contact the
repository owner directly. You will get an answer within 5 working days.

## How the platform protects data

The platform stores personal data of minors (students), so it is built to be
private by default.

| Area | What is done |
| --- | --- |
| Passwords | Argon2 hashing, minimum 10 characters, common and numeric-only passwords rejected. First passwords are random and shown once. |
| Sessions | JWT access tokens live 15 minutes; refresh tokens 7 days, rotated on every use and blacklisted on logout. |
| Token storage | Tokens are kept in `httpOnly`, `Secure`, `SameSite=Strict` cookies by the Next.js server. Browser JavaScript never sees them, so an XSS bug cannot steal a session. |
| Brute force | Login limited to 5 attempts per minute per IP; general API rate limits for anonymous and signed-in users. |
| Access control | Five roles (owner, admin, teacher, student, parent). Every query is scoped on the server: a parent only sees their own children, a teacher only their groups, teachers never see family finances. |
| CSRF | State-changing requests must come from the app's own origin; cookies are `SameSite=Strict`. |
| Uploads | Allow-listed file types, checked by content (magic bytes), size-limited, stored under random names, and only downloadable through permission-checked API endpoints, never from a public URL. |
| Audit trail | Every create, update, delete, payment, grade and password change is written to an append-only audit log with user and IP. |
| Transport | HTTPS redirect, HSTS (1 year, preload), secure cookies in production. |
| Browser headers | Strict Content-Security-Policy, `X-Frame-Options: DENY`, `nosniff`, strict referrer policy, permissions policy. |
| Secrets | All secrets come from environment variables. `.env` files are git-ignored; only `.env.example` templates are committed. |
| Database | MySQL is not exposed outside the Docker network; the app uses its own non-root database user. |
| Containers | Both images run as unprivileged users. |
| Supply chain | CI runs `pip-audit`, `npm audit`, Bandit and CodeQL; Dependabot opens update PRs weekly. |

## Before going live

1. Generate new values for `DJANGO_SECRET_KEY` and `JWT_SIGNING_KEY`.
2. Set `DJANGO_DEBUG=false`, real `DJANGO_ALLOWED_HOSTS`, and a non-default `DJANGO_ADMIN_URL`.
3. Put the app behind HTTPS (e.g. Caddy, Nginx + Let's Encrypt, or a cloud load balancer).
4. Turn on daily, encrypted MySQL backups and test restoring one.
5. Collect parental consent when registering a student (the form has a consent box).
