'use client';

import * as React from 'react';
import * as TooltipPrimitive from '@radix-ui/react-tooltip';
import { cn } from '../../lib/utils';

const Tooltip = TooltipPrimitive.Root;

const TooltipTrigger = TooltipPrimitive.Trigger;

const TooltipContent = React.forwardRef<
  React.ElementRef<typeof TooltipPrimitive.Content>,
  React.ComponentProps<typeof TooltipPrimitive.Content>
>(({ className, sideOffset, ...props }, ref) => (
  <TooltipPrimitive.Content
    ref={ref}
    side={sideOffset ? undefined : 'top'}
    sideOffset={sideOffset ?? 4}
    className={cn(
      'z-50 w-72 rounded-md bg-popover px-3 py-1.5 text-sm text-popover-foreground shadow-md',
      'transition-colors duration-200',
      'data-[state=delayed-open]:fade-in-0 data-[state=open]:fade-in-0',
      className
    )}
    {...props}
  />
));
TooltipContent.displayName = TooltipPrimitive.Content.displayName;

export { Tooltip, TooltipTrigger, TooltipContent };