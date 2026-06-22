<script lang="ts">
  import { cn } from '$lib/utils';
  let { variant = 'default', class: className = '', children, ...rest } = $props();

  const variants: Record<string, string> = {
    default: 'border-transparent bg-primary text-primary-foreground',
    accent: 'border-transparent bg-accent text-accent-foreground',
    secondary: 'border-transparent bg-secondary text-secondary-foreground',
    outline: 'text-foreground'
  };
</script>

<span
  class={cn(
    'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium',
    variants[variant],
    className
  )}
  {...rest}
>
  {@render children?.()}
</span>
