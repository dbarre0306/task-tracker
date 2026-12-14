import { TermsLink } from '@/components/TermsLink'

interface Props {
  className?: string
}

const linkClass = 'underline-offset-4 hover:text-foreground hover:underline'

/**
 * The line at the foot of every page: this year and the author, linked to their site, and the
 * Terms.
 */
export function Copyright({ className }: Props) {
  return (
    <p className={'text-xs text-muted-foreground ' + (className ?? '')}>
      © {new Date().getFullYear()}{' '}
      <a
        href="https://donaldbarre.com"
        target="_blank"
        rel="noopener noreferrer"
        className={linkClass}
      >
        Donald A. Barre
      </a>
      <span aria-hidden> · </span>
      <TermsLink className={linkClass} />
    </p>
  )
}
