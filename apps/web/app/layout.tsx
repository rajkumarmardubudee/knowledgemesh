import type { Metadata } from "next";
import type { ReactNode } from "react";

import { SessionProvider } from "@/components/providers/session-provider";
import { appConfig } from "@/lib/config/env";

import "./globals.css";

export const metadata: Metadata = {
  title: appConfig.appName,
  description: "Enterprise RAG and source-code intelligence workspace"
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <SessionProvider>{children}</SessionProvider>
      </body>
    </html>
  );
}
