# Central Authentication System (CAS) – Documentation

## 1. Architecture Overview

### 1.1 Overview

- **Type**: Central Authentication & Authorization Backend (Django + DRF)
- **Primary purpose**:
  - Provide a **single source of truth** for user identities across company applications.
  - Expose **application-scoped auth APIs** (signup, sign-in, refresh, password reset).
  - Issue and validate **JWTs and refresh tokens** for both users and applications.
- **Core technologies**:
  - **Backend**: Django 6, Django REST Framework (DRF), drf-spectacular
  - **Auth**: RS256 JWT (CAS-signed), DRF SimpleJWT (for employees), hashed opaque refresh tokens
  - **Data store**: PostgreSQL
  - **Async/infra** (planned / partial): Redis + Celery, SMTP + Brevo (Sendinblue) for email

### 1.2 High-Level Components

- **`cas` (project config)**:
  - Configures DB, installed apps, DRF, CORS, logging, and email.
  - Loads **CAS JWT keys** (`CAS_JWT_PRIVATE_KEY_PEM`, `CAS_JWT_PUBLIC_KEY_PEM`) and settings:
    - Issuer (`CAS_ISSUER`), key id (`CAS_ACTIVE_KID`), TTLs for user and app tokens.
  - Enables middleware for **request** and **security logging**.

- **`core` app (cross-cutting concerns)**:
  - **JWT utilities**:
    - `issue_access_token(user_id, app_client_id)` → RS256 JWT for user sessions, `typ="user"`, `aud=app_client_id`.
    - `issue_app_token(app_client_id)` → RS256 JWT for apps, `typ="app"`, `aud="cas"`.
  - **Throttling**:
    - `ClientTokenRateThrottle` for app token issuance.
    - `UserAuthRateThrottle` for user auth endpoints.
  - **Email + logging + docs**:
    - Email helpers used by auth flows.
    - Performance monitoring decorator on core services.
    - OpenAPI schema & UI at `/api/schema/` and `/api/documentation/`.

- **`registry` app (Application Registry & App Auth)**:
  - **Models**:
    - `Application`: registered company app with `client_id`, `client_secret_hash`, `status`.
    - `UserApplication`: membership of a `UserAccount` in a specific `Application` with status.
    - `AccessToken` / `RefreshToken` (app-level, DB-backed; available for more advanced app token schemes).
  - **Services**:
    - `create_application`: registers apps, stores **hashed** client secret, returns one-time plaintext.
    - `authenticate_application`: verifies `client_id` + secret (supports legacy encrypted secrets; migrates to hash).
  - **Auth & permissions**:
    - `ApplicationTokenAuthentication`: validates **app JWTs** signed by CAS, sets `request.app_client_id`.
    - `IsAuthenticatedApplication`: ensures active `Application` for most CAS APIs.
  - **Views / APIs**:
    - `ApplicationAuthViewSet.token`: OAuth2-style **client-credentials** endpoint:
      - Input: `client_id`, `client_secret`.
      - Output: app JWT (`access_token`) with expiry; used in `Authorization: Bearer <token>`.
    - `ApplicationViewSet`: admin endpoints to list/create/retrieve/delete applications.

