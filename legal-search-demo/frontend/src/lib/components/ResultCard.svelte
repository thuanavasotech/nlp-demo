<script lang="ts">
  import type { Result } from '$lib/api';
  import Card from '$lib/components/ui/Card.svelte';
  import Badge from '$lib/components/ui/Badge.svelte';

  let {
    result,
    rank,
    onopen
  }: { result: Result; rank: number; onopen?: (id: string) => void } = $props();

  // Presentation-only relevance bar derived from the rank score (0–1).
  const pct = $derived(Math.round(Math.max(0, Math.min(1, result.score)) * 100));

  function open() {
    onopen?.(result.id);
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      open();
    }
  }
</script>

<Card
  class="group relative cursor-pointer overflow-hidden p-4 transition-all hover:border-primary/50 hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background active:scale-[0.995]"
  role="button"
  tabindex={0}
  aria-label="Xem toàn văn bản án {result.id}"
  onclick={open}
  {onkeydown}
>
  <div class="flex items-start justify-between gap-3">
    <div class="flex min-w-0 items-center gap-2">
      <span
        class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/10 font-mono text-xs font-semibold text-primary ring-1 ring-inset ring-primary/20"
      >
        {rank}
      </span>
      <Badge variant="accent" class="truncate">{result.charge}</Badge>
    </div>
    <span class="shrink-0 font-mono text-xs text-muted-foreground">{result.id}</span>
  </div>

  <!-- snippet_html is server-built: the matched passage with <mark> highlights. -->
  <p class="mt-3 text-sm leading-relaxed text-foreground">
    {@html result.snippet_html}
  </p>

  <div class="mt-3 flex items-center justify-between gap-3">
    <p class="min-w-0 truncate font-mono text-xs text-muted-foreground">{result.court}</p>
    <div class="flex shrink-0 items-center gap-3">
      <div class="flex items-center gap-2" title="Mức độ liên quan (theo thứ hạng)">
        <div class="h-1.5 w-12 overflow-hidden rounded-full bg-muted sm:w-16">
          <div class="h-full rounded-full bg-primary/70" style="width: {pct}%"></div>
        </div>
        <span class="font-mono text-[10px] tabular-nums text-muted-foreground">{pct}</span>
      </div>
      <span class="text-muted-foreground transition-transform group-hover:translate-x-0.5" aria-hidden="true">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="m9 18 6-6-6-6" />
        </svg>
      </span>
    </div>
  </div>
</Card>
