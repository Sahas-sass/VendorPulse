import { useCallback, useState } from 'react';
import { Alert, FlatList, Platform, RefreshControl, StyleSheet, View } from 'react-native';
import { useFocusEffect } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Button, Card } from '@/components/ui';
import { BottomTabInset, Spacing } from '@/constants/theme';
import { api } from '@/lib/api';
import { countdown, lkr, timeAgo } from '@/lib/format';
import type { Dispatch, DispatchStatus } from '@/lib/types';

const STATUS_COLOR: Record<DispatchStatus, string> = {
  AUTHORIZED: '#D97706',
  DISPATCHED: '#2563EB',
  COMPLETED: '#059669',
  CANCELLED: '#6B7280',
};

const NEXT: Partial<Record<DispatchStatus, { to: DispatchStatus; label: string }>> = {
  AUTHORIZED: { to: 'DISPATCHED', label: 'Mark dispatched' },
  DISPATCHED: { to: 'COMPLETED', label: 'Mark completed' },
};

export default function DispatchesScreen() {
  const [items, setItems] = useState<Dispatch[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setItems(await api.dispatches());
      setError(null);
    } catch (e: any) {
      setError(e?.message ?? 'Failed to load');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      load();
    }, [load]),
  );

  async function move(d: Dispatch, to: DispatchStatus) {
    setBusy(d.id);
    try {
      const updated = await api.updateDispatch(d.id, to);
      setItems((xs) => xs.map((x) => (x.id === d.id ? updated : x)));
    } catch (e: any) {
      Alert.alert('Update failed', e?.message);
    } finally {
      setBusy(null);
    }
  }

  function confirmCancel(d: Dispatch) {
    if (Platform.OS === 'web') {
      if (window.confirm(`Cancel ${d.id}?`)) move(d, 'CANCELLED');
      return;
    }
    Alert.alert('Cancel dispatch?', `${d.id} · ${lkr(d.capital_authorized_lkr)}`, [
      { text: 'Keep', style: 'cancel' },
      { text: 'Cancel dispatch', style: 'destructive', onPress: () => move(d, 'CANCELLED') },
    ]);
  }

  return (
    <ThemedView style={styles.flex}>
      <SafeAreaView style={styles.flex} edges={['top']}>
        <FlatList
          data={items}
          keyExtractor={(d) => d.id}
          contentContainerStyle={styles.content}
          refreshControl={<RefreshControl refreshing={loading} onRefresh={load} />}
          ListHeaderComponent={
            <View style={{ gap: 4, marginBottom: Spacing.two }}>
              <ThemedText type="subtitle" style={styles.title}>
                Dispatches
              </ThemedText>
              <ThemedText type="small" themeColor="textSecondary">
                Audit log of authorized bridge capital
              </ThemedText>
              {error && <ThemedText type="small" style={{ color: '#B91C1C' }}>{error}</ThemedText>}
            </View>
          }
          ListEmptyComponent={
            !loading && !error ? (
              <Card>
                <ThemedText type="small" themeColor="textSecondary">
                  No dispatches yet. Open a zone on the Threats tab to authorize bridge capital.
                </ThemedText>
              </Card>
            ) : undefined
          }
          ItemSeparatorComponent={() => <View style={{ height: Spacing.two }} />}
          renderItem={({ item: d }) => {
            const next = NEXT[d.status];
            const open = d.status === 'AUTHORIZED' || d.status === 'DISPATCHED';
            return (
              <Card>
                <View style={styles.rowBetween}>
                  <ThemedText type="smallBold" style={{ color: STATUS_COLOR[d.status] }}>
                    {d.status}
                    {d.mode === 'scenario' ? '  · SIMULATED' : ''}
                  </ThemedText>
                  <ThemedText type="small" themeColor="textSecondary">
                    {timeAgo(d.created_at)}
                  </ThemedText>
                </View>
                <ThemedText style={styles.amount}>{lkr(d.capital_authorized_lkr)}</ThemedText>
                <ThemedText type="small" themeColor="textSecondary">
                  Block {d.block_code} · {d.vendors_count} vendors · by {d.coordinator_name}
                </ThemedText>
                {open && d.action_window_expires_at && (
                  <ThemedText type="small" themeColor="textSecondary">
                    Disruption expected in {countdown(d.action_window_expires_at)}
                  </ThemedText>
                )}
                <ThemedText type="small" themeColor="textSecondary" style={{ fontSize: 11 }}>
                  {d.id}
                </ThemedText>
                {open && (
                  <View style={styles.actions}>
                    {next && (
                      <Button style={{ flex: 1 }} title={next.label} disabled={busy === d.id} onPress={() => move(d, next.to)} />
                    )}
                    <Button style={{ flex: 1 }} title="Cancel" variant="ghost" disabled={busy === d.id} onPress={() => confirmCancel(d)} />
                  </View>
                )}
              </Card>
            );
          }}
        />
      </SafeAreaView>
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  content: { padding: Spacing.three, paddingBottom: BottomTabInset + Spacing.four },
  title: { fontSize: 30, lineHeight: 36 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  amount: { fontSize: 24, fontWeight: '800', lineHeight: 30 },
  actions: { flexDirection: 'row', gap: Spacing.two, marginTop: 4 },
});
