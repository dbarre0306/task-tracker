/** Up to two initials from a name: "Ada Lovelace" is AL, "Bob" is B. */
export function initials(name: string): string {
  const words = name.trim().split(/\s+/).filter(Boolean)
  const picked = words.length > 1 ? [words[0], words[words.length - 1]] : words
  return picked.map((w) => w[0].toUpperCase()).join('') || '?'
}
