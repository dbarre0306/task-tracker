import type { ReactNode } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'

/** When the terms below last changed; update it with them. */
export const TERMS_UPDATED = 'December 14, 2026'

function Term({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-1">
      <h3 className="font-heading text-base font-semibold tracking-tight">{title}</h3>
      <p className="text-muted-foreground">{children}</p>
    </section>
  )
}

interface Props {
  /** Classes for the link itself, so it matches the text around it. */
  className?: string
}

/**
 * A "Terms" link that opens the terms of use in a dialog, so reading them never leaves the
 * page (a half-filled registration form stays as it was).
 */
export function TermsLink({ className }: Props) {
  return (
    <Dialog>
      {/* type="button": inside the registration form it must not submit it. */}
      <DialogTrigger type="button" className={'cursor-pointer ' + (className ?? '')}>
        Terms
      </DialogTrigger>
      <DialogContent className="flex max-h-[85vh] flex-col sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Terms of use</DialogTitle>
          <DialogDescription>Last updated {TERMS_UPDATED}</DialogDescription>
        </DialogHeader>
        <div className="-mx-4 min-h-0 space-y-4 overflow-y-auto px-4 leading-relaxed">
          <Term title="This is a demo">
            Task Tracker is a demonstration project, free to try. It is provided as is, with no
            warranty of any kind, and may be unavailable, changed or shut down at any time.
          </Term>
          <Term title="Your data may be reset">
            Workspaces and everything in them may be deleted at any time, without notice. Don't keep
            anything here you can't afford to lose.
          </Term>
          <Term title="Don't enter real personal or confidential information">
            The sample colleagues are fictional and every sign-in address ends in <code>.test</code>
            , so no real email is needed. Keep it that way: no real people's details, no secrets,
            nothing confidential. Choose a password you don't use anywhere else.
          </Term>
          <Term title="Use it fairly">
            Don't post anything illegal, abusive or offensive. Don't point webhooks at systems you
            don't own or aren't allowed to send to, and don't try to break, overload or get around
            the limits of the service.
          </Term>
          <Term title="Content and accounts may be removed">
            Any content, account or workspace may be removed at any time, for any reason.
          </Term>
          <Term title="These terms may change">
            They may be updated at any time; the date at the top says when they last were. Using
            Task Tracker after a change means you accept the new terms.
          </Term>
        </div>
        {/* Nothing to cancel: Close is the way out (with the corner icon and Escape). */}
        <DialogFooter showCloseButton />
      </DialogContent>
    </Dialog>
  )
}
