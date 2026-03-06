import type { Metadata } from "next";
import "../styles/globals.css";

export const metadata: Metadata = {
  title: "StoryHack | AI Video Editor",
  description: "Edit videos with natural language. Powered by GPT-4o agents.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="h-full overflow-hidden">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Dancing+Script:wght@400;700&family=Montserrat:wght@400;600;700&family=Oswald:wght@400;600;700&family=Pacifico&family=Permanent+Marker&family=Playfair+Display:wght@400;700&family=Poppins:wght@400;600;700&family=Raleway:wght@300;400;600&family=Righteous&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="antialiased h-full overflow-hidden">{children}</body>
    </html>
  );
}
