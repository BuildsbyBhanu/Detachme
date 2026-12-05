'use client';

import { cn } from '../../lib/utils';

interface CategoryFilterProps {
  categories: { value: string; label: string; icon?: string }[];
  selectedCategory: string | null;
  onCategoryChange: (category: string | null) => void;
  showAll?: boolean;
  className?: string;
}

export function CategoryFilter({
  categories,
  selectedCategory,
  onCategoryChange,
  showAll = true,
  className,
}: CategoryFilterProps) {
  return (
    <div className={cn('flex flex-wrap gap-2', className)}>
      {showAll && (
        <button
          onClick={() => onCategoryChange(null)}
          className={cn(
            'px-3 py-1.5 text-sm font-medium rounded-full transition-colors',
            selectedCategory === null
              ? 'bg-primary text-primary-foreground'
              : 'bg-muted text-muted-foreground hover:bg-muted/80',
          )}
        >
          All
        </button>
      )}
      {categories.map((category) => (
        <button
          key={category.value}
          onClick={() => onCategoryChange(category.value)}
          className={cn(
            'flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-full transition-colors',
            selectedCategory === category.value
              ? 'bg-primary text-primary-foreground'
              : 'bg-muted text-muted-foreground hover:bg-muted/80',
          )}
        >
          {category.label}
        </button>
      ))}
    </div>
  );
}