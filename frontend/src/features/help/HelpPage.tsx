import { Check } from 'lucide-react'
import { useEffect, type ReactNode } from 'react'
import { Link, useLocation } from 'react-router'
import { DataTable, TD, TH, TR } from '@/components/DataTable'
import { PageHeader } from '@/components/layout/PageHeader'
import { MAX_TAGS_PER_TEAM } from '@/features/tags/schemas'
import { HELP_SECTIONS, type SectionId } from './sections'

// The server's rules, restated for people. The server has the final say; keep these in step.
/** `people_limit` in `users.list`. */
const PEOPLE_LIMIT = 50
/** `finished_shown_days` in `tasks.board`. */
const FINISHED_SHOWN_DAYS = 14
/** Failed deliveries in a row that turn a webhook off. */
const WEBHOOK_FAILURES_TO_DISABLE = 3
/** How many comments a task's thread shows, and loads per "Show earlier". */
const COMMENTS_PAGE = 20

/** Which roles may do what, mirroring the backend's role matrix (`permissions.py`). */
const ROLE_MATRIX: { action: string; viewer: boolean; contributor: boolean }[] = [
  { action: "See the team's projects and tasks", viewer: true, contributor: true },
  { action: 'Comment on tasks, delete your own comments', viewer: true, contributor: true },
  { action: "See the team's members, roles and WIP limits", viewer: true, contributor: true },
  {
    action: 'Create and edit tasks, move them on the board, tag them',
    viewer: false,
    contributor: true,
  },
  { action: 'Create and rename projects', viewer: false, contributor: true },
  { action: 'Delete projects', viewer: false, contributor: false },
  { action: 'Create, edit and delete tags', viewer: false, contributor: false },
  { action: "Delete anyone's comment", viewer: false, contributor: false },
  {
    action: 'Add and remove members, change roles, set WIP limits',
    viewer: false,
    contributor: false,
  },
  { action: 'Webhooks and the audit log', viewer: false, contributor: false },
]

/** How the app works, one section per question people ask, each with its own anchor. */
export function HelpPage() {
  useScrollToHash()

  return (
    <section className="space-y-8">
      <PageHeader
        title="Help"
        description="How teams, projects and tasks fit together, and the rules worth knowing."
      />
      <div className="grid gap-10 lg:grid-cols-[13rem_minmax(0,1fr)]">
        <nav aria-label="On this page" className="lg:sticky lg:top-20 lg:self-start">
          <p className="mb-2 text-xs font-medium tracking-wide text-muted-foreground uppercase">
            On this page
          </p>
          <ol className="space-y-1 text-sm">
            {HELP_SECTIONS.map((s) => (
              <li key={s.id}>
                <Link
                  to={{ hash: s.id }}
                  className="text-muted-foreground hover:text-foreground hover:underline"
                >
                  {s.title}
                </Link>
              </li>
            ))}
          </ol>
        </nav>
        <div className="max-w-2xl space-y-12">
          <Section id="getting-around">
            <P>
              Everything you do happens in your <b>workspace</b>, which holds everyone in your
              organization. Inside it, people work in <b>teams</b>, teams have <b>projects</b>, and
              projects hold <b>tasks</b>.
            </P>
            <P>
              The sidebar has your team&apos;s pages; switch teams with the team switcher. Your{' '}
              <b>dashboard</b> is the home page: the open tasks assigned to you across all your
              teams, what&apos;s due in the next 14 days, and how many tasks you have in progress in
              each team. Team owners also see their team&apos;s overdue and urgent work,
              everyone&apos;s load, and the open tasks nobody has picked up.
            </P>
            <P>
              If you created the workspace, it came with a few sample teams and colleagues so you
              have something to explore. The sample colleagues sign in with your password, and you
              can change or remove their work like anything else.
            </P>
          </Section>

          <Section id="teams-and-roles">
            <P>Everyone in a team has one of three roles:</P>
            <RoleTable />
            <P>
              Anyone can create a team, and they become its owner. A team always has at least one
              owner, so the last owner can&apos;t be removed or made a contributor or viewer.
            </P>
            <P>
              Removing someone from a team, or making them a viewer, leaves their open tasks there
              (to do and in progress) unassigned, so someone else can pick them up. Their done and
              cancelled tasks keep their name.
            </P>
          </Section>

          <Section id="projects-and-tasks">
            <P>
              A project has its own list of tasks and its own board, and opens in whichever of the
              two you used last. Each task has an <b>ID</b>, the project&apos;s key and a number,
              that you can use to refer to it anywhere.
            </P>
            <P>
              Tasks have a status (<i>To do</i>, <i>In progress</i>, <i>Done</i>, <i>Cancelled</i>),
              a priority (<i>Low</i> to <i>Urgent</i>), an optional assignee and due date, and tags.
              Click a task to open it in a side panel. The list or board stays beside it, and the
              panel has its own address you can share.
            </P>
            <P>
              If someone else saved a task while you were editing it, you&apos;ll be asked to choose
              between their version and yours, so neither of you silently overwrites the other.
            </P>
          </Section>

          <Section id="board">
            <P>The board has one column per status. Drag a card by its grip handle to move it.</P>
            <ul className="list-disc space-y-1.5 pl-5 leading-relaxed">
              <li>
                <b>To do</b> and <b>In progress</b> are in the order your team puts them in: drag
                cards up or down to set priorities.
              </li>
              <li>
                <b>Done</b> and <b>Cancelled</b> are a record of what happened. They always show the
                most recently finished task first, so you can&apos;t reorder them.
              </li>
              <li>
                Finished tasks stay on the board for <b>{FINISHED_SHOWN_DAYS} days</b>. After that
                they&apos;re only in the list view. Nothing is deleted.
              </li>
            </ul>
          </Section>

          <Section id="wip-limits">
            <P>
              An owner can give each member a <b>WIP limit</b>: the most tasks that member can have{' '}
              <i>In progress</i> at once in that team, across all its projects. Once a member is at
              their limit, moving another of their tasks to <i>In progress</i>, or assigning them a
              task that&apos;s already in progress, is refused until they finish or hand one over.
              Unassigned tasks don&apos;t count toward anyone&apos;s limit.
            </P>
            <P>Owners set limits on the team&apos;s Members page. An empty field means no limit.</P>
          </Section>

          <Section id="tags">
            <P>
              Tags label tasks, such as <i>bug</i> or <i>design</i>. Only owners can create, edit
              and delete them, and anyone who can edit a task can tag it. A team can have up to{' '}
              <b>{MAX_TAGS_PER_TEAM} tags</b>, inactive ones included.
            </P>
            <ul className="list-disc space-y-1.5 pl-5 leading-relaxed">
              <li>
                <b>Make a tag inactive</b> to stop it being added to new tasks. It stays on the
                tasks that already have it.
              </li>
              <li>
                <b>Delete a tag</b> to remove it from every task. You&apos;ll be told how many tasks
                will lose it first, and you can&apos;t undo it.
              </li>
            </ul>
          </Section>

          <Section id="comments">
            <P>
              Everyone in a team can comment on its tasks, viewers included. You can delete your own
              comments, and owners can delete anyone&apos;s. The thread shows the latest{' '}
              {COMMENTS_PAGE} comments; <i>Show earlier</i> loads more.
            </P>
          </Section>

          <Section id="people">
            <P>
              The{' '}
              <Link to="/people" className="underline underline-offset-2">
                People
              </Link>{' '}
              page lists everyone in your workspace, with their teams and roles. Anyone who owns a
              team can add a person. A new person starts in no team; an owner adds them to one from
              its Members page. A workspace can have up to <b>{PEOPLE_LIMIT} people</b>.
            </P>
          </Section>

          <Section id="webhooks-and-audit-log">
            <P>
              <b>Webhooks</b> send a message to another service whenever something happens in your
              team: a task is created, updated or deleted, a comment is added, or a tag is deleted.
              When you register one, you&apos;ll see its signing secret <b>once</b>, so copy it
              right away. A delivery that fails is retried a few times. After{' '}
              {WEBHOOK_FAILURES_TO_DISABLE} deliveries in a row fail, the webhook is turned off, and
              an owner can turn it back on.
            </P>
            <P>
              The <b>audit log</b> records who changed what in the team and when, with the values
              before and after. You can filter it by kind of change and by person.
            </P>
          </Section>

          <Section id="limits">
            <DataTable>
              <thead>
                <tr>
                  <th className={TH}>What</th>
                  <th className={TH}>Limit</th>
                </tr>
              </thead>
              <tbody>
                <LimitRow what="People in a workspace" limit={String(PEOPLE_LIMIT)} />
                <LimitRow
                  what="Tags per team, active and inactive"
                  limit={String(MAX_TAGS_PER_TEAM)}
                />
                <LimitRow
                  what="Finished tasks on the board"
                  limit={`${FINISHED_SHOWN_DAYS} days`}
                />
                <LimitRow
                  what="Failed deliveries before a webhook is turned off"
                  limit={`${WEBHOOK_FAILURES_TO_DISABLE} in a row`}
                />
              </tbody>
            </DataTable>
          </Section>
        </div>
      </div>
    </section>
  )
}

