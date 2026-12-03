import { createBrowserRouter, Navigate, type RouteObject } from 'react-router'
import { AppShell } from '@/components/layout/AppShell'
import { ErrorBoundary } from '@/components/layout/ErrorBoundary'
import { LoginPage } from '@/features/login/LoginPage'
import { RegisterPage } from '@/features/register/RegisterPage'
import { RequireAuth } from '@/auth/RequireAuth'
import { HomePage } from '@/features/home/HomePage'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { OrgPage } from '@/features/orgs/OrgPage'
import { MembersPage } from '@/features/members/MembersPage'
import { ProjectsPage } from '@/features/projects/ProjectsPage'
import { TaskSheet } from '@/features/tasks/TaskSheet'
import { TasksPage } from '@/features/tasks/TasksPage'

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
      { path: 'orgs/:orgSlug', element: <OrgPage /> },
      { path: 'orgs/:orgSlug/members', element: <MembersPage /> },
      { path: 'orgs/:orgSlug/projects', element: <ProjectsPage /> },
      // A project is its task list; the project's own address goes there.
      {
        path: 'orgs/:orgSlug/projects/:projectKey',
        element: <Navigate to="tasks" replace />,
      },
      {
        path: 'orgs/:orgSlug/projects/:projectKey/tasks',
        element: <TasksPage />,
        children: [{ path: ':taskKey', element: <TaskSheet /> }],
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]

export const createRouter = () => createBrowserRouter(routes)
