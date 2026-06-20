export const appConfig = {
  apiBaseUrl: process.env.NEXT_PUBLIC_KM_API_BASE_URL ?? "http://localhost:8000",
  appName: process.env.NEXT_PUBLIC_KM_APP_NAME ?? "KnowledgeMesh",
  authEnabled: process.env.NEXT_PUBLIC_KM_AUTH_ENABLED !== "false"
};
