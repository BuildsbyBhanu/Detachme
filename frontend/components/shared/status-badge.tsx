'use client';

import { Badge } from '../ui/badge';
import { cn } from '../../lib/utils';

interface StatusBadgeProps {
  status: 'confirmed' | 'likely' | 'possible' | 'unverified';
  className?: string;
  showIcon?: boolean;
}

const statusLabels: Record<StatusBadgeProps['status'], string> = {
  confirmed: 'Confirmed',
  likely: 'Likely',
  possible: 'Possible',
  unverified: 'Unverified',
};

export function StatusBadge({ status, className, showIcon = true }: StatusBadgeProps) {
  return (
    <Badge variant={status} className={cn('gap-1.5', className)}>
      {showIcon && (
        <span
          className={cn(
            'h-2 w-2 rounded-full',
            status === 'confirmed' && 'bg-green-500',
            status === 'likely' && 'bg-yellow-500',
            status === 'possible' && 'bg-blue-500',
            status === 'unverified' && 'bg-gray-500',
          )}
        />
      )}
      {statusLabels[status]}
    </Badge>
  );
}