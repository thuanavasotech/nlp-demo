<script lang="ts">
  import { spell } from '$lib/api';
  import Textarea from '$lib/components/ui/Textarea.svelte';
  import Button from '$lib/components/ui/Button.svelte';
  import Card from '$lib/components/ui/Card.svelte';
  import Skeleton from '$lib/components/ui/Skeleton.svelte';

  let text = $state('');
  let corrected = $state('');
  let loading = $state(false);
  let done = $state(false);
  let error = $state('');

  const sample = 'toa an nhan dan tinh ABC xet xu vu an tranh chap hop dong vay tai san, bi don khong tra no';

  async function run() {
    if (!text.trim() || loading) return;
    loading = true;
    error = '';
    done = false;
    try {
      const r = await spell(text);
      corrected = r.corrected;
      done = true;
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      loading = false;
    }
  }
</script>

<section class="mx-auto max-w-3xl space-y-6">
  <div class="space-y-2 text-center">
    <h2 class="font-display text-2xl font-bold tracking-tight sm:text-3xl">Sửa lỗi chính tả</h2>
    <p class="mx-auto max-w-xl text-sm text-muted-foreground">
      Dán đoạn tiếng Việt bị thiếu dấu, sai chính tả hoặc lỗi OCR để được làm sạch.
    </p>
  </div>

  <div class="space-y-3 rounded-2xl border border-border bg-card p-4 shadow-sm sm:p-5">
    <Textarea bind:value={text} placeholder="Dán văn bản cần sửa…" rows={5} />
    <div class="flex items-center gap-3">
      <Button onclick={run} disabled={loading}>{loading ? 'Đang xử lý…' : 'Sửa lỗi'}</Button>
      <button
        class="text-xs text-muted-foreground underline-offset-2 hover:underline"
        onclick={() => (text = sample)}
      >
        Dùng ví dụ
      </button>
    </div>
  </div>

  {#if error}
    <p class="rounded-md bg-destructive/10 px-4 py-3 text-sm text-destructive">{error}</p>
  {/if}

  {#if loading}
    <Skeleton class="h-28 w-full" />
  {:else if done}
    <Card class="space-y-2 p-5">
      <p class="font-mono text-xs uppercase tracking-wide text-muted-foreground">Kết quả</p>
      <p class="text-sm leading-relaxed">{corrected}</p>
    </Card>
  {/if}

  <p class="text-xs text-muted-foreground">
    Lưu ý: chức năng sửa lỗi sử dụng mô hình ngôn ngữ AI. Nếu dịch vụ tạm thời không khả dụng,
    văn bản sẽ được giữ nguyên.
  </p>
</section>
