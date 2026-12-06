import {siteUrl} from "@/lib/seo";
import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { SiteFooter, SiteNav } from "@/components/nav";
import { Atmosphere } from "@/components/atmosphere";
import { SessionProvider } from "@/components/session-state";
import { FlightReveal } from "@/components/flight-reveal";
import { ChatWidget } from "@/components/chat-widget";
import { LoadingIntro } from "@/components/loading-intro";
import "@fontsource-variable/bodoni-moda";
import "@fontsource-variable/hanken-grotesk";
import "@fontsource-variable/jetbrains-mono";
import "./globals.css";
import "../design/clubos.css";

export const metadata: Metadata = {
  title: {
    default: "Codezy Academy — Build What Doesn't Exist",
    template: "%s · Codezy Academy",
  },
  description:
    "Codezy is a technology and learning community for young and beginner builders. Courses, bootcamps, events, contests, projects, mentorship, and opportunities — in one place.",
  metadataBase: new URL(siteUrl),
  icons: {
    icon: [
      { url: "/favicon.ico", sizes: "any" },
      { url: "/icon-32.png", type: "image/png", sizes: "32x32" },
      { url: "/icon-192.png", type: "image/png", sizes: "192x192" },
    ],
    apple: [{ url: "/apple-touch-icon.png", sizes: "180x180", type: "image/png" }],
  },
  openGraph: {
    type: "website",
    title: "Codezy Academy — Build What Doesn't Exist",
    description:
      "A technology and learning community for young and beginner builders. Courses, bootcamps, events, projects, mentorship.",
  },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#faf7f1",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: `(function(){try{var t=localStorage.getItem('codezy-theme');document.documentElement.dataset.theme=['light','dark','effects'].includes(t)?t:(window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light')}catch(e){document.documentElement.dataset.theme='light'}})()` }} />

      </head>
      <body>
        <script type="application/ld+json" dangerouslySetInnerHTML={{__html:JSON.stringify({"@context":"https://schema.org","@type":"WebSite",name:"Codezy Academy",url:siteUrl}).replace(/</g,"\\u003c")}} />
        <LoadingIntro />
        <Atmosphere />
        <SessionProvider>
        <SiteNav />
        <main>{children}</main>
        <FlightReveal />
        <SiteFooter />
        </SessionProvider>
        <ChatWidget />
      </body>
    </html>
  );
}
