import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'
import { useAuthLoginMutation } from '@/api/enhanced'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { selectAuthStatus, setSession } from '@/features/auth/authSlice'
import { apiError } from '@/api/errors'
import { loginSchema, type LoginValues } from './schemas'

export function LoginPage() {
  const status = useAppSelector(selectAuthStatus)
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const location = useLocation()
  const [login, { isLoading }] = useAuthLoginMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) })

  // Same target for the post-login navigate and the already-authenticated redirect, so the
  // redirect triggered by setSession can't win the race and drop `from`.
  const from = (
    location.state as {
      from?: { pathname: string; search?: string; hash?: string } | string
    } | null
  )?.from
  const target =
    (typeof from === 'string'
      ? from
      : from
        ? `${from.pathname}${from.search ?? ''}${from.hash ?? ''}`
        : undefined) ?? '/'

  if (status === 'authenticated') return <Navigate to={target} replace />

  const onSubmit = async (values: LoginValues) => {
    setFormError(null)
    try {
      const res = await login({ authLoginRequest: values }).unwrap()
      dispatch(setSession({ accessToken: res.access_token, user: res.user }))
      void navigate(target, { replace: true })
    } catch (err) {
      const { status: httpStatus, code } = apiError(err)
      if (httpStatus === 429 || code === 'ratelimited') {
        setFormError('Too many attempts. Try again in a minute.')
      } else if (code === 'invalid_credentials') {
        setFormError('Invalid email or password.')
      } else {
        setFormError('Something went wrong. Please try again.')
      }
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-6">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>Log in</CardTitle>
          <CardDescription>Welcome back to Task Tracker.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-4">
            {formError && (
              <p role="alert" className="text-sm text-destructive">
                {formError}
              </p>
            )}
            <div className="flex flex-col gap-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                autoComplete="email"
                aria-invalid={!!errors.email}
                aria-describedby={errors.email ? 'email-error' : undefined}
                {...register('email')}
              />
              {errors.email && (
                <p id="email-error" role="alert" className="text-sm text-destructive">
                  {errors.email.message}
                </p>
              )}
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                autoComplete="current-password"
                aria-invalid={!!errors.password}
                aria-describedby={errors.password ? 'password-error' : undefined}
                {...register('password')}
              />
              {errors.password && (
                <p id="password-error" role="alert" className="text-sm text-destructive">
                  {errors.password.message}
                </p>
              )}
            </div>
            <Button type="submit" disabled={isLoading}>
              {isLoading ? 'Logging in…' : 'Log in'}
            </Button>
            <p className="text-sm text-muted-foreground">
              No account?{' '}
              <Link to="/register" className="underline">
                Register
              </Link>
            </p>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
