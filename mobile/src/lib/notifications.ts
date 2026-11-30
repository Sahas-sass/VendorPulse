import * as Notifications from 'expo-notifications';
import { AndroidImportance } from 'expo-notifications';
import { Platform } from 'react-native';

import type { ZonePrediction } from './types';

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowBanner: true,
    shouldShowList: true,
    shouldPlaySound: true,
    shouldSetBadge: false,
  }),
});

let ready: Promise<boolean> | null = null;

/** Local notifications work in Expo Go; remote push needs a development build on Android. */
function ensurePermission(): Promise<boolean> {
  if (Platform.OS === 'web') return Promise.resolve(false);
  ready ??= (async () => {
    if (Platform.OS === 'android') {
      // Android 13+ only shows the permission prompt after a channel exists
      await Notifications.setNotificationChannelAsync('risk-alerts', {
        name: 'Risk alerts',
        importance: AndroidImportance.MAX,
      });
    }
    const { status } = await Notifications.requestPermissionsAsync();
    return status === 'granted';
  })();
  return ready;
}

export async function notifyNewCritical(zones: ZonePrediction[], label: string) {
  if (zones.length === 0 || !(await ensurePermission())) return;
  const first = zones[0];
  await Notifications.scheduleNotificationAsync({
    content: {
      title: `${label}: ${zones.length === 1 ? first.name : `${zones.length} zones`} CRITICAL`,
      body:
        zones.length === 1
          ? `${first.collapse_probability}% collapse risk in ${first.time_to_collapse_hours}h. Bridge needed: Rs ${Math.round(first.capital_required_lkr).toLocaleString()}`
          : zones.map((z) => `${z.block_code} ${z.collapse_probability}%`).join(' · '),
      data: { zoneId: first.zone_id },
    },
    trigger: null,
  });
}

/** Opens the zone screen when the coordinator taps a risk alert. */
export function subscribeToAlertTaps(open: (zoneId: string) => void) {
  if (Platform.OS === 'web') return () => {};
  const sub = Notifications.addNotificationResponseReceivedListener((response) => {
    const zoneId = response.notification.request.content.data?.zoneId;
    if (typeof zoneId === 'string') open(zoneId);
  });
  return () => sub.remove();
}
