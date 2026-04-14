'use server';

import { revalidatePath } from 'next/cache';
import { cookies } from 'next/headers';
import { redirect } from 'next/navigation';

import { AuthResponse, mutateApi } from '../lib/api';

function asString(value: FormDataEntryValue | null): string {
  return typeof value === 'string' ? value.trim() : '';
}

function revalidateApp(): void {
  revalidatePath('/');
  revalidatePath('/dashboard');
  revalidatePath('/account');
}

function persistSession(auth: AuthResponse): void {
  cookies().set('vs_session_token', auth.session.session_token, {
    httpOnly: true,
    sameSite: 'lax',
    secure: process.env.NODE_ENV === 'production',
    path: '/',
    expires: new Date(auth.session.expires_at),
  });
}

export async function loginAction(formData: FormData): Promise<void> {
  const email = asString(formData.get('email'));
  const password = asString(formData.get('password'));
  if (!email || !password) {
    return;
  }
  const auth = await mutateApi<AuthResponse>('/api/v1/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
  if (!auth) {
    return;
  }
  persistSession(auth);
  revalidateApp();
  redirect('/dashboard');
}

export async function registerAction(formData: FormData): Promise<void> {
  const email = asString(formData.get('email'));
  const password = asString(formData.get('password'));
  const displayName = asString(formData.get('display_name'));
  if (!email || !password || !displayName) {
    return;
  }
  const auth = await mutateApi<AuthResponse>('/api/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, password, display_name: displayName }),
  });
  if (!auth) {
    return;
  }
  persistSession(auth);
  revalidateApp();
  redirect('/dashboard');
}

export async function logoutAction(): Promise<void> {
  await mutateApi('/api/v1/auth/logout', { method: 'POST' });
  cookies().delete('vs_session_token');
  revalidateApp();
  redirect('/');
}

export async function changePasswordAction(formData: FormData): Promise<void> {
  const currentPassword = asString(formData.get('current_password'));
  const newPassword = asString(formData.get('new_password'));
  if (!currentPassword || !newPassword) {
    return;
  }
  await mutateApi('/api/v1/auth/change-password', {
    method: 'POST',
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  });
  revalidatePath('/account');
}

export async function completeOnboardingAction(): Promise<void> {
  await mutateApi('/api/v1/auth/onboarding-complete', { method: 'POST' });
  revalidatePath('/dashboard');
}

export async function startCheckoutAction(formData: FormData): Promise<void> {
  const planCode = asString(formData.get('plan_code'));
  if (!planCode) {
    return;
  }
  const result = await mutateApi<{ checkout_url: string }>('/api/v1/billing/checkout', {
    method: 'POST',
    body: JSON.stringify({ plan_code: planCode }),
  });
  if (!result) {
    return;
  }
  redirect(result.checkout_url);
}