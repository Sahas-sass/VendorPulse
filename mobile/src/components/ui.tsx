import { Pressable, StyleSheet, Text, View, type PressableProps, type ViewProps } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { Spacing } from '@/constants/theme';
import { useTheme } from '@/hooks/use-theme';
import { STATUS_META } from '@/lib/format';
import type { RiskStatus } from '@/lib/types';

export function Card({ style, ...rest }: ViewProps) {
  const theme = useTheme();
  return (
    <View
      style={[styles.card, { backgroundColor: theme.backgroundElement, borderColor: theme.border }, style]}
      {...rest}
    />
  );
}

export function StatusPill({ status }: { status: RiskStatus }) {
  const meta = STATUS_META[status];
  return (
    <View style={[styles.pill, { backgroundColor: meta.bg }]}>
      <View style={[styles.dot, { backgroundColor: meta.color }]} />
      <Text style={[styles.pillText, { color: meta.color }]}>{meta.label.toUpperCase()}</Text>
    </View>
  );
}

export function SectionLabel({ children }: { children: string }) {
  return (
    <ThemedText type="smallBold" themeColor="textSecondary" style={styles.section}>
      {children.toUpperCase()}
    </ThemedText>
  );
}

export function Button({
  title,
  variant = 'primary',
  disabled,
  style,
  ...rest
}: PressableProps & { title: string; variant?: 'primary' | 'danger' | 'ghost' }) {
  const theme = useTheme();
  const bg = variant === 'primary' ? theme.accent : variant === 'danger' ? '#E11D48' : 'transparent';
  const fg = variant === 'ghost' ? theme.text : '#FFFFFF';
  return (
    <Pressable
      accessibilityRole="button"
      disabled={disabled}
      style={({ pressed }) => [
        styles.button,
        { backgroundColor: bg, borderColor: variant === 'ghost' ? theme.border : bg, opacity: disabled ? 0.5 : pressed ? 0.8 : 1 },
        style as any,
      ]}
      {...rest}>
      <Text style={[styles.buttonText, { color: fg }]}>{title}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: { borderRadius: 16, borderWidth: StyleSheet.hairlineWidth, padding: Spacing.three, gap: Spacing.two },
  pill: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingHorizontal: 10, paddingVertical: 4, borderRadius: 999, alignSelf: 'flex-start' },
  dot: { width: 7, height: 7, borderRadius: 4 },
  pillText: { fontSize: 11, fontWeight: '800', letterSpacing: 0.6 },
  section: { fontSize: 12, letterSpacing: 0.8, marginTop: Spacing.three, marginBottom: Spacing.one },
  button: { borderRadius: 14, paddingVertical: 14, alignItems: 'center', borderWidth: 1 },
  buttonText: { fontSize: 16, fontWeight: '700' },
});
