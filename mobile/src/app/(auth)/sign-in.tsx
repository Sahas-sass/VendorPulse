import { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Link } from 'expo-router';

import { AuthScaffold, Field, FormError } from '@/components/form';
import { Button } from '@/components/ui';
import { Colors } from '@/constants/theme';
import { useAuth } from '@/lib/auth';

export default function SignInScreen() {
  const { signIn } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    if (!email.trim() || !password) {
      setError('Enter your email and password.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await signIn(email.trim(), password);
    } catch (e: any) {
      setError(e?.message ?? 'Sign in failed');
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthScaffold title="Welcome back" subtitle="Sign in to see risk forecasts and authorize bridge capital.">
      <View style={styles.form}>
        <FormError message={error} />
        <Field
          label="Email"
          value={email}
          onChangeText={setEmail}
          placeholder="you@organization.org"
          autoCapitalize="none"
          autoComplete="email"
          keyboardType="email-address"
          textContentType="emailAddress"
          returnKeyType="next"
        />
        <Field
          label="Password"
          value={password}
          onChangeText={setPassword}
          placeholder="Your password"
          secure
          autoComplete="current-password"
          textContentType="password"
          returnKeyType="go"
          onSubmitEditing={submit}
        />
        <Button title={busy ? 'Signing in…' : 'Sign in'} disabled={busy} onPress={submit} />
        {busy && <Text style={styles.hint}>First sign-in of the day can take up to a minute while the server wakes up.</Text>}
      </View>

      <View style={styles.footer}>
        <Text style={styles.muted}>New to VendorPulse?</Text>
        <Link href="/sign-up" asChild>
          <Pressable hitSlop={8}>
            <Text style={styles.link}>Create an account</Text>
          </Pressable>
        </Link>
      </View>
    </AuthScaffold>
  );
}

const styles = StyleSheet.create({
  form: { gap: 16 },
  footer: { flexDirection: 'row', justifyContent: 'center', gap: 6 },
  muted: { color: Colors.light.textSecondary, fontSize: 14 },
  hint: { color: Colors.light.textSecondary, fontSize: 12, textAlign: 'center' },
  link: { color: Colors.light.accent, fontSize: 14, fontWeight: '700' },
});
