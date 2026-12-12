import { Tags } from 'lucide-react'
import { useState } from 'react'
import { useTagsListQuery, useTasksSetTagsMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { TaskDetailOut, TaskTagOut } from '@/api/generated'
import { ErrorNote } from '@/components/ErrorNote'
import { SearchBox } from '@/components/SearchBox'
import { TagChip } from '@/components/TagChip'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { pickerOptions } from './tagOptions'

/** The most tags the picker loads; past it, searching narrows the list. */
const PICKER_LIMIT = 100
const SEARCH_MAX = 200

interface Props {
  task: TaskDetailOut
  orgId: string
  /** Set only for people who may change the task's tags; without it the row is read-only. */
  canEdit: boolean
  /** Fetches the task as it now is, so the sheet shows the saved tags (and the new version). */
  reload: () => Promise<unknown>
  /** True while the tags are being saved and the sheet reloads; the sheet holds Edit meanwhile. */
  onBusyChange: (busy: boolean) => void
}

/** The task's tags as chips, and for writers a picker whose ticks are saved together on Save. */
export function TaskTags({ task, orgId, canEdit, reload, onBusyChange }: Props) {
  const [picking, setPicking] = useState(false)
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-1.5">
        {task.tags.length === 0 && <span>No tags</span>}
        {task.tags.map((t) => (
          <TagChip key={t.id} name={t.name} color={t.color} inactive={!t.is_active} />
        ))}
        {canEdit && !picking && (
          <Button variant="ghost" size="sm" onClick={() => setPicking(true)}>
            <Tags aria-hidden />
            Edit tags
          </Button>
        )}
      </div>
      {canEdit && picking && (
        <TagPicker
          task={task}
          orgId={orgId}
          reload={reload}
          onBusyChange={onBusyChange}
          onDone={() => setPicking(false)}
        />
      )}
    </div>
  )
}

/** Why a change of tags was refused, in words. */
function setTagsError(err: unknown): string {
  const { status, code } = apiError(err)
  if (code === 'tag_inactive') return "That tag was made inactive, so it can't be added."
  if (code === 'unknown_tag') return 'That tag is no longer in this organization.'
  if (status === 403) return 'You no longer have permission to change this task.'
  if (status === 404) return 'This task no longer exists.'
  return 'Something went wrong. Please try again.'
}

/** The picked ids are the task's tags already, so there is nothing to save. */
function isUnchanged(picked: string[], current: TaskTagOut[]): boolean {
  const ids = new Set(current.map((t) => t.id))
  return picked.length === ids.size && picked.every((id) => ids.has(id))
}

/** An inactive tag the task has that is no longer ticked: Save will take it off for good. */
function isLeaving(tag: TaskTagOut, picked: Set<string>): boolean {
  return !tag.is_active && !picked.has(tag.id)
}

interface PickerProps extends Omit<Props, 'canEdit'> {
  onDone: () => void
}

/** Ticks and unticks stay here until Save sends them in one `tasks.setTags`; Cancel drops them.
 * So an inactive tag unticked by mistake can be ticked again: it was never taken off. */
function TagPicker({ task, orgId, reload, onBusyChange, onDone }: PickerProps) {
  const [search, setSearch] = useState('')
  const [setTags] = useTasksSetTagsMutation()
  const [picked, setPicked] = useState(() => task.tags.map((t) => t.id))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const { data, isLoading } = useTagsListQuery({
    orgId,
    active: 'active',
    search: search || undefined,
    limit: PICKER_LIMIT,
  })
  const ticked = new Set(picked)
  const options = pickerOptions(data?.tags ?? [], task.tags, search)

  const toggle = (tag: TaskTagOut) =>
    setPicked((ids) =>
      ids.includes(tag.id) ? ids.filter((id) => id !== tag.id) : [...ids, tag.id],
    )

  const save = async () => {
    setError(null)
    setSaving(true)
    onBusyChange(true)
    try {
      await setTags({ tasksSetTagsRequest: { task_id: task.id, tag_ids: picked } }).unwrap()
      await reload()
      onDone()
    } catch (err) {
      setError(setTagsError(err))
    } finally {
      setSaving(false)
      onBusyChange(false)
    }
  }

  return (
    <div className="space-y-3 rounded-lg border p-3">
      {error && <ErrorNote title="Couldn't change the tags">{error}</ErrorNote>}
      <SearchBox
        label="Search tags"
        placeholder="Search tags"
        maxLength={SEARCH_MAX}
        search={search}
        onSearch={setSearch}
      />
      {isLoading && <p className="text-sm text-muted-foreground">Loading tags…</p>}
      {data && options.length === 0 && (
        <p className="text-sm text-muted-foreground">
          {search ? 'No tags match this search.' : 'This organization has no tags yet.'}
        </p>
      )}
      {options.length > 0 && (
        <fieldset disabled={saving}>
          <legend className="sr-only">Tags on {task.key}</legend>
          <ul className="max-h-64 space-y-0.5 overflow-y-auto">
            {options.map((t) => (
              <li key={t.id}>
                <label
                  className={cn(
                    'flex cursor-pointer items-center gap-2.5 rounded-md px-2 py-1.5 text-sm',
                    'hover:bg-muted/60 has-[:disabled]:cursor-default',
                  )}
                >
                  <input
                    type="checkbox"
                    className="size-4 accent-foreground"
                    checked={ticked.has(t.id)}
                    onChange={() => toggle(t)}
                  />
                  <TagChip
                    name={t.name}
                    color={t.color}
                    size="sm"
                    inactive={!t.is_active}
                    struck={isLeaving(t, ticked)}
                  />
                  {!t.is_active && (
                    // The chip already tells screen readers it is inactive.
                    <span aria-hidden className="text-xs text-muted-foreground">
                      (inactive)
                    </span>
                  )}
                </label>
              </li>
            ))}
          </ul>
        </fieldset>
      )}
      {data?.has_more && (
        <p className="text-xs text-muted-foreground">
          Showing the first {PICKER_LIMIT} tags. Search to find others.
        </p>
      )}
      <div className="flex items-center justify-end gap-2">
        <span aria-live="polite" className="mr-auto text-xs text-muted-foreground">
          {saving ? 'Saving…' : ''}
        </span>
        <Button type="button" variant="outline" size="sm" disabled={saving} onClick={onDone}>
          Cancel
        </Button>
        <Button
          type="button"
          size="sm"
          disabled={saving || isUnchanged(picked, task.tags)}
          onClick={() => void save()}
        >
          Save
        </Button>
      </div>
    </div>
  )
}
