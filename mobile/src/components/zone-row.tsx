import { Pressable, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';

import { ThemedText } from '@/components/themed-text';
import { StatusPill } from '@/components/ui';
import { useTheme } from '@/hooks/use-theme';
import { STATUS_META, lkr, weekday } from '@/lib/format';
import type { ZonePrediction } from '@/lib/types';

export function ZoneRow({ zone }: { zone: ZonePrediction }) {
  const theme = useTheme();
  const meta = STATUS_META[zone.status];
  const head = zone.horizons.find((h) => h.impact_at === zone.collapse_expected_at);

  return (
    <Pressable
      onPress={() => router.push({ pathname: '/zone/[id]', params: { id: zone.zone_id } })}
      style={({ pressed }) => [
        styles.row,
        { backgroundColor: theme.backgroundElement, borderColor: theme.border, opacity: pressed ? 0.85 : 1 },
      ]}>
      <View style={[styles.bar, { backgroundColor: meta.color }]} />
      <View style={styles.body}>
        <View style={styles.top}>
          <ThemedText type="smallBold" style={styles.name} numberOfLines={1}>
            {zone.name}
          </ThemedText>
          <ThemedText style={[styles.prob, { color: meta.color }]}>{zone.collapse_probability.toFixed(0)}%</ThemedText>
        </View>
        <View style={styles.top}>
          <StatusPill status={zone.status} />
          <ThemedText type="small" themeColor="textSecondary">
            {zone.block_code} · {head ? weekday(head.date) : `T-${zone.time_to_collapse_hours}h`}
            {zone.capital_required_lkr > 0 ? ` · ${lkr(zone.capital_required_lkr)}` : ''}
          </ThemedText>
        </View>
        {zone.risk_drivers[0]?.factor !== 'none' && (
          <ThemedText type="small" themeColor="textSecondary" numberOfLines={1}>
            {zone.risk_drivers[0]?.title}
          </ThemedText>
        )}
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', borderRadius: 16, borderWidth: StyleSheet.hairlineWidth, overflow: 'hidden' },
  bar: { width: 5 },
  body: { flex: 1, padding: 14, gap: 6 },
  top: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 8 },
  name: { flex: 1, fontSize: 16 },
  prob: { fontSize: 22, fontWeight: '800', lineHeight: 26 },
});
