import type { TagColor } from '@/api/generated'

/** Every color a tag can have, in the order the picker shows them (the backend's palette). */
export const TAG_COLORS = [
  'gray',
  'red',
  'orange',
  'amber',
  'green',
  'teal',
  'blue',
  'indigo',
  'purple',
  'pink',
] as const satisfies readonly TagColor[]

// Written out in full so Tailwind sees each class; the tokens live in index.css.
export const TAG_COLOR_CLASSES: Record<TagColor, string> = {
  gray: 'bg-tag-gray text-tag-gray-foreground',
  red: 'bg-tag-red text-tag-red-foreground',
  orange: 'bg-tag-orange text-tag-orange-foreground',
  amber: 'bg-tag-amber text-tag-amber-foreground',
  green: 'bg-tag-green text-tag-green-foreground',
  teal: 'bg-tag-teal text-tag-teal-foreground',
  blue: 'bg-tag-blue text-tag-blue-foreground',
  indigo: 'bg-tag-indigo text-tag-indigo-foreground',
  purple: 'bg-tag-purple text-tag-purple-foreground',
  pink: 'bg-tag-pink text-tag-pink-foreground',
}
