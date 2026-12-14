import { createBrowserRouter, type RouteObject } from 'react-router'
import { AppShell } from '@/components/layout/AppShell'
import { ErrorBoundary } from '@/components/layout/ErrorBoundary'
import { LoginPage } from '@/features/login/LoginPage'
import { RegisterPage } from '@/features/register/RegisterPage'
import { RequireAuth } from '@/auth/RequireAuth'
import { HomePage } from '@/features/home/HomePage'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { OrgPage } from '@/features/orgs/OrgPage'
import { AuditLogPage } from '@/features/audit/AuditLogPage'
import { MembersPage } from '@/features/members/MembersPage'
import { PeoplePage } from '@/features/people/PeoplePage'
import { ProjectsPage } from '@/features/projects/ProjectsPage'
import { TagsPage } from '@/features/tags/TagsPage'
import { TaskSheet } from '@/features/tasks/TaskSheet'
import { TasksPage } from '@/features/tasks/TasksPage'
import { ProjectHome } from '@/features/tasks/TaskViewToggle'
import { BoardPage } from '@/features/board/BoardPage'
import { DeliveryLogSheet } from '@/features/webhooks/DeliveryLogSheet'
import { WebhooksPage } from '@/features/webhooks/WebhooksPage'

export const routes: RouteObject[] = [
  { path: '/login', element: <LoginPage /> },
  { path: '/register', element: <RegisterPage /> },
  {
    path: '/',
    element: (
      <RequireAuth>
        <AppShell />
      </RequireAuth>
    ),
    errorElement: <ErrorBoundary />,
    children: [
      { index: true, element: <HomePage /> },
      { path: 'people', element: <PeoplePage /> },
      { path: 'orgs/:orgSlug', element: <OrgPage /> },
      { path: 'orgs/:orgSlug/members', element: <MembersPage /> },
      { path: 'orgs/:orgSlug/projects', element: <ProjectsPage /> },
      { path: 'orgs/:orgSlug/tags', element: <TagsPage /> },
      { path: 'orgs/:orgSlug/audit-log', element: <AuditLogPage /> },
      {
        path: 'orgs/:orgSlug/webhooks',
        element: <WebhooksPage />,
        children: [{ path: ':webhookId', element: <DeliveryLogSheet /> }],
      },
      // A project is its tasks; its own address opens the view (list or board) last used.
      { path: 'orgs/:orgSlug/projects/:projectKey', element: <ProjectHome /> },
      {
        path: 'orgs/:orgSlug/projects/:projectKey/tasks',
        element: <TasksPage />,
        children: [{ path: ':taskKey', element: <TaskSheet /> }],
      },
      {
        path: 'orgs/:orgSlug/projects/:projectKey/board',
        element: <BoardPage />,
        children: [{ path: ':taskKey', element: <TaskSheet /> }],
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]

export const createRouter = () => createBrowserRouter(routes)