/**
 * Bring the section in the address into view: on arrival from a link elsewhere
 * (`/help#wip-limits`) and on each contents click. The router doesn't scroll to a hash itself.
 */
function useScrollToHash() {
  const { hash } = useLocation()
  useEffect(() => {
    if (!hash) return
    const smooth = !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    document
      .getElementById(decodeURIComponent(hash.slice(1)))
      ?.scrollIntoView?.({ block: 'start', behavior: smooth ? 'smooth' : 'auto' })
  }, [hash])
}

function Section({ id, children }: { id: SectionId; children: ReactNode }) {
  const title = HELP_SECTIONS.find((s) => s.id === id)?.title
  return (
    // scroll-mt-20 clears AppShell's sticky header (h-14) with a gap, so the title stays visible.
    <section id={id} aria-labelledby={`${id}-title`} className="scroll-mt-20 space-y-3">
      <h2 id={`${id}-title`} className="font-heading text-xl font-semibold tracking-tight">
        {title}
      </h2>
      {children}
    </section>
  )
}

function P({ children }: { children: ReactNode }) {
  return <p className="leading-relaxed">{children}</p>
}

function RoleTable() {
  return (
    <DataTable>
      <thead>
        <tr>
          <th className={TH}>
            <span className="sr-only">Action</span>
          </th>
          <th className={`${TH} text-center`}>Viewer</th>
          <th className={`${TH} text-center`}>Contributor</th>
          <th className={`${TH} text-center`}>Owner</th>
        </tr>
      </thead>
      <tbody>
        {ROLE_MATRIX.map((row) => (
          <tr key={row.action} className={TR}>
            <th scope="row" className={`${TD} font-normal`}>
              {row.action}
            </th>
            <Allowed yes={row.viewer} />
            <Allowed yes={row.contributor} />
            <Allowed yes />
          </tr>
        ))}
      </tbody>
    </DataTable>
  )
}

function Allowed({ yes }: { yes: boolean }) {
  return (
    <td className={`${TD} text-center`}>
      {yes ? (
        <>
          <Check aria-hidden className="mx-auto size-4" />
          <span className="sr-only">Yes</span>
        </>
      ) : (
        <span className="sr-only">No</span>
      )}
    </td>
  )
}

function LimitRow({ what, limit }: { what: string; limit: string }) {
  return (
    <tr className={TR}>
      <td className={TD}>{what}</td>
      <td className={`${TD} tabular-nums`}>{limit}</td>
    </tr>
  )
}