- **`users` app (User Identities & Sessions)**:
  - **Models**:
    - `UserAccount`:
      - Custom auth model (UUID PK, email as username, profile fields).
      - Status: `UserStatus` (ACTIVE, SUSPENDED, DELETED, PENDING_VERIFICATION).
      - Flags: `email_verified`, `is_deleted`, `deleted_at`.
    - `UserRoleAssignment`:
      - Relation to `UserRole` enum: `STANDARD_USER`, `EMPLOYEE`, `SUPER_ADMIN`.
    - `RefreshToken` (user):
      - Opaque refresh token store: `user_id`, `app_client_id`, `token_hash`, `issued_at`, `expires_at`, `revoked`, `replaced_by_hash`, `last_used_at`.
    - `VerificationToken` / `PasswordResetToken`:
      - OTP-based email verification & password reset with TTL and single-use semantics.
  - **Services**:
    - Accounts (`services/accounts.py`):
      - `create_user_account`: creates user, assigns roles, issues verification OTP.
      - `authenticate_user`: email+password verification + status checks.
    - Authentication (`services/authentication.py`):
      - `signup_user_for_app`: orchestrates **user+app** onboarding:
        - Validates `Application`, creates/reuses `UserAccount`.
        - Creates/updates `UserApplication` membership (PENDING/ACTIVE).
        - Triggers `VerificationToken`.
      - `activate_user_membership_for_app`: marks membership ACTIVE post-verification.
      - `mint_refresh_token` / `store_refresh_token` / `refresh_token`:
        - Manages opaque refresh tokens with rotation and reuse detection.
    - Verification (`services/verification.py`):
      - `create_verification_token`, `verify_email_token`.
      - `create_password_reset_token`, `reset_password`.
  - **Views / APIs**:
    - `AuthenticationViewset` (app-scoped, uses `ApplicationTokenAuthentication`):
      - `signup`: register user for calling application, send verification OTP.
      - `sign_in`: sign-in for a given app, issue **user access JWT** + **user refresh token**.
      - `refresh`: rotate and issue new access/refresh tokens using hashed store.
      - `verify_email`: validate OTP, activate account and app membership.
      - `change_password`, `request_password_reset`, `confirm_password_reset`.
    - `EmployeeAuthenticationViewset` (employee/staff flows):
      - Separate SimpleJWT-based auth for employees (not app-scoped RS256 tokens).
    - `UserViewset`:
      - App-scoped read/update of user profile, restricted to active `UserApplication`.
    - `UserAccountEmployeeViewset`:
      - Staff/admin views across users, protected by application auth + `UserAccessPolicy`.

### 1.3 Main Flows

- **Application registration & authentication**:
  - Admin/staff create an `Application` via `ApplicationViewSet`.
  - App stores `client_id` and **one-time** `client_secret`.
  - For each CAS call, app first obtains an **app JWT** from `ApplicationAuthViewSet.token`.
  - CAS validates the JWT with `ApplicationTokenAuthentication` and uses `request.app_client_id` to scope operations.

- **User signup, email verification, and membership activation**:
  1. App (with app JWT) calls `AuthenticationViewset.signup`.
  2. CAS:
     - Creates or reuses `UserAccount`.
     - Ensures/creates `UserApplication` in PENDING state.
     - Issues `VerificationToken` and emails OTP.
  3. User submits OTP to `AuthenticationViewset.verify_email`.
  4. CAS:
     - Validates OTP and TTL.
     - Marks `UserAccount.email_verified = True` and `status = ACTIVE`.
     - Activates `UserApplication` (e.g. `status = ACTIVE`).

- **User sign-in and session management**:
  1. App (with app JWT) calls `AuthenticationViewset.sign_in` with email/password.
  2. CAS:
     - Authenticates user via `authenticate_user`.
     - Validates `UserApplication` is ACTIVE for `request.app_client_id`.
     - Issues:
       - **User access JWT** (`typ="user"`, `aud = app_client_id`) via `issue_access_token`.
       - **Opaque refresh token** and stores its hash in `users.RefreshToken`.
  3. App uses user access JWT for its own backend; CAS is consulted for refresh and profile changes.
  4. To refresh, app calls `AuthenticationViewset.refresh`:
     - CAS validates and rotates refresh tokens (hash-based), revoking old ones and issuing new JWT + refresh pair.

- **Password reset**:
  - `request_password_reset`:
    - CAS creates `PasswordResetToken` and emails OTP.
  - `confirm_password_reset`:
    - CAS validates OTP, expiration, and updates password; may revoke active sessions as appropriate (implementation-dependent).

- **Employee authentication**:
  - Employee sign-up/sign-in via `EmployeeAuthenticationViewset` using **DRF SimpleJWT**:
    - Tokens for employees are **separate** from app-scoped CAS JWTs.
    - Used for administrative operations across apps and users.

### 1.4 External Integrations

- **PostgreSQL**: Stores users, apps, memberships, refresh tokens, verification/reset tokens.
- **Redis + Celery** (assumed / planned based on README):
  - Intended for async email sending and other background tasks.
- **Email providers**:
  - SMTP (e.g. Gmail) and Brevo API for sending verification and reset emails.
- **Third-party IdPs**:
  - None integrated; CAS itself is the IdP for internal applications.

---

## 2. Architecture Decision Records (ADRs)

