<script lang="ts">
  import { cn } from '$lib/utils';
  let { class: className = '', value = $bindable(''), ...rest } = $props();
</script>

<textarea
  bind:value
  class={cn(
    'flex min-h-[120px] w-full rounded-md border border-input bg-card px-3.5 py-3 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:cursor-not-allowed disabled:opacity-50',
    className
  )}
  {...rest}
></textarea>
