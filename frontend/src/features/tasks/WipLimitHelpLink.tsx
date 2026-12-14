import { Link } from 'react-router'

/** "How WIP limits work", to the Help page's section, after a refusal at someone's limit. */
export function WipLimitHelpLink() {
  return (
    <Link to="/help#wip-limits" className="underline underline-offset-2">
      How WIP limits work
    </Link>
  )
}
