import { useState } from 'react';
import { Alert, KeyboardAvoidingView, Linking, Platform, Pressable, ScrollView, StyleSheet, TextInput, View } from 'react-native';
import { Stack, useLocalSearchParams } from 'expo-router';

import { RiskMap } from '@/components/risk-map';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Button, Card, SectionLabel, StatusPill } from '@/components/ui';
import { Spacing } from '@/constants/theme';
import { useTheme } from '@/hooks/use-theme';
import { api } from '@/lib/api';
import { STATUS_META, countdown, lkr, weekday } from '@/lib/format';
import { useAppState } from '@/lib/store';
import type { Dispatch } from '@/lib/types';

export default function ZoneDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { data, fromCache } = useAppState();
  const theme = useTheme();
  const zone = data?.zones.find((z) => z.zone_id === id);

  const [amount, setAmount] = useState(zone ? String(Math.round(zone.capital_required_lkr)) : '');
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<Dispatch | null>(null);

  if (!zone) {
    return (
      <ThemedView style={[styles.flex, styles.center]}>
        <ThemedText>Zone not found.</ThemedText>
      </ThemedView>
    );
  }

  const meta = STATUS_META[zone.status];
  const capital = Number(amount.replace(/[^\d.]/g, '')) || 0;
  const maxImpact = Math.max(1, ...zone.risk_drivers.map((d) => d.impact_pts));

  function confirmAuthorize() {
    if (capital <= 0) {
      Alert.alert('Enter an amount', 'Bridge capital must be greater than zero.');
      return;
    }
    const msg = `Authorize ${lkr(capital)} zero-interest bridge capital for ${zone!.registered_vendors} vendors in ${zone!.name}?` +
      (data?.mode === 'scenario' ? '\n\nThis is a SCENARIO and will be logged as a simulated dispatch.' : '');
    if (Platform.OS === 'web') {
      // Alert with buttons is not supported on web
      if (window.confirm(msg)) authorize();
      return;
    }
    Alert.alert('Confirm authorization', msg, [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Authorize', style: 'destructive', onPress: authorize },
    ]);
  }

  async function authorize() {
    setSubmitting(true);
    try {
      const res = await api.authorize({
        zone_id: zone!.zone_id,
        capital_authorized_lkr: capital,
        scenario: data?.mode === 'scenario' ? data.scenario?.id : null,
        notes: `Authorized from mobile at ${zone!.collapse_probability}% collapse risk`,
      });
      setResult(res);
    } catch (e: any) {
      Alert.alert('Authorization failed', e?.message ?? 'Unknown error');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <ThemedView style={styles.flex}>
      <Stack.Screen options={{ title: zone.block_code }} />
      <KeyboardAvoidingView style={styles.flex} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
          <View style={{ gap: 6 }}>
            <ThemedText type="subtitle" style={styles.title}>
              {zone.name}
            </ThemedText>
            <ThemedText type="small" themeColor="textSecondary">
              {zone.district} · {zone.registered_vendors} registered vendors
            </ThemedText>
          </View>

          <Card style={{ borderColor: meta.color, backgroundColor: meta.bg }}>
            <View style={styles.rowBetween}>
              <StatusPill status={zone.status} />
              <ThemedText type="small" themeColor="textSecondary">
                certainty {(zone.confidence_score * 100).toFixed(0)}%
              </ThemedText>
            </View>
            <View style={styles.rowBetween}>
              <View style={styles.heroCol}>
                <ThemedText style={[styles.big, { color: meta.color }]}>{zone.collapse_probability.toFixed(0)}%</ThemedText>
                <ThemedText type="small" themeColor="textSecondary">
                  chance of cash-flow collapse
                </ThemedText>
              </View>
              <View style={[styles.heroCol, styles.heroRight]}>
                <ThemedText style={styles.mid}>{countdown(zone.collapse_expected_at)}</ThemedText>
                <ThemedText type="small" themeColor="textSecondary" style={styles.alignRight}>
                  until {weekday(zone.collapse_expected_at.slice(0, 10))} market open
                </ThemedText>
              </View>
            </View>
            <ThemedText type="small" themeColor="textSecondary">
              Expected foot-traffic drop: {(zone.p50_risk * 100).toFixed(0)}% (median), up to {(zone.p90_risk * 100).toFixed(0)}% (P90)
            </ThemedText>
          </Card>

          <SectionLabel>Next 3 trading days</SectionLabel>
          <View style={styles.horizons}>
            {zone.horizons.map((h) => {
              const hm = STATUS_META[h.status];
              return (
                <Card key={h.date} style={styles.horizon}>
                  <ThemedText type="small" themeColor="textSecondary">
                    {weekday(h.date)}
                  </ThemedText>
                  <View style={[styles.barTrack, { backgroundColor: theme.backgroundSelected }]}>
                    <View style={[styles.barFill, { height: `${Math.max(3, h.collapse_probability)}%`, backgroundColor: hm.color }]} />
                  </View>
                  <ThemedText type="smallBold" style={{ color: hm.color }}>
                    {h.collapse_probability.toFixed(0)}%
                  </ThemedText>
                  <ThemedText type="small" themeColor="textSecondary">
                    {h.rain_mm.toFixed(0)} mm
                  </ThemedText>
                </Card>
              );
            })}
          </View>

          <SectionLabel>Why the model thinks so</SectionLabel>
          <Card>
            {zone.risk_drivers.map((d) => (
              <View key={d.id} style={styles.driver}>
                <ThemedText type="smallBold">{d.title}</ThemedText>
                <ThemedText type="small" themeColor="textSecondary">
                  {d.subtext}
                </ThemedText>
                {d.impact_pts > 0 && (
                  <View style={[styles.impactTrack, { backgroundColor: theme.backgroundSelected }]}>
                    <View style={[styles.impactFill, { width: `${(d.impact_pts / maxImpact) * 100}%`, backgroundColor: meta.color }]} />
                  </View>
                )}
              </View>
            ))}
            <ThemedText type="small" themeColor="textSecondary" style={{ fontSize: 11 }}>
              Points = how much the risk would fall if that signal were normal.
            </ThemedText>
          </Card>

          {zone.evidence.length > 0 && (
            <>
              <SectionLabel>Evidence</SectionLabel>
              <Card>
                {zone.evidence.map((e, i) => (
                  <Pressable key={i} disabled={!e.url} onPress={() => Linking.openURL(e.url)}>
                    <ThemedText type="small">{e.headline}</ThemedText>
                    <ThemedText type="small" themeColor="textSecondary" style={{ fontSize: 11 }}>
                      {e.source}
                      {e.url ? ' · open' : ''}
                    </ThemedText>
                  </Pressable>
                ))}
              </Card>
            </>
          )}

          <SectionLabel>Bridge capital</SectionLabel>
          <RiskMap zones={data!.zones} focusId={zone.zone_id} height={160} />
          {result ? (
            <Card style={{ borderColor: '#059669' }}>
              <ThemedText type="smallBold" style={{ color: '#059669' }}>
                ✓ {result.status} · {result.id}
              </ThemedText>
              <ThemedText type="small">{result.message}</ThemedText>
              <ThemedText type="small" themeColor="textSecondary">
                Track it in the Dispatches tab.
              </ThemedText>
            </Card>
          ) : (
            <Card>
              <ThemedText type="small" themeColor="textSecondary">
                {zone.capital_required_lkr > 0
                  ? `Recommended: ${lkr(zone.bridge_per_vendor_lkr)} per vendor × ${zone.registered_vendors} vendors (2 days of expected lost turnover)`
                  : 'No bridge capital recommended for this zone right now. You can still enter an amount.'}
              </ThemedText>
              <View style={[styles.inputRow, { borderColor: theme.border }]}>
                <ThemedText type="smallBold">Rs</ThemedText>
                <TextInput
                  value={amount}
                  onChangeText={setAmount}
                  keyboardType="number-pad"
                  style={[styles.input, { color: theme.text }]}
                  placeholder="0"
                  placeholderTextColor={theme.textSecondary}
                />
              </View>
              <Button
                title={submitting ? 'Authorizing…' : `Authorize ${lkr(capital)}`}
                variant={zone.status === 'CRITICAL' ? 'danger' : 'primary'}
                disabled={submitting || fromCache}
                onPress={confirmAuthorize}
              />
              {fromCache && (
                <ThemedText type="small" themeColor="textSecondary">
                  You are offline. Reconnect to authorize.
                </ThemedText>
              )}
            </Card>
          )}
        </ScrollView>
      </KeyboardAvoidingView>
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  center: { alignItems: 'center', justifyContent: 'center' },
  content: { padding: Spacing.three, gap: Spacing.two, paddingBottom: Spacing.six },
  title: { fontSize: 26, lineHeight: 32 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  big: { fontSize: 44, fontWeight: '800', lineHeight: 50 },
  mid: { fontSize: 24, fontWeight: '800', lineHeight: 30 },
  // Both columns share the row and wrap, so long dates never push the countdown off-screen
  heroCol: { flex: 1, flexShrink: 1 },
  heroRight: { alignItems: 'flex-end', marginLeft: 12 },
  alignRight: { textAlign: 'right' },
  horizons: { flexDirection: 'row', gap: Spacing.two },
  horizon: { flex: 1, alignItems: 'center', gap: 4 },
  barTrack: { width: 18, height: 70, borderRadius: 9, justifyContent: 'flex-end', overflow: 'hidden' },
  barFill: { width: '100%', borderRadius: 9 },
  driver: { gap: 3, paddingBottom: 6 },
  impactTrack: { height: 6, borderRadius: 3, overflow: 'hidden', marginTop: 2 },
  impactFill: { height: '100%', borderRadius: 3 },
  inputRow: { flexDirection: 'row', alignItems: 'center', gap: 8, borderWidth: 1, borderRadius: 12, paddingHorizontal: 12 },
  input: { flex: 1, fontSize: 20, fontWeight: '700', paddingVertical: 10 },
});
