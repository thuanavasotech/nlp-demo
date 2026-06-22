<script lang="ts">
  import { cn } from '$lib/utils';
  let { class: className = '', value = $bindable(''), ...rest } = $props();
</script>

<input
  bind:value
  class={cn(
    'flex h-11 w-full rounded-md border border-input bg-card px-3.5 py-2 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:cursor-not-allowed disabled:opacity-50',
    className
  )}
  {...rest}
/>
