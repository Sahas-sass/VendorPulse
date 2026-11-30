import { ActivityIndicator, RefreshControl, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { ModeBanner } from '@/components/mode-banner';
import { RiskMap } from '@/components/risk-map';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Button, Card, SectionLabel } from '@/components/ui';
import { ZoneRow } from '@/components/zone-row';
import { BottomTabInset, Spacing } from '@/constants/theme';
import { STATUS_META, lkr } from '@/lib/format';
import { useAuth } from '@/lib/auth';
import { useAppState } from '@/lib/store';

export default function ThreatsScreen() {
  const { data, loading, error, reload } = useAppState();
  const { user } = useAuth();
  const zones = data?.zones ?? [];
  const atRisk = zones.filter((z) => z.status !== 'MONITOR');
  const capital = atRisk.reduce((s, z) => s + z.capital_required_lkr, 0);
  const vendors = atRisk.reduce((s, z) => s + z.registered_vendors, 0);

  return (
    <ThemedView style={styles.flex}>
      <SafeAreaView style={styles.flex} edges={['top']}>
        <ScrollView
          contentContainerStyle={styles.content}
          refreshControl={<RefreshControl refreshing={loading && !!data} onRefresh={() => reload({ force: true })} />}>
          <View style={styles.header}>
            <ThemedText type="subtitle" style={styles.title}>
              VendorPulse
            </ThemedText>
            <ThemedText type="small" themeColor="textSecondary">
              Hi {user?.name.split(' ')[0]} · vendor cash-flow risk for the next 72h
            </ThemedText>
          </View>

          <ModeBanner />

          {!data && loading && (
            <View style={styles.waking}>
              <ActivityIndicator />
              <ThemedText type="small" themeColor="textSecondary" style={{ textAlign: 'center' }}>
                Loading forecasts… the first load after a quiet period can take up to a minute while the server wakes up.
              </ThemedText>
            </View>
          )}

          {!data && !loading && error && (
            <Card>
              <ThemedText type="smallBold">Could not load predictions</ThemedText>
              <ThemedText type="small" themeColor="textSecondary">
                {error}
              </ThemedText>
              <Button title="Try again" onPress={() => reload()} />
            </Card>
          )}

          {data && (
            <>
              <RiskMap zones={zones} />

              <View style={styles.stats}>
                {(['CRITICAL', 'HIGH_RISK', 'MONITOR'] as const).map((s) => (
                  <Card key={s} style={styles.stat}>
                    <ThemedText style={[styles.statNum, { color: STATUS_META[s].color }]}>
                      {zones.filter((z) => z.status === s).length}
                    </ThemedText>
                    <ThemedText type="small" themeColor="textSecondary">
                      {STATUS_META[s].label}
                    </ThemedText>
                  </Card>
                ))}
              </View>

              {atRisk.length > 0 && (
                <Card>
                  <ThemedText type="smallBold">
                    {vendors} vendors in {atRisk.length} zone{atRisk.length > 1 ? 's' : ''} need bridge capital
                  </ThemedText>
                  <ThemedText type="small" themeColor="textSecondary">
                    Recommended total: {lkr(capital)}
                  </ThemedText>
                </Card>
              )}

              <SectionLabel>Priority zones</SectionLabel>
              <View style={styles.list}>
                {zones.map((z) => (
                  <ZoneRow key={z.zone_id} zone={z} />
                ))}
              </View>
            </>
          )}
        </ScrollView>
      </SafeAreaView>
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  content: { padding: Spacing.three, gap: Spacing.three, paddingBottom: BottomTabInset + Spacing.four },
  header: { gap: 2 },
  title: { fontSize: 30, lineHeight: 36 },
  stats: { flexDirection: 'row', gap: Spacing.two },
  stat: { flex: 1, alignItems: 'center', paddingVertical: 12, gap: 0 },
  statNum: { fontSize: 26, fontWeight: '800', lineHeight: 30 },
  list: { gap: Spacing.two },
  waking: { alignItems: 'center', gap: 12, marginTop: 40, paddingHorizontal: 24 },
});
