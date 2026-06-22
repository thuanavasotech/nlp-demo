<script lang="ts">
  import { search, getDoc, type Result, type Doc } from '$lib/api';
  import Input from '$lib/components/ui/Input.svelte';
  import Button from '$lib/components/ui/Button.svelte';
  import Switch from '$lib/components/ui/Switch.svelte';
  import Skeleton from '$lib/components/ui/Skeleton.svelte';
  import ResultCard from '$lib/components/ResultCard.svelte';
  import Drawer from '$lib/components/ui/Drawer.svelte';
  import DocDetail from '$lib/components/DocDetail.svelte';

  let query = $state('');
  let rerank = $state(false);
  let loading = $state(false);
  let searched = $state(false);
  let error = $state('');
  let results = $state<Result[]>([]);

  // Detail drawer state.
  let drawerOpen = $state(false);
  let doc = $state<Doc | null>(null);
  let docLoading = $state(false);
  let docError = $state('');

  async function openDoc(id: string) {
    drawerOpen = true;
    doc = null;
    docError = '';
    docLoading = true;
    try {
      doc = await getDoc(id);
    } catch (e) {
      docError = e instanceof Error ? e.message : String(e);
    } finally {
      docLoading = false;
    }
  }

  const examples = [
    'người bán giao hàng muộn rồi nói tại thiên tai nên không chịu phạt',
    'công ty cho nghỉ việc lúc đang mang bầu',
    'chó nhà hàng xóm thả rông cắn người phải đi viện',
    'anh em tranh nhau căn nhà bố mẹ để lại mà không có giấy gì',
    'quán karaoke gần nhà mở nhạc ầm ĩ cả đêm không ngủ được'
  ];

  async function run() {
    if (!query.trim() || loading) return;
    loading = true;
    error = '';
    searched = true;
    try {
      const r = await search(query, 'hybrid', rerank);
      results = r.results;
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
      results = [];
    } finally {
      loading = false;
    }
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Enter') run();
  }

  function useExample(q: string) {
    query = q;
    run();
  }
</script>

<section class="mx-auto max-w-3xl space-y-6 sm:space-y-8">
  <div class="space-y-2 text-center">
    <h2 class="font-display text-2xl font-bold tracking-tight sm:text-3xl">Tìm kiếm ngữ nghĩa</h2>
    <p class="mx-auto max-w-xl text-sm text-muted-foreground">
      Mô tả tình huống bằng tiếng Việt thường ngày. Hệ thống tìm bản án liên quan theo ý nghĩa,
      không chỉ theo từ khóa, và tô sáng đoạn khớp.
    </p>
  </div>

  <!-- Search panel -->
  <div class="rounded-2xl border border-border bg-card p-4 shadow-sm sm:p-5">
    <div class="flex flex-col gap-3 sm:flex-row">
      <div class="relative flex-1">
        <span class="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-muted-foreground">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="m21 21-4.3-4.3" /><circle cx="11" cy="11" r="8" />
          </svg>
        </span>
        <Input
          bind:value={query}
          {onkeydown}
          placeholder="Ví dụ: giao hàng trễ rồi viện dẫn bất khả kháng…"
          class="h-12 pl-11"
        />
      </div>
      <Button onclick={run} size="lg" class="h-12" disabled={loading}>
        {loading ? 'Đang tìm…' : 'Tìm kiếm'}
      </Button>
    </div>

    <div class="mt-4 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-wrap gap-2">
        {#each examples as ex}
          <button
            class="rounded-full border border-border bg-background px-3 py-1 text-xs text-muted-foreground transition-colors hover:border-primary hover:text-foreground"
            onclick={() => useExample(ex)}
          >
            {ex.length > 34 ? ex.slice(0, 34) + '…' : ex}
          </button>
        {/each}
      </div>
      <label class="flex shrink-0 cursor-pointer items-center gap-2 text-sm" title="Xếp hạng lại bằng cross-encoder (tải mô hình lần đầu)">
        <Switch bind:checked={rerank} />
        <span class="font-mono text-xs text-muted-foreground">Rerank</span>
      </label>
    </div>
  </div>

  {#if error}
    <p class="rounded-md bg-destructive/10 px-4 py-3 text-sm text-destructive">{error}</p>
  {/if}

  {#if loading}
    <div class="space-y-3">
      {#each Array(4) as _}
        <Skeleton class="h-28 w-full rounded-lg" />
      {/each}
    </div>
  {:else if searched && results.length === 0 && !error}
    <div class="rounded-xl border border-dashed border-border py-12 text-center">
      <p class="text-sm text-muted-foreground">Không tìm thấy kết quả phù hợp.</p>
    </div>
  {:else if results.length > 0}
    <div class="space-y-3">
      <p class="text-xs font-medium uppercase tracking-wide text-muted-foreground">
        {results.length} bản án liên quan
      </p>
      {#each results as r, i}
        <ResultCard result={r} rank={i + 1} onopen={openDoc} />
      {/each}
    </div>
  {/if}
</section>

<Drawer bind:open={drawerOpen} title="Toàn văn bản án">
  <DocDetail {doc} loading={docLoading} error={docError} />
</Drawer>
