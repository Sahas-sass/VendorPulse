import { Pressable, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';

import { timeAgo } from '@/lib/format';
import { useAppState } from '@/lib/store';

/**
 * Always tells the coordinator what they are looking at: live data, a simulated scenario,
 * an offline cache, or live data with missing inputs.
 */
export function ModeBanner() {
  const { data, fromCache, error } = useAppState();
  if (!data && !error) return null;

  let tone = { bg: '#ECFDF5', fg: '#047857', text: '' };
  if (!data) {
    tone = { bg: '#FEF2F2', fg: '#B91C1C', text: `Offline: ${error}` };
  } else if (fromCache) {
    tone = { bg: '#FEF2F2', fg: '#B91C1C', text: `OFFLINE · showing saved data from ${timeAgo(data.generated_at)}` };
  } else if (data.mode === 'scenario') {
    tone = { bg: '#EEF2FF', fg: '#4338CA', text: `SCENARIO · ${data.scenario?.title} (simulated inputs)` };
  } else if (data.degraded) {
    tone = { bg: '#FFFBEB', fg: '#B45309', text: 'LIVE · weather feed unavailable, risk may be understated' };
  } else {
    tone = { bg: '#ECFDF5', fg: '#047857', text: `LIVE · updated ${timeAgo(data.generated_at)} · weather: ${data.sources.weather}` };
  }

  return (
    <Pressable onPress={() => router.push('/settings')} accessibilityHint="Opens data source settings">
      <View style={[styles.banner, { backgroundColor: tone.bg }]}>
        <Text style={[styles.text, { color: tone.fg }]} numberOfLines={2}>
          {tone.text}
        </Text>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  banner: { borderRadius: 12, paddingHorizontal: 12, paddingVertical: 8 },
  text: { fontSize: 12, fontWeight: '700' },
});
