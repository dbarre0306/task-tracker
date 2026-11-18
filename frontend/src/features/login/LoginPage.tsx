import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'
import { useAuthLoginMutation } from '@/api/enhanced'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { FormField } from '@/components/forms/FormField'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { selectAuthStatus, setSession } from '@/auth/authSlice'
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
            <FormField
              id="email"
              label="Email"
              type="email"
              autoComplete="email"
              error={errors.email?.message}
              {...register('email')}
            />
            <FormField
              id="password"
              label="Password"
              type="password"
              autoComplete="current-password"
              error={errors.password?.message}
              {...register('password')}
            />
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
