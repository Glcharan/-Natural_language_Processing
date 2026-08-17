import { motion } from 'framer-motion'

export default function LoadingSpinner({ size = 'md', text = 'Loading…' }) {
  const sizes = { sm: 'w-6 h-6', md: 'w-10 h-10', lg: 'w-16 h-16' }
  return (
    <div className="flex flex-col items-center justify-center gap-3 p-8">
      <motion.div
        className={`${sizes[size]} rounded-full border-2`}
        style={{ borderColor: 'var(--cyber-border)', borderTopColor: 'var(--cyber-cyan)' }}
        animate={{ rotate: 360 }}
        transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
      />
      {text && <p className="text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>{text}</p>}
    </div>
  )
}
