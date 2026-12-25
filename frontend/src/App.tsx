import { Navigate, Route, Routes } from 'react-router-dom'

import { AppShell } from '@/components/layout/AppShell'
import CaptureDetail from '@/pages/CaptureDetail'
import Dashboard from '@/pages/Dashboard'
import DrawingDetail from '@/pages/DrawingDetail'
import Drawings from '@/pages/Drawings'
import ReportDetail from '@/pages/ReportDetail'

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/drawings" element={<Drawings />} />
        <Route path="/drawings/:id" element={<DrawingDetail />} />
        <Route path="/captures/:id" element={<CaptureDetail />} />
        <Route path="/reports/:id" element={<ReportDetail />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppShell>
  )
}
