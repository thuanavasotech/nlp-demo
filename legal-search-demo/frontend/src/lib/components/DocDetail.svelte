<script lang="ts">
  import type { Doc } from '$lib/api';
  import Badge from '$lib/components/ui/Badge.svelte';
  import Skeleton from '$lib/components/ui/Skeleton.svelte';

  let { doc, loading, error }: { doc: Doc | null; loading: boolean; error: string } = $props();

  // Section markers used by the corpus generator (backend/data/generate.py).
  const SECTIONS = [
    { key: 'NỘI DUNG VỤ ÁN:', label: 'Nội dung vụ án' },
    { key: 'NHẬN ĐỊNH CỦA TÒA ÁN:', label: 'Nhận định của tòa án' },
    { key: 'QUYẾT ĐỊNH:', label: 'Quyết định' }
  ];

  interface Parsed {
    header: string;
    sections: { label: string; text: string }[];
  }

  function parse(full: string): Parsed {
    const firstMark = full.indexOf(SECTIONS[0].key);
    const header = (firstMark === -1 ? full : full.slice(0, firstMark)).trim();
    const sections: { label: string; text: string }[] = [];
    for (let i = 0; i < SECTIONS.length; i++) {
      const start = full.indexOf(SECTIONS[i].key);
      if (start === -1) continue;
      const from = start + SECTIONS[i].key.length;
      const nextStarts = SECTIONS.slice(i + 1)
        .map((s) => full.indexOf(s.key))
        .filter((n) => n !== -1);
      const to = nextStarts.length ? Math.min(...nextStarts) : full.length;
      const text = full.slice(from, to).trim();
      if (text) sections.push({ label: SECTIONS[i].label, text });
    }
    return { header, sections };
  }

  const parsed = $derived(doc ? parse(doc.full_text) : null);

  function fmtDate(iso: string): string {
    const [y, m, d] = iso.split('-');
    return d && m && y ? `${d}/${m}/${y}` : iso;
  }
</script>

{#if loading}
  <div class="space-y-4">
    <Skeleton class="h-6 w-40" />
    <Skeleton class="h-24 w-full" />
    <Skeleton class="h-40 w-full" />
  </div>
{:else if error}
  <p class="rounded-md bg-destructive/10 px-4 py-3 text-sm text-destructive">{error}</p>
{:else if doc && parsed}
  <article class="space-y-6">
    <!-- Meta -->
    <div class="space-y-3">
      <div class="flex flex-wrap items-center gap-2">
        <Badge variant="accent">{doc.charge}</Badge>
        <Badge variant="secondary" class="capitalize">{doc.level}</Badge>
        <span class="font-mono text-xs text-muted-foreground">{doc.id}</span>
      </div>
      <p class="text-sm leading-relaxed text-foreground">{doc.summary}</p>
      <div class="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
        <span>{doc.court}</span>
        <span class="font-mono">Ngày {fmtDate(doc.date)}</span>
      </div>
    </div>

    <!-- Raw header block (court / case no / date / v/v) -->
    {#if parsed.header}
      <div class="rounded-lg border border-border bg-muted/40 px-4 py-3">
        <pre class="whitespace-pre-wrap break-words font-mono text-xs leading-relaxed text-muted-foreground">{parsed.header}</pre>
      </div>
    {/if}

    <!-- Sections -->
    {#each parsed.sections as s}
      <section class="space-y-1.5">
        <h3 class="font-display text-xs font-bold uppercase tracking-wide text-primary">{s.label}</h3>
        <p class="whitespace-pre-wrap break-words text-sm leading-relaxed text-foreground">{s.text}</p>
      </section>
    {/each}

    <p class="border-t border-border pt-4 text-xs text-muted-foreground">
      Bản án mô phỏng, không phải tài liệu thật.
    </p>
  </article>
{/if}
