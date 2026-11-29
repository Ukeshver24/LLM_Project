import { Outlet } from 'react-router'

import Sidebar from './Sidebar'

// Sidebar on the left, the current page on the right.
export default function Layout() {
  return (
    <div className="flex h-full">
      <Sidebar />
      <main className="flex-1 overflow-y-auto bg-gradient-to-b from-space-900 to-space-950">
        <div className="mx-auto max-w-6xl px-8 py-8">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