### ADR 001 – CAS as Central IdP with App-Scoped JWTs

#### Status

- **Status**: Accepted
- **Date**: 2026-03-09
- **Owners**: Backend Platform / Identity team

#### Context

The company operates multiple internal and external applications that need a consistent, secure way to authenticate users. Historically, each app handled its own login and user database, leading to duplicated logic, inconsistent security posture, and difficult cross-app user management. We need a **central authentication system** that issues tokens trusted across apps, while still allowing each app to control which users can access it. We also want to avoid tight coupling between CAS and individual app stacks.

#### Decision

- **We decided to** implement a **Central Authentication System** (CAS) that acts as the **single identity provider**, issuing **RS256-signed JWTs** scoped to individual applications and backed by a shared user directory.
- **Scope**:
  - User identities and credentials (`UserAccount`).
  - Application registry and credentials (`Application`).
  - Token issuance and validation for user sessions and application authentication.
- **Out of scope**:
  - Fine-grained authorization within each application (roles/permissions inside each app).
  - Third-party IdP federation (e.g. SAML/OIDC with external providers) for now.

#### Alternatives Considered

- **Alternative 1 – Each app manages its own auth**
  - Pros:
    - Simpler per-project onboarding, no central dependency.
    - Teams can customize auth behavior freely.
  - Cons:
    - Inconsistent password policies and flows.
    - Hard to deactivate users or audit access across all apps.
    - Duplication of verification, password reset, and security fixes.

- **Alternative 2 – Shared user DB, but tokens per app**
  - Pros:
    - Centralized identity store.
    - Each app still issues its own tokens.
  - Cons:
    - Apps must implement and maintain secure token logic.
    - Harder to roll out cross-cutting improvements (e.g. token rotation, replay detection).
    - Still fragmented auditing and observability.

- **Alternative 3 – CAS as central IdP with app-scoped JWTs (chosen)**
  - Pros:
    - Single source of truth for identities and token policies.
    - Each app validates tokens using a **single, well-defined scheme**.
    - Consistent user experience for signup, verification, and password reset.
  - Cons:
    - CAS becomes a critical dependency; needs strong reliability and monitoring.
    - Requires apps to integrate with CAS protocols.

#### Consequences

- **Positive**:
  - Centralized enforcement of security best practices (password hashing, token TTLs, rotation).
  - Easier user lifecycle management (suspend/delete user once, reflect across apps).
  - Consistent user flows for email verification and password reset.
- **Negative / Risks**:
  - CAS outage can affect login for multiple apps; mitigated via:
    - High-availability deployment.
    - Separation between user token validation (done by apps) and token issuance (CAS).
  - Adoption requires migration effort for existing apps.

#### Decision Criteria & Rationale

- **Key drivers**: security, maintainability, consistency across applications.
- **Why this option**:
  - Supports company-wide identity requirements without forcing all apps onto a single stack.
  - Gives platform team a lever to roll out improvements once rather than N times.

#### Implementation Notes

- CAS exposes REST APIs (`/api/registry/`, `/api/users/`) for app onboarding and user flows.
- Tokens are RS256-signed and validated by applications using CAS public key(s).
- App membership is tracked explicitly via `UserApplication` records.

#### Open Questions

- Should CAS support third-party IdP federation in the future (e.g. SSO with Google/Azure AD)?
- How will we version and rotate JWT keys in a multi-environment setup?

---

### ADR 002 – RS256 JWTs + Opaque Refresh Tokens with Rotation

#### Status

- **Status**: Accepted
- **Date**: 2026-03-09
- **Owners**: Backend Platform / Identity team

#### Context

We need a secure and scalable way to represent authenticated user sessions. Applications should be able to validate tokens **without calling CAS on every request**, while CAS must retain control over session lifetime and revocation. We also need to minimize the impact of token leakage and support detection of suspicious activity such as refresh token replay.

#### Decision

- **We decided to**:
  - Use **RS256-signed JWTs** as **short-lived access tokens** for users and applications.
  - Use **longer-lived opaque refresh tokens**, stored only as **SHA-256 hashes** in the database, with **rotation and replay detection**.
- **Scope**:
  - User session management between CAS and applications.
  - Application authentication to CAS via app JWTs.
