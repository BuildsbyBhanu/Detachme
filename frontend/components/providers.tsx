'use client';

import { AuthProvider } from '../lib/auth-context';
import { PropsWithChildren } from 'react';

export function Providers({ children }: PropsWithChildren) {
  return <AuthProvider>{children}</AuthProvider>;
}