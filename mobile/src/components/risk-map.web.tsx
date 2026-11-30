import { StyleSheet, View } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { useTheme } from '@/hooks/use-theme';
import { STATUS_META } from '@/lib/format';
import type { ZonePrediction } from '@/lib/types';

/** react-native-webview has no web support; show a simple positioned plot instead. */
export function RiskMap({ zones, height = 260, focusId }: { zones: ZonePrediction[]; height?: number; focusId?: string }) {
  const theme = useTheme();
  const lats = zones.map((z) => z.lat);
  const lons = zones.map((z) => z.lon);
  const [minLat, maxLat, minLon, maxLon] = [Math.min(...lats), Math.max(...lats), Math.min(...lons), Math.max(...lons)];

  return (
    <View style={[styles.wrap, { height, backgroundColor: theme.backgroundElement, borderColor: theme.border }]}>
      {zones.map((z) => {
        const top = 12 + (1 - (z.lat - minLat) / (maxLat - minLat || 1)) * (height - 60);
        const left = `${8 + ((z.lon - minLon) / (maxLon - minLon || 1)) * 70}%` as const;
        const meta = STATUS_META[z.status];
        return (
          <View key={z.zone_id} style={[styles.spot, { top, left }]}>
            <View style={[styles.dot, { backgroundColor: meta.color, borderWidth: z.zone_id === focusId ? 3 : 0 }]} />
            <ThemedText type="small">{z.block_code}</ThemedText>
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { borderRadius: 18, borderWidth: StyleSheet.hairlineWidth },
  spot: { position: 'absolute', alignItems: 'center' },
  dot: { width: 18, height: 18, borderRadius: 9, borderColor: '#fff' },
});
