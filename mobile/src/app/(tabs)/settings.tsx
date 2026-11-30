import { useEffect, useState } from 'react';
import { Alert, Platform, Pressable, ScrollView, StyleSheet, View } from 'react-native';
import Constants from 'expo-constants';
import { SafeAreaView } from 'react-native-safe-area-context';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Button, Card, SectionLabel } from '@/components/ui';
import { BottomTabInset, Spacing } from '@/constants/theme';
import { useTheme } from '@/hooks/use-theme';
import { API_BASE, api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useAppState } from '@/lib/store';
import type { Benchmark } from '@/lib/types';

export default function SettingsScreen() {
  const theme = useTheme();
  const { user, signOut } = useAuth();
  const { settings, setScenario, scenarios, data, reload, loading } = useAppState();
  const [bench, setBench] = useState<Benchmark[] | null>(null);

  useEffect(() => {
    api.benchmarks().then(setBench).catch(() => setBench(null));
  }, []);

  function confirmSignOut() {
    if (Platform.OS === 'web') {
      if (window.confirm('Sign out of VendorPulse?')) signOut();
      return;
    }
    Alert.alert('Sign out?', 'You will need your password to sign in again.', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Sign out', style: 'destructive', onPress: signOut },
    ]);
  }

  const options = [{ id: null as string | null, title: 'Live data', description: 'Real weather forecast and news feeds' }, ...scenarios];
  const initials = (user?.name ?? '?')
    .split(/\s+/)
    .map((p) => p[0])
    .slice(0, 2)
    .join('')
    .toUpperCase();

  return (
    <ThemedView style={styles.flex}>
      <SafeAreaView style={styles.flex} edges={['top']}>
        <ScrollView contentContainerStyle={styles.content}>
          <ThemedText type="subtitle" style={styles.title}>
            Settings
          </ThemedText>

          <SectionLabel>Account</SectionLabel>
          <Card>
            <View style={styles.account}>
              <View style={[styles.avatar, { backgroundColor: theme.accent }]}>
                <ThemedText style={styles.avatarText}>{initials}</ThemedText>
              </View>
              <View style={{ flex: 1 }}>
                <ThemedText type="smallBold" style={{ fontSize: 16 }}>
                  {user?.name}
                </ThemedText>
                <ThemedText type="small" themeColor="textSecondary">
                  {user?.email}
                </ThemedText>
                {user?.organization ? (
                  <ThemedText type="small" themeColor="textSecondary">
                    {user.organization}
                  </ThemedText>
                ) : null}
              </View>
            </View>
            <Button title="Sign out" variant="ghost" onPress={confirmSignOut} />
          </Card>

          <SectionLabel>Data source</SectionLabel>
          <Card style={{ gap: 0, padding: 0 }}>
            {options.map((o, i) => {
              const active = settings.scenario === o.id;
              return (
                <Pressable
                  key={o.id ?? 'live'}
                  onPress={() => setScenario(o.id)}
                  accessibilityRole="radio"
                  accessibilityState={{ selected: active }}
                  style={[styles.option, i > 0 && { borderTopWidth: StyleSheet.hairlineWidth, borderColor: theme.border }]}>
                  <View style={[styles.radio, { borderColor: active ? theme.accent : theme.border }]}>
                    {active && <View style={[styles.radioDot, { backgroundColor: theme.accent }]} />}
                  </View>
                  <View style={{ flex: 1 }}>
                    <ThemedText type="smallBold">{o.title}</ThemedText>
                    <ThemedText type="small" themeColor="textSecondary">
                      {o.description}
                    </ThemedText>
                  </View>
                </Pressable>
              );
            })}
          </Card>
          <ThemedText type="small" themeColor="textSecondary">
            Scenarios replace live inputs with a scripted situation for training and demos. The model and workflow are identical, and every screen is labelled SCENARIO.
          </ThemedText>

          <SectionLabel>How it works</SectionLabel>
          <Card>
            {[
              ['1', 'Collect', 'Weather forecast for Colombo and local news (Ada Derana) every few minutes.'],
              ['2', 'Understand', 'News is scanned for floods, strikes and road closures in each market zone.'],
              ['3', 'Predict', 'A trained model estimates the chance that foot traffic falls 50%+ on each of the next 3 days.'],
              ['4', 'Act', 'Coordinators authorize zero-interest bridge capital before the disruption, and track delivery.'],
            ].map(([n, h, b]) => (
              <View key={n} style={styles.step}>
                <View style={[styles.stepNum, { backgroundColor: theme.backgroundSelected }]}>
                  <ThemedText type="smallBold">{n}</ThemedText>
                </View>
                <View style={{ flex: 1 }}>
                  <ThemedText type="smallBold">{h}</ThemedText>
                  <ThemedText type="small" themeColor="textSecondary">
                    {b}
                  </ThemedText>
                </View>
              </View>
            ))}
          </Card>

          <SectionLabel>Model benchmarks (held-out 120 days)</SectionLabel>
          <Card>
            {!bench && <ThemedText type="small" themeColor="textSecondary">Unavailable</ThemedText>}
            {bench?.map((b) => (
              <View key={b.model_name} style={styles.benchRow}>
                <ThemedText type="small" style={{ flex: 1 }} numberOfLines={2}>
                  {b.model_name}
                </ThemedText>
                <ThemedText type="smallBold" style={styles.benchNum}>
                  F1 {b.f1_score.toFixed(2)}
                </ThemedText>
                <ThemedText type="small" themeColor="textSecondary" style={styles.benchNum}>
                  FPR {(b.false_positive_rate * 100).toFixed(1)}%
                </ThemedText>
              </View>
            ))}
            <ThemedText type="small" themeColor="textSecondary" style={{ fontSize: 11 }}>
              Trained and tested on a calibrated synthetic Colombo dataset; foot-traffic labels are simulated.
            </ThemedText>
          </Card>

          <SectionLabel>Server</SectionLabel>
          <Card>
            <ThemedText type="small">{API_BASE}</ThemedText>
            {data && (
              <ThemedText type="small" themeColor="textSecondary">
                {Object.entries(data.sources)
                  .map(([k, v]) => `${k}: ${v}`)
                  .join('\n')}
              </ThemedText>
            )}
            <Button title={loading ? 'Refreshing…' : 'Re-ingest data now'} variant="ghost" disabled={loading} onPress={() => reload({ force: true })} />
          </Card>

          <ThemedText type="small" themeColor="textSecondary" style={styles.version}>
            VendorPulse {Constants.expoConfig?.version ?? ''} · Team Nexio · ModelX 2.0
          </ThemedText>
        </ScrollView>
      </SafeAreaView>
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  content: { padding: Spacing.three, gap: Spacing.two, paddingBottom: BottomTabInset + Spacing.four },
  title: { fontSize: 30, lineHeight: 36 },
  account: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  avatar: { width: 48, height: 48, borderRadius: 24, alignItems: 'center', justifyContent: 'center' },
  avatarText: { color: '#FFFFFF', fontWeight: '800', fontSize: 18 },
  option: { flexDirection: 'row', gap: 12, alignItems: 'center', padding: Spacing.three },
  radio: { width: 22, height: 22, borderRadius: 11, borderWidth: 2, alignItems: 'center', justifyContent: 'center' },
  radioDot: { width: 10, height: 10, borderRadius: 5 },
  step: { flexDirection: 'row', gap: 12, alignItems: 'flex-start' },
  stepNum: { width: 28, height: 28, borderRadius: 14, alignItems: 'center', justifyContent: 'center' },
  benchRow: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  benchNum: { width: 70, textAlign: 'right' },
  version: { textAlign: 'center', marginTop: Spacing.three, fontSize: 12 },
});
