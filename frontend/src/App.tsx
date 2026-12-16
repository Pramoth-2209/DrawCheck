import { Navigate, Route, Routes } from 'react-router-dom'

import { AppShell } from '@/components/layout/AppShell'
import Dashboard from '@/pages/Dashboard'
import DrawingDetail from '@/pages/DrawingDetail'
import Drawings from '@/pages/Drawings'

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/drawings" element={<Drawings />} />
        <Route path="/drawings/:id" element={<DrawingDetail />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppShell>
  )
}
