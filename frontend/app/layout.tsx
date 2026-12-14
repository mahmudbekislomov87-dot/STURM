import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "STURM — AI Employee & Automation Platform",
  description: "Build, manage, and supervise your AI employee team.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
