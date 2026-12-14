interface Props {
  className?: string
}

/** The copyright line at the foot of every page: this year and the author, linked to their site. */
export function Copyright({ className }: Props) {
  return (
    <p className={'text-xs text-muted-foreground ' + (className ?? '')}>
      © {new Date().getFullYear()}{' '}
      <a
        href="https://donaldbarre.com"
        target="_blank"
        rel="noopener noreferrer"
        className="underline-offset-4 hover:text-foreground hover:underline"
      >
        Donald A. Barre
      </a>
    </p>
  )
}
