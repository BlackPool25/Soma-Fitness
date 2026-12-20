import { useNavigate } from 'react-router-dom'
import { WarningCircle } from '@phosphor-icons/react'
import { Button, PageHeader } from '../components/ui'

export default function NotFound() {
  const navigate = useNavigate()
  return (
    <div className="page">
      <PageHeader title="Lost the signal" />
      <div className="empty">
        <WarningCircle size={30} className="tone-warn" />
        <div className="empty__title">Page not found</div>
        <div>That route does not exist in Soma.</div>
        <Button variant="primary" onClick={() => navigate("/")}>Back to Today</Button>
      </div>
    </div>
  )
}
