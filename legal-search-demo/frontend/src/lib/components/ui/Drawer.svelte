<script lang="ts">
  import type { Snippet } from 'svelte';

  interface Props {
    open?: boolean;
    title?: string;
    onclose?: () => void;
    children?: Snippet;
  }

  let { open = $bindable(false), title = '', onclose, children }: Props = $props();

  function close() {
    open = false;
    onclose?.();
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Escape') close();
  }

  // Lock background scroll while the drawer is open.
  $effect(() => {
    if (typeof document === 'undefined') return;
    document.body.style.overflow = open ? 'hidden' : '';
    return () => {
      document.body.style.overflow = '';
    };
  });
</script>

<svelte:window {onkeydown} />

{#if open}
  <!-- Overlay -->
  <div
    class="fixed inset-0 z-40 bg-foreground/40 backdrop-blur-sm"
    onclick={close}
    role="presentation"
    aria-hidden="true"
  ></div>

  <!-- Panel: full width on phones, fixed width on larger screens -->
  <div
    class="drawer-panel fixed inset-y-0 right-0 z-50 flex w-full max-w-full flex-col bg-card shadow-2xl sm:max-w-md md:max-w-lg"
    role="dialog"
    aria-modal="true"
    aria-label={title}
  >
    <header
      class="flex items-center justify-between gap-3 border-b border-border px-4 py-3 sm:px-6"
    >
      <h2 class="truncate font-display text-base font-bold sm:text-lg">{title}</h2>
      <button
        onclick={close}
        class="-mr-1 rounded-md p-2 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
        aria-label="Đóng"
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M18 6 6 18" /><path d="m6 6 12 12" />
        </svg>
      </button>
    </header>

    <div class="flex-1 overflow-y-auto overscroll-contain px-4 py-5 sm:px-6">
      {@render children?.()}
    </div>
  </div>
{/if}

<style>
  .drawer-panel {
    animation: slide-in 0.25s cubic-bezier(0.32, 0.72, 0, 1);
  }
  div[role='presentation'] {
    animation: fade-in 0.2s ease-out;
  }
  @keyframes slide-in {
    from {
      transform: translateX(100%);
    }
    to {
      transform: translateX(0);
    }
  }
  @keyframes fade-in {
    from {
      opacity: 0;
    }
    to {
      opacity: 1;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .drawer-panel,
    div[role='presentation'] {
      animation: none;
    }
  }
</style>
