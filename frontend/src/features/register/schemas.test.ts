import { describe, expect, it } from 'vitest'
import { previewEmail } from './schemas'

describe('previewEmail', () => {
  it.each([
    ['Dana Barre', 'Blue Harbor', 'dbarre@blueharbor.test'],
    ['  Inès   Moreau ', 'Café Noir', 'imoreau@cafenoir.test'],
    ['Cher', 'Blue Harbor', 'cher@blueharbor.test'],
  ])('%s in %s signs in as %s', (name, workspace, email) => {
    expect(previewEmail(name, workspace)).toBe(email)
  })

  it('waits for a usable name and workspace', () => {
    expect(previewEmail('', 'Blue Harbor')).toBeNull()
    expect(previewEmail('Dana Barre', 'a-b')).toBeNull()
  })
})
