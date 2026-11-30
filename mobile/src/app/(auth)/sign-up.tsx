import { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';

import { AuthScaffold, Field, FormError } from '@/components/form';
import { Button } from '@/components/ui';
import { Colors } from '@/constants/theme';
import { useAuth } from '@/lib/auth';

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export default function SignUpScreen() {
  const { signUp } = useAuth();
  const [form, setForm] = useState({ name: '', organization: '', email: '', password: '', confirm: '' });
  const [errors, setErrors] = useState<Partial<Record<keyof typeof form, string>>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const set = (k: keyof typeof form) => (v: string) => setForm((f) => ({ ...f, [k]: v }));

  function validate() {
    const e: typeof errors = {};
    if (form.name.trim().length < 2) e.name = 'Enter your full name';
    if (!EMAIL_RE.test(form.email.trim())) e.email = 'Enter a valid email address';
    if (form.password.length < 8) e.password = 'Use at least 8 characters';
    if (form.confirm !== form.password) e.confirm = 'Passwords do not match';
    setErrors(e);
    return Object.keys(e).length === 0;
  }

  async function submit() {
    if (!validate()) return;
    setBusy(true);
    setError(null);
    try {
      await signUp({
        name: form.name.trim(),
        email: form.email.trim(),
        password: form.password,
        organization: form.organization.trim() || undefined,
      });
    } catch (e: any) {
      setError(e?.message ?? 'Could not create the account');
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthScaffold title="Create account" subtitle="Your name is recorded on every bridge-capital decision you make.">
      <View style={styles.form}>
        <FormError message={error} />
        <Field label="Full name" value={form.name} onChangeText={set('name')} placeholder="e.g. Nimali Perera" autoComplete="name" error={errors.name} />
        <Field
          label="Organization (optional)"
          value={form.organization}
          onChangeText={set('organization')}
          placeholder="e.g. Colombo Micro-Finance NGO"
        />
        <Field
          label="Email"
          value={form.email}
          onChangeText={set('email')}
          placeholder="you@organization.org"
          autoCapitalize="none"
          autoComplete="email"
          keyboardType="email-address"
          error={errors.email}
        />
        <Field label="Password" value={form.password} onChangeText={set('password')} placeholder="At least 8 characters" secure autoComplete="new-password" error={errors.password} />
        <Field label="Confirm password" value={form.confirm} onChangeText={set('confirm')} placeholder="Repeat password" secure autoComplete="new-password" error={errors.confirm} onSubmitEditing={submit} />
        <Button title={busy ? 'Creating account…' : 'Create account'} disabled={busy} onPress={submit} />
      </View>

      <View style={styles.footer}>
        <Text style={styles.muted}>Already have an account?</Text>
        <Pressable hitSlop={8} onPress={() => (router.canGoBack() ? router.back() : router.replace('/sign-in'))}>
          <Text style={styles.link}>Sign in</Text>
        </Pressable>
      </View>
    </AuthScaffold>
  );
}

const styles = StyleSheet.create({
  form: { gap: 14 },
  footer: { flexDirection: 'row', justifyContent: 'center', gap: 6 },
  muted: { color: Colors.light.textSecondary, fontSize: 14 },
  link: { color: Colors.light.accent, fontSize: 14, fontWeight: '700' },
});
