import { type InputHTMLAttributes } from 'react'
import { cn } from '@/lib/utils'

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        'flex h-10 w-full rounded-md border border-line bg-white px-3 text-sm text-ink outline-none placeholder:text-slate-400 focus-visible:border-teal focus-visible:ring-2 focus-visible:ring-teal/20',
        className,
      )}
      {...props}
    />
  )
}
