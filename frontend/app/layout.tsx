import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import './globals.css';

export const metadata: Metadata = {
  title: 'VelocityStation',
  description: 'Trade at Warp Speed',
  icons: {
    icon: [
      { url: '/brand/favicon-32.svg', type: 'image/svg+xml', sizes: '32x32' },
      { url: '/brand/favicon-16.svg', type: 'image/svg+xml', sizes: '16x16' },
    ],
  },
};

type RootLayoutProps = {
  children: ReactNode;
};

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
