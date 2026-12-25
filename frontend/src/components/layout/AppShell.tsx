import { useState } from 'react'
import type { ReactNode } from 'react'
import {
  BookOpenIcon,
  CheckIcon,
  FileStackIcon,
  LayoutDashboardIcon,
  MenuIcon,
  RulerIcon,
} from 'lucide-react'
import { NavLink } from 'react-router-dom'

import { ThemeToggle } from '@/components/theme-toggle'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { Sheet, SheetContent, SheetTitle } from '@/components/ui/sheet'
import { cn } from '@/lib/utils'

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboardIcon, end: true },
  { to: '/drawings', label: 'Drawings', icon: FileStackIcon, end: false },
]

const API_DOCS_URL = 'http://127.0.0.1:8000/docs'

function Brand() {
  return (
    <div className="flex items-center gap-3">
      <div className="flex size-9 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-primary/70 text-primary-foreground shadow-lg shadow-primary/25">
        <RulerIcon className="size-4.5" />
      </div>
      <div className="leading-tight">
        <p className="text-[15px] font-semibold tracking-tight">DrawCheck</p>
        <p className="text-[11px] text-muted-foreground">Measurement &amp; Verification</p>
      </div>
    </div>
  )
}

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center px-5">
        <Brand />
      </div>

      <nav className="flex-1 px-3 py-2">
        <p className="mb-2 px-3 text-[10px] font-semibold tracking-[0.14em] text-muted-foreground/70 uppercase">
          Workspace
        </p>
        <div className="space-y-1">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={onNavigate}
              className={({ isActive }) =>
                cn(
                  'group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-200',
                  isActive
                    ? 'bg-primary/10 text-primary ring-1 ring-primary/15'
                    : 'text-muted-foreground hover:bg-sidebar-accent hover:text-foreground',
                )
              }
            >
              <item.icon className="size-4" />
              {item.label}
            </NavLink>
          ))}
        </div>
      </nav>

      <div className="p-3">
        <div className="rounded-2xl border border-border/70 bg-card/70 p-4 shadow-[0_1px_2px_0_rgb(0_0_0/0.03)]">
          <div className="flex items-center gap-2.5">
            <div className="flex size-7 items-center justify-center rounded-full bg-emerald-500/12 text-emerald-600 dark:text-emerald-400">
              <CheckIcon className="size-3.5" />
            </div>
            <div className="leading-tight">
              <p className="text-xs font-semibold">All modules complete</p>
              <p className="text-[11px] text-muted-foreground">M0 – M6 · v1.0</p>
            </div>
          </div>
          <Progress value={100} className="mt-3" />
        </div>
      </div>
    </div>
  )
}

export function AppShell({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false)

  return (
    <div className="relative min-h-svh bg-background">
      <div
        aria-hidden
        className="page-glow pointer-events-none fixed inset-x-0 top-0 z-0 h-[480px]"
      />

      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-sidebar-border bg-sidebar/80 backdrop-blur-xl md:flex">
        <SidebarContent />
      </aside>

      <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
        <SheetContent
          side="left"
          className="w-72 gap-0 border-sidebar-border bg-sidebar p-0 sm:max-w-xs"
        >
          <SheetTitle className="sr-only">Navigation</SheetTitle>
          <SidebarContent onNavigate={() => setMobileOpen(false)} />
        </SheetContent>
      </Sheet>

      <div className="relative z-10 md:pl-64">
        <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-border/60 bg-background/70 px-4 backdrop-blur-xl md:px-8">
          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation"
          >
            <MenuIcon />
          </Button>

          <div className="flex items-center gap-2 md:hidden">
            <div className="flex size-7 items-center justify-center rounded-lg bg-gradient-to-br from-primary to-primary/70 text-primary-foreground">
              <RulerIcon className="size-3.5" />
            </div>
            <span className="text-sm font-semibold tracking-tight">DrawCheck</span>
          </div>

          <div className="ml-auto flex items-center gap-1">
            <Button
              variant="ghost"
              size="sm"
              className="hidden text-muted-foreground sm:inline-flex"
              nativeButton={false}
              render={<a href={API_DOCS_URL} target="_blank" rel="noreferrer" />}
            >
              <BookOpenIcon />
              API docs
            </Button>
            <ThemeToggle />
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl px-4 py-8 md:px-8 md:py-10">{children}</main>
      </div>
    </div>
  )
}
