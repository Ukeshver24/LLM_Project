import { Link } from 'react-router'

import PageHeader from '../components/PageHeader'

export default function NotFoundPage() {
  return (
    <>
      <PageHeader title="Page not found" description="This page does not exist." />
      <Link to="/" className="text-sm text-accent-400 hover:underline">
        ← Back to home
      </Link>
    </>
  )
}
