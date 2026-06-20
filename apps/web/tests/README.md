# Frontend Testing

The frontend uses Playwright for browser tests and Playwright component testing for React components.

Commands:

```powershell
npm install
npx playwright install chromium
npm run typecheck
npm run test:e2e
npm run test:ct
```

Test layout:

- `tests/e2e`: browser tests against the Next.js app.
- `tests/components`: mounted React component tests.

The E2E config starts `npm run dev` automatically. Set `PLAYWRIGHT_BASE_URL` to reuse an already running server.
