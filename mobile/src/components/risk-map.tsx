import { StyleSheet, View } from 'react-native';
import MapView, { Circle, Marker } from 'react-native-maps';
import { router } from 'expo-router';

import { STATUS_META } from '@/lib/format';
import type { ZonePrediction } from '@/lib/types';

const COLOMBO_REGION = { latitude: 6.9285, longitude: 79.858, latitudeDelta: 0.045, longitudeDelta: 0.045 };

/** Native map (react-native-maps, bundled in Expo Go). The web build uses risk-map.web.tsx. */
export function RiskMap({ zones, height = 260, focusId }: { zones: ZonePrediction[]; height?: number; focusId?: string }) {
  const focus = zones.find((z) => z.zone_id === focusId);
  const region = focus
    ? { latitude: focus.lat, longitude: focus.lon, latitudeDelta: 0.02, longitudeDelta: 0.02 }
    : COLOMBO_REGION;

  return (
    <View style={[styles.wrap, { height }]}>
      <MapView style={StyleSheet.absoluteFill} initialRegion={region} toolbarEnabled={false}>
        {zones.map((z) => {
          const meta = STATUS_META[z.status];
          return (
            <Circle
              key={`c-${z.zone_id}`}
              center={{ latitude: z.lat, longitude: z.lon }}
              radius={250 + z.collapse_probability * 4}
              fillColor={meta.bg.replace(/[\d.]+\)$/, '0.30)')}
              strokeColor={meta.color}
              strokeWidth={z.zone_id === focusId ? 3 : 1.5}
            />
          );
        })}
        {zones.map((z) => (
          <Marker
            key={`m-${z.zone_id}`}
            coordinate={{ latitude: z.lat, longitude: z.lon }}
            title={`${z.name} · ${z.collapse_probability.toFixed(0)}%`}
            description={`${STATUS_META[z.status].label} · tap for details`}
            pinColor={STATUS_META[z.status].color}
            onCalloutPress={() => router.push({ pathname: '/zone/[id]', params: { id: z.zone_id } })}
          />
        ))}
      </MapView>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { borderRadius: 18, overflow: 'hidden' },
});