- **Out of scope**:
  - Session state inside individual applications beyond CAS-issued tokens.

#### Alternatives Considered

- **Alternative 1 – Long-lived JWTs without refresh tokens**
  - Pros:
    - No DB lookups for token refresh.
    - Simpler implementation.
  - Cons:
    - Harder to revoke compromised tokens.
    - Requires choosing a bad trade-off between long TTL (risky) or short TTL (poor UX).

- **Alternative 2 – Stateful sessions only (DB-backed session IDs)**
  - Pros:
    - Full server-side control over sessions.
  - Cons:
    - Every request requires CAS lookup or central cache.
    - Harder to integrate with diverse applications that may prefer JWTs.

- **Alternative 3 – RS256 JWTs + opaque rotating refresh tokens (chosen)**
  - Pros:
    - Apps validate **access JWTs** locally, no CAS call needed per request.
    - CAS can revoke and rotate refresh tokens via DB-backed `RefreshToken` model.
    - Replay detection is possible by marking used tokens as revoked and invalidating chains.
  - Cons:
    - Requires DB and careful implementation of rotation & revocation.

#### Consequences

- **Positive**:
  - Strong security posture: refresh tokens are never stored in plaintext and are rotated on use.
  - CAS can centrally revoke sessions (by revoking refresh tokens and/or setting user/app status).
  - Short-lived access tokens limit blast radius of leakage.
- **Negative / Risks**:
  - Implementation complexity for rotation and replay detection.
  - DB availability becomes important for sign-in and refresh endpoints.

#### Decision Criteria & Rationale

- **Key drivers**: security, scalability, revocability.
- **Why this option**:
  - Combines the stateless validation benefits of JWTs with server-side control for refresh tokens.
  - Matches common best practices for modern identity systems.

#### Implementation Notes

- Access tokens:
  - Issued via `issue_access_token(user_id, app_client_id)` with claims:
    - `iss`, `sub`, `aud`, `iat`, `exp`, `jti`, `typ="user"`.
- Refresh tokens:
  - Random high-entropy strings, only stored as hashes in `users.RefreshToken`.
  - On refresh:
    - CAS validates and revokes the previous token row.
    - Issues and stores a new refresh token, linking it via `replaced_by_hash`.
    - If a revoked token is used again, CAS can treat it as **replay** and revoke other tokens in the chain.

#### Open Questions

- How aggressively should we detect and respond to suspected token replay (e.g. lock user account vs. log & alert)?
- Do we need a self-service “log out from all devices” endpoint exposing token revocation?

---

### ADR 003 – Application Registry with Client Credentials and App JWTs

#### Status

- **Status**: Accepted
- **Date**: 2026-03-09
- **Owners**: Backend Platform / Identity team

#### Context

Multiple company applications must call CAS APIs to manage their users. We need a way to:
- Identify which application is calling CAS.
- Enforce that only **registered and active** apps can use sensitive endpoints.
- Avoid sharing user-like credentials between apps and CAS.

We also need to model **user membership per application** so that user access can differ across apps.

#### Decision

- **We decided to**:
  - Introduce an **Application Registry** (`Application` model) with `client_id` and `client_secret` credentials.
  - Use an OAuth2-like **client credentials flow** where apps exchange these credentials for **RS256-signed app JWTs** via `ApplicationAuthViewSet.token`.
  - Track user membership per app via `UserApplication` with its own status.
- **Scope**:
  - CAS-facing authentication of applications.
  - Modeling and enforcement of user membership per application.
- **Out of scope**:
  - Fine-grained per-feature authorization within each application.

#### Alternatives Considered

- **Alternative 1 – Single global API key shared among apps**
  - Pros:
    - Very simple to implement.
  - Cons:
    - No way to distinguish or revoke a single app.
    - Security incident in one app affects all others.

- **Alternative 2 – Per-app API keys passed on every request (no JWT)**
  - Pros:
    - Simple for apps: send a static key.
  - Cons:
    - Static secrets are hard to rotate and audit.
    - No notion of token TTL or structured claims.

- **Alternative 3 – Application registry + client credentials + app JWTs (chosen)**
  - Pros:
    - Each app has its own `client_id`/`client_secret` pair.
    - Short-lived app JWTs can be revoked/rotated while secrets remain mostly stable.
    - CAS can embed claims (e.g., app ID, key ID) in tokens.
  - Cons:
    - More moving parts (client credential management and token issuance).

