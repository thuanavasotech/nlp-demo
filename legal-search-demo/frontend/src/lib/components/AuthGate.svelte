<script lang="ts">
  import { onMount } from 'svelte';
  import { grantAccess, hasValidSession, CODE_LENGTH } from '$lib/auth';
  import Button from '$lib/components/ui/Button.svelte';

  let { children } = $props();

  let ready = $state(false); // avoids a flash of the gate before we read storage
  let unlocked = $state(false);
  let code = $state('');
  let error = $state('');
  let shake = $state(false);

  onMount(() => {
    unlocked = hasValidSession();
    ready = true;
  });

  function onInput(e: Event) {
    // Capitalized: keep only letters/digits, force uppercase, cap at length.
    const raw = (e.target as HTMLInputElement).value.toUpperCase().replace(/[^A-Z0-9]/g, '');
    code = raw.slice(0, CODE_LENGTH);
    error = '';
  }

  function submit() {
    if (grantAccess(code)) {
      unlocked = true;
      return;
    }
    error = 'Mã truy cập không đúng.';
    shake = true;
    code = '';
    setTimeout(() => (shake = false), 450);
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Enter') submit();
  }
</script>

{#if !ready}
  <!-- one frame of nothing while we read localStorage -->
{:else if unlocked}
  {@render children?.()}
{:else}
  <div class="flex min-h-screen items-center justify-center bg-background px-4">
    <div
      class="w-full max-w-sm rounded-2xl border border-border bg-card p-8 shadow-xl shadow-black/5 {shake
        ? 'animate-shake'
        : ''}"
    >
      <div class="flex flex-col items-center gap-3 text-center">
        <div
          class="flex h-12 w-12 items-center justify-center rounded-xl bg-primary text-primary-foreground"
          aria-hidden="true"
        >
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <rect width="18" height="11" x="3" y="11" rx="2" ry="2" /><path d="M7 11V7a5 5 0 0 1 10 0v4" />
          </svg>
        </div>
        <div class="space-y-1">
          <h1 class="font-display text-xl font-bold leading-tight">Tìm kiếm văn bản pháp luật</h1>
          <p class="text-sm text-muted-foreground">Nhập mã truy cập gồm {CODE_LENGTH} ký tự để tiếp tục.</p>
        </div>
      </div>

      <div class="mt-6 space-y-3">
        <input
          value={code}
          oninput={onInput}
          {onkeydown}
          inputmode="text"
          autocomplete="off"
          autocapitalize="characters"
          spellcheck="false"
          aria-label="Mã truy cập"
          placeholder="•••••••"
          class="w-full rounded-lg border border-input bg-background px-4 py-3 text-center font-mono text-lg font-medium uppercase tracking-[0.4em] outline-none transition-colors placeholder:tracking-[0.3em] placeholder:text-muted-foreground/50 focus:border-primary focus:ring-2 focus:ring-ring/40"
        />

        {#if error}
          <p class="text-center text-sm text-destructive">{error}</p>
        {/if}

        <Button onclick={submit} size="lg" class="w-full" disabled={code.length < CODE_LENGTH}>
          Mở khóa
        </Button>
      </div>

      <p class="mt-5 text-center text-xs text-muted-foreground">
        Phiên đăng nhập có hiệu lực 7 ngày trên trình duyệt này.
      </p>
    </div>
  </div>
{/if}

<style>
  :global(.animate-shake) {
    animation: shake 0.4s cubic-bezier(0.36, 0.07, 0.19, 0.97) both;
  }
  @keyframes shake {
    10%, 90% { transform: translateX(-1px); }
    20%, 80% { transform: translateX(2px); }
    30%, 50%, 70% { transform: translateX(-5px); }
    40%, 60% { transform: translateX(5px); }
  }
</style>
