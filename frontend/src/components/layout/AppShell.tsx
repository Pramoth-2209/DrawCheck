import type { ReactNode } from 'react'
import { FileStackIcon, LayoutDashboardIcon, RulerIcon } from 'lucide-react'
import { NavLink } from 'react-router-dom'

import { cn } from '@/lib/utils'

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboardIcon, end: true },
  { to: '/drawings', label: 'Drawings', icon: FileStackIcon, end: false },
]

function navLinkClass({ isActive }: { isActive: boolean }) {
  return cn(
    'flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
    isActive
      ? 'bg-sidebar-accent text-sidebar-accent-foreground'
      : 'text-muted-foreground hover:bg-sidebar-accent/60 hover:text-foreground',
  )
}

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-svh bg-background">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 flex-col border-r bg-sidebar md:flex">
        <div className="flex h-14 items-center gap-2.5 border-b px-4">
          <div className="flex size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <RulerIcon className="size-4" />
          </div>
          <div className="leading-tight">
            <p className="text-sm font-semibold">DrawCheck</p>
            <p className="text-[11px] text-muted-foreground">Measurement &amp; Verification</p>
          </div>
        </div>

        <nav className="flex flex-1 flex-col gap-1 p-3">
          {NAV_ITEMS.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end} className={navLinkClass}>
              <item.icon className="size-4" />
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="border-t p-3">
          <p className="px-1 text-[11px] font-medium tracking-wide text-muted-foreground uppercase">
            Build progress
          </p>
          <ul className="mt-2 space-y-1 text-xs text-muted-foreground">
            <li className="flex items-center justify-between px-1">
              <span>M0 · Foundation</span>
              <span className="text-emerald-600 dark:text-emerald-400">done</span>
            </li>
            <li className="flex items-center justify-between px-1">
              <span>M1 · Ingestion</span>
              <span className="text-emerald-600 dark:text-emerald-400">done</span>
            </li>
            <li className="flex items-center justify-between px-1">
              <span>M2 · Extraction</span>
              <span className="text-emerald-600 dark:text-emerald-400">done</span>
            </li>
            <li className="flex items-center justify-between px-1">
              <span>M3 · Calibration</span>
              <span className="text-emerald-600 dark:text-emerald-400">done</span>
            </li>
            <li className="flex items-center justify-between px-1">
              <span>M4 · Measurement</span>
              <span className="text-emerald-600 dark:text-emerald-400">done</span>
            </li>
            <li className="flex items-center justify-between px-1">
              <span>M5 · Comparison</span>
              <span className="text-emerald-600 dark:text-emerald-400">done</span>
            </li>
            <li className="flex items-center justify-between px-1">
              <span>M6 · Report</span>
              <span className="text-emerald-600 dark:text-emerald-400">done</span>
            </li>
          </ul>
        </div>
      </aside>

      <div className="md:pl-60">
        <header className="sticky top-0 z-20 flex h-14 items-center gap-3 border-b bg-background/80 px-4 backdrop-blur md:px-8">
          <div className="flex items-center gap-2 md:hidden">
            <div className="flex size-7 items-center justify-center rounded-md bg-primary text-primary-foreground">
              <RulerIcon className="size-3.5" />
            </div>
            <span className="text-sm font-semibold">DrawCheck</span>
          </div>

          <nav className="ml-auto flex items-center gap-1 md:ml-0">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-sm transition-colors',
                    isActive
                      ? 'bg-muted font-medium text-foreground'
                      : 'text-muted-foreground hover:text-foreground',
                  )
                }
              >
                <item.icon className="size-4" />
                <span className="hidden sm:inline">{item.label}</span>
              </NavLink>
            ))}
          </nav>
        </header>

        <main className="mx-auto w-full max-w-6xl px-4 py-6 md:px-8 md:py-8">{children}</main>
      </div>
    </div>
  )
}
