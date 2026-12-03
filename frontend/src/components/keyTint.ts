/** Tinted ink pairs; a project always gets the same one, picked from its key. */
const TINTS = [
  'bg-[#dce6f7] text-[#24477f] dark:bg-[#22324d] dark:text-[#a9c3ee]',
  'bg-[#d3ece6] text-[#1d5e52] dark:bg-[#1c3833] dark:text-[#8fd1c2]',
  'bg-[#eaddf1] text-[#5b2f73] dark:bg-[#33263d] dark:text-[#cdaee0]',
  'bg-[#f4ddd2] text-[#7a3418] dark:bg-[#3d261e] dark:text-[#edb69c]',
  'bg-[#e4eacf] text-[#4a5a1a] dark:bg-[#2d331c] dark:text-[#c3d38d]',
  'bg-[#f4d9e0] text-[#7b2840] dark:bg-[#3d2129] dark:text-[#eba9bb]',
]

export function tintFor(key: string): string {
  let hash = 0
  for (const ch of key) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0
  return TINTS[hash % TINTS.length]
}
