import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { ThemeProvider } from "@/components/theme-provider";
import { SmoothScrollProvider } from "@/components/smooth-scroll-provider";
import { ShaderBackground } from "@/components/shader-background";
import { AudioProvider } from "@/components/audio-provider";
import { ErrorBoundary } from "@/components/error-boundary";

const inter = Inter({
  subsets: ["latin"],
  display: "swap",
  variable: "--font-inter",
});

const description =
  "AI Engineer building document chatbots, custom image models (GAN and CNN) and FastAPI backends. See projects, experience and an AI assistant.";

export const metadata: Metadata = {
  metadataBase: new URL("https://syedafraz.vercel.app"),
  title: "Syed Afraz | AI Engineer",
  description,
  openGraph: {
    title: "Syed Afraz | AI Engineer",
    description,
    url: "/",
    siteName: "Syed Afraz",
    type: "website",
  },
  twitter: { card: "summary_large_image" },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning className={inter.variable}>
      <body className="font-sans">
        <ThemeProvider
          attribute="class"
          defaultTheme="system"
          enableSystem
          disableTransitionOnChange
        >
          <ErrorBoundary>
            <ShaderBackground />
          </ErrorBoundary>
          <AudioProvider>
            <SmoothScrollProvider>{children}</SmoothScrollProvider>
          </AudioProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
