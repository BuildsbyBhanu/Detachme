'use client';

import { Navbar } from './navbar';
import { Sidebar } from './sidebar';
import { Footer } from './footer';
import { ReactNode } from 'react';

interface PageWrapperProps {
  children: ReactNode;
}

export function PageWrapper({ children }: PageWrapperProps) {
  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 container mx-auto px-4 py-6">
          {children}
        </main>
      </div>
      <Footer />
    </div>
  );
}