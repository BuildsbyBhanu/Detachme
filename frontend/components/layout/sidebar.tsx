'use client';

import { usePathname } from 'next/navigation';
import Link from 'next/link';
import {
  Home,
  Mail,
  Shield,
  BarChart3,
  Trash2,
  History,
  Settings,
} from 'lucide-react';
import { cn } from '../../lib/utils';

const sidebarItems = [
  { name: 'Dashboard', href: '/dashboard', icon: Home },
  { name: 'Scanner', href: '/scanner', icon: Mail },
  { name: 'Accounts', href: '/accounts', icon: Shield },
  { name: 'Spam', href: '/spam', icon: BarChart3 },
  { name: 'Cleanup', href: '/cleanup', icon: Trash2 },
  { name: 'History', href: '/history', icon: History },
  { name: 'Settings', href: '/settings', icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="hidden w-64 flex-shrink-col border-r border-border bg-card/50 lg:block">
      <nav className="flex flex-col p-4 space-y-1">
        {sidebarItems.map((item) => {
          const Icon = item.icon;
          const isActive = pathname === item.href;

          return (
            <Link
              key={item.name}
              href={item.href}
              className={cn(
                'flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium',
                'hover:bg-accent hover:text-accent-foreground transition-colors',
                isActive && 'bg-accent text-accent-foreground',
              )}
            >
              <Icon className="h-5 w-5" />
              {item.name}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}