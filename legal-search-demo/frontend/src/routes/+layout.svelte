<script lang="ts">
  import '../app.css';
  import { page } from '$app/stores';
  import Badge from '$lib/components/ui/Badge.svelte';
  import AuthGate from '$lib/components/AuthGate.svelte';
  import { revokeAccess } from '$lib/auth';

  let { children } = $props();

  const tabs = [
    { href: '/', label: 'Tìm kiếm' },
    { href: '/spelling', label: 'Sửa chính tả' }
  ];

  const isActive = (href: string, path: string) =>
    href === '/' ? path === '/' : path.startsWith(href);

  function signOut() {
    revokeAccess();
    location.reload();
  }
</script>

<AuthGate>
  <div class="flex min-h-screen flex-col">
    <header class="sticky top-0 z-20 border-b border-border bg-card/80 backdrop-blur-md">
      <div class="container flex flex-col gap-3 py-4 sm:gap-4 sm:py-5">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="flex min-w-0 items-center gap-3">
            <div
              class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm shadow-primary/30"
              aria-hidden="true"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="m21 21-4.3-4.3" /><circle cx="11" cy="11" r="8" />
              </svg>
            </div>
            <div class="min-w-0">
              <h1 class="truncate font-display text-base font-bold leading-tight sm:text-lg">Tìm kiếm văn bản pháp luật</h1>
              <p class="truncate text-xs text-muted-foreground">Tìm kiếm ngữ nghĩa tiếng Việt · chạy cục bộ</p>
            </div>
          </div>

          <div class="flex shrink-0 items-center gap-2">
            <!-- Permanent honesty label, DM Mono pill in the green wash. Do not remove. -->
            <Badge variant="accent" class="hidden font-mono sm:inline-flex">Bản demo trên dữ liệu mô phỏng</Badge>
            <Badge variant="accent" class="font-mono sm:hidden">Dữ liệu mô phỏng</Badge>
            <button
              onclick={signOut}
              class="rounded-md p-2 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
              title="Đăng xuất"
              aria-label="Đăng xuất"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><polyline points="16 17 21 12 16 7" /><line x1="21" x2="9" y1="12" y2="12" />
              </svg>
            </button>
          </div>
        </div>

        <nav class="flex w-fit gap-1 rounded-lg bg-muted p-1">
          {#each tabs as tab}
            <a
              href={tab.href}
              class="rounded-md px-4 py-1.5 text-sm font-medium transition-colors {isActive(
                tab.href,
                $page.url.pathname
              )
                ? 'bg-card text-foreground shadow-sm'
                : 'text-muted-foreground hover:text-foreground'}"
            >
              {tab.label}
            </a>
          {/each}
        </nav>
      </div>
    </header>

    <main class="container flex-1 py-6 sm:py-10">
      {@render children?.()}
    </main>

    <footer class="border-t border-border py-5">
      <div class="container text-xs text-muted-foreground">
        Dữ liệu là văn bản mô phỏng, không phải bản án thật. Tìm kiếm dùng mô hình mã nguồn mở, chạy cục bộ trên CPU.
      </div>
    </footer>
  </div>
</AuthGate>
