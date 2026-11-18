import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, Navigate, useNavigate } from 'react-router'
import { useAuthRegisterMutation } from '@/api/enhanced'
import { useAppSelector } from '@/app/store'
import { FormField } from '@/components/forms/FormField'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { selectAuthStatus } from '@/auth/authSlice'
import { apiError } from '@/api/errors'
import { registerSchema, type RegisterValues } from './schemas'

export function RegisterPage() {
  const status = useAppSelector(selectAuthStatus)
  const navigate = useNavigate()
  const [registerUser, { isLoading }] = useAuthRegisterMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) })

  if (status === 'authenticated') return <Navigate to="/" replace />

  const onSubmit = async (values: RegisterValues) => {
    setFormError(null)
    try {
      await registerUser({ authRegisterRequest: values }).unwrap()
      void navigate('/login')
    } catch (err) {
      const { status: httpStatus, code } = apiError(err)
      if (code === 'email_taken') {
        setError('email', { message: 'Email already registered' })
      } else if (httpStatus === 429 || code === 'ratelimited') {
        setFormError('Too many attempts. Try again in a minute.')
      } else {
        setFormError('Something went wrong. Please try again.')
      }
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-6">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>Create an account</CardTitle>
          <CardDescription>Start tracking your tasks.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-4">
            {formError && (
              <p role="alert" className="text-sm text-destructive">
                {formError}
              </p>
            )}
            <FormField
              id="full_name"
              label="Full name"
              autoComplete="name"
              error={errors.full_name?.message}
              {...register('full_name')}
            />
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
              autoComplete="new-password"
              error={errors.password?.message}
              {...register('password')}
            />
            <Button type="submit" disabled={isLoading}>
              {isLoading ? 'Creating account…' : 'Register'}
            </Button>
            <p className="text-sm text-muted-foreground">
              Already registered?{' '}
              <Link to="/login" className="underline">
                Log in
              </Link>
            </p>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
