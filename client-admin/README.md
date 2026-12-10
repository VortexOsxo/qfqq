# QFQQ Admin

A responsive Angular administration portal for viewing QFQQ users and organizations.

## Run locally

1. Start the Flask backend on `http://localhost:5000`.
2. Install dependencies and start Angular:

```sh
npm install
npm start
```

Open `http://localhost:4200`. The development server proxies `/auth`, `/users`, and `/organizations` to Flask, so no CORS setup is needed.

Sign in with the admin password accepted by `POST /auth/admin-login`. Admin sessions last as long as the token issued by the backend (currently one hour); an expired session automatically returns to the login page.

## Build

```sh
npm run build
```

The production files are written to `dist/client-admin/browser`. In production, serve the Angular app and Flask API from the same origin, or configure your web server to forward `/auth`, `/users`, and `/organizations` to Flask.

## Features

- Password-based admin login and protected routes
- Overview with user and organization metrics
- Searchable, sortable, paginated directories
- Read-only user and organization detail panels
- Loading, empty, error, and expired-session states
- Responsive navigation and mobile layouts
