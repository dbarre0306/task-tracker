import { createBrowserRouter, Navigate, type RouteObject } from 'react-router'
import { AppShell } from '@/components/layout/AppShell'
import { ErrorBoundary } from '@/components/layout/ErrorBoundary'
import { LoginPage } from '@/features/login/LoginPage'
import { RegisterPage } from '@/features/register/RegisterPage'
import { RequireAuth } from '@/auth/RequireAuth'
import { HelpPage } from '@/features/help/HelpPage'
import { HomePage } from '@/features/home/HomePage'
import { NotFoundPage } from '@/features/home/NotFoundPage'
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
      {
        // The dashboard; a task opened from it is a sheet over it, at its own address.
        element: <HomePage />,
        children: [
          { index: true },
          { path: 'tasks/:taskTeamSlug/:taskKey', element: <TaskSheet /> },
        ],
      },
      { path: 'people', element: <PeoplePage /> },
      { path: 'help', element: <HelpPage /> },
      // A team has no page of its own (the dashboard covers them all): open its projects.
      { path: 'teams/:teamSlug', element: <Navigate to="projects" replace /> },
      { path: 'teams/:teamSlug/members', element: <MembersPage /> },
      { path: 'teams/:teamSlug/projects', element: <ProjectsPage /> },
      { path: 'teams/:teamSlug/tags', element: <TagsPage /> },
      { path: 'teams/:teamSlug/audit-log', element: <AuditLogPage /> },
      {
        path: 'teams/:teamSlug/webhooks',
        element: <WebhooksPage />,
        children: [{ path: ':webhookId', element: <DeliveryLogSheet /> }],
      },
      // A project is its tasks; its own address opens the view (list or board) last used.
      { path: 'teams/:teamSlug/projects/:projectKey', element: <ProjectHome /> },
      {
        path: 'teams/:teamSlug/projects/:projectKey/tasks',
        element: <TasksPage />,
        children: [{ path: ':taskKey', element: <TaskSheet /> }],
      },
      {
        path: 'teams/:teamSlug/projects/:projectKey/board',
        element: <BoardPage />,
        children: [{ path: ':taskKey', element: <TaskSheet /> }],
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]

export const createRouter = () => createBrowserRouter(routes)