#### Consequences

- **Positive**:
  - Clear separation between **applications** and **users**, enabling per-app policies.
  - Easy to deactivate a single application via its `status`.
  - User flows can be **scoped per app** using `UserApplication` relations.
- **Negative / Risks**:
  - Requires apps to implement the client-credentials token call.
  - `Application` credential management (rotation, storage) must be handled carefully by app teams.

#### Decision Criteria & Rationale

- **Key drivers**: revocability, clear ownership, per-app scoping.
- **Why this option**:
  - Provides robust control over which apps can call CAS.
  - Aligns with common OAuth2-style patterns familiar to engineers.

#### Implementation Notes

- `ApplicationAuthViewSet.token`:
  - Input: `client_id`, `client_secret`.
  - Verifies credentials via `authenticate_application` (hash/encrypted support).
  - Output: app JWT with claims:
    - `iss=CAS_ISSUER`, `sub=client_id`, `aud="cas"`, `typ="app"`, `exp`, `iat`, `jti`.
- `ApplicationTokenAuthentication`:
  - Parses `Authorization: Bearer <token>`.
  - Validates RS256 signature and claims.
  - Attaches `request.app_client_id` to the request context.

#### Open Questions

- Should we support multiple client secrets per application (e.g., for rotation and different environments)?
- How should we expose secret rotation APIs and recommended operational practices to app teams?

---

### ADR 004 – Separate Employee Authentication via SimpleJWT

#### Status

- **Status**: Accepted
- **Date**: 2026-03-09
- **Owners**: Backend Platform / Identity team

#### Context

CAS needs admin/staff functionality that is **not tied to any particular application** (e.g., viewing users across apps, managing applications, troubleshooting). These operations should be restricted to employees and admins and may have different UX and security policies from regular end-user auth flows. Using the same token model and flows for both could complicate authorization and increase risk.

#### Decision

- **We decided to**:
  - Implement a **separate authentication flow for employees** using DRF SimpleJWT.
  - Keep employee tokens **logically separate** from CAS-issued app-scoped user tokens.
- **Scope**:
  - Authentication and authorization for staff/admin endpoints (e.g., user and app management).
- **Out of scope**:
  - Regular user login for company applications.

#### Alternatives Considered

- **Alternative 1 – Reuse CAS user/app token model for employees**
  - Pros:
    - Single token mechanism.
  - Cons:
    - Harder to distinguish employee vs end-user sessions.
    - Blurs boundaries between admin and app-level operations.

- **Alternative 2 – Use Django session auth for staff only**
  - Pros:
    - Simple when using Django admin/UI.
  - Cons:
    - Less convenient for API-based admin tools and programmatic access.

- **Alternative 3 – Separate SimpleJWT-based employee auth (chosen)**
  - Pros:
    - Clear separation of concerns and policies.
    - Leverages a stable, off-the-shelf solution for admin APIs.
  - Cons:
    - Two token systems to understand and operate.

#### Consequences

- **Positive**:
  - Admin endpoints can be secured independently and may use different TTLs/policies.
  - Reduced risk that an app-level token can be misused for admin operations.
- **Negative / Risks**:
  - Potential confusion for developers about which token type to use where; requires good documentation.

#### Decision Criteria & Rationale

- **Key drivers**: privilege separation, clarity, security.
- **Why this option**:
  - Keeps the CAS-as-IdP model clean for end-user/app flows.
  - SimpleJWT is a well-understood library for staff auth.

#### Implementation Notes

- `EmployeeAuthenticationViewset`:
  - Provides signup/sign-in and password reset for employees.
  - Issues SimpleJWT tokens (`RefreshToken.for_user(user)`).
  - Employee-specific roles (`EMPLOYEE`, `SUPER_ADMIN`) enforced via `UserRoleAssignment`.
- Staff/admin endpoints (e.g. `UserAccountEmployeeViewset`, some `registry` views) require:
  - Application-level authentication (where applicable).
  - Staff roles and policies on top.

#### Open Questions

- Should employee tokens ever be usable from external networks, or restricted to VPN/corporate IPs?
- How will we audit and trace admin operations across environments?

