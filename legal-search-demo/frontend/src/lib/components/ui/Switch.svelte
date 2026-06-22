<script lang="ts">
  import { cn } from '$lib/utils';
  let { checked = $bindable(false), class: className = '', ...rest } = $props();
</script>

<button
  type="button"
  role="switch"
  aria-checked={checked}
  onclick={() => (checked = !checked)}
  class={cn(
    'inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full border-2 border-transparent transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background',
    checked ? 'bg-primary' : 'bg-muted',
    className
  )}
  {...rest}
>
  <span
    class={cn(
      'pointer-events-none block h-5 w-5 rounded-full bg-white shadow ring-0 transition-transform',
      checked ? 'translate-x-5' : 'translate-x-0.5'
    )}
  ></span>
</button>
