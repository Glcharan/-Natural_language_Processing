import clsx from 'clsx'

const MAP = {
  CRITICAL: 'badge-critical',
  HIGH:     'badge-high',
  MEDIUM:   'badge-medium',
  INFO:     'badge-info',
  BENIGN:   'badge-benign',
  LOW:      'badge-info',
}

export default function SeverityBadge({ severity }) {
  return (
    <span className={clsx(MAP[severity?.toUpperCase()] || 'badge-info')}>
      {severity}
    </span>
  )
}
