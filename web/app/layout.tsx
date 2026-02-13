import type { Metadata } from "next";
import "./globals.css";
import {AntdRegistry} from "@ant-design/nextjs-registry";
import AppProvider from "../components/provider/app-provider";

export const metadata: Metadata = {
  title: "Knowledge-base Chat",
  description: "Knowledge-base Chat App",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="antialiased">
      <AppProvider>
        <AntdRegistry>
          {children}
        </AntdRegistry>
      </AppProvider>
      </body>
    </html>
  );
}
