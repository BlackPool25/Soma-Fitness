import { Link } from 'react-router-dom'
import { WarningCircle } from '@phosphor-icons/react'
import { Button, PageHeader } from '../components/ui'

export default function NotFound() {
  return (
    <div className="page">
      <PageHeader title="Lost the signal" />
      <div className="empty">
        <WarningCircle size={30} className="tone-warn" />
        <div className="empty__title">Page not found</div>
        <div>That route does not exist in OSMIUM.</div>
        <Link to="/"><Button variant="primary">Back to Today</Button></Link>
      </div>
    </div>
  )
}
