import { useState, type ReactNode } from 'react';
import {
  Image,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  type TextInputProps,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { ThemedText } from '@/components/themed-text';
import { Colors, Spacing } from '@/constants/theme';

const C = Colors.light;

export function AuthScaffold({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <SafeAreaView style={styles.flex} edges={['top', 'bottom']}>
      <KeyboardAvoidingView style={styles.flex} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
          <View style={styles.brand}>
            <Image source={require('@/assets/images/logo.png')} style={styles.logo} />
            <Text style={styles.brandName}>VendorPulse</Text>
          </View>
          <View style={{ gap: 4 }}>
            <ThemedText type="subtitle" style={styles.title}>
              {title}
            </ThemedText>
            <ThemedText type="small" themeColor="textSecondary">
              {subtitle}
            </ThemedText>
          </View>
          {children}
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

export function Field({ label, error, secure, ...rest }: TextInputProps & { label: string; error?: string | null; secure?: boolean }) {
  const [hidden, setHidden] = useState(true);
  const [focused, setFocused] = useState(false);
  return (
    <View style={{ gap: 6 }}>
      <Text style={styles.label}>{label}</Text>
      <View style={[styles.inputWrap, { borderColor: error ? '#E11D48' : focused ? C.accent : C.border }]}>
        <TextInput
          style={styles.input}
          placeholderTextColor={C.textSecondary}
          secureTextEntry={secure && hidden}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          {...rest}
        />
        {secure && (
          <Pressable onPress={() => setHidden((h) => !h)} hitSlop={10} accessibilityRole="button">
            <Text style={styles.toggle}>{hidden ? 'Show' : 'Hide'}</Text>
          </Pressable>
        )}
      </View>
      {error ? <Text style={styles.error}>{error}</Text> : null}
    </View>
  );
}

export function FormError({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <View style={styles.banner}>
      <Text style={styles.bannerText}>{message}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1, backgroundColor: C.background },
  scroll: { flexGrow: 1, padding: Spacing.four, gap: Spacing.four, justifyContent: 'center' },
  brand: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  logo: { width: 44, height: 44, borderRadius: 12 },
  brandName: { fontSize: 20, fontWeight: '800', color: C.accent },
  title: { fontSize: 28, lineHeight: 34 },
  label: { fontSize: 13, fontWeight: '700', color: C.text },
  inputWrap: { flexDirection: 'row', alignItems: 'center', borderWidth: 1.5, borderRadius: 14, paddingHorizontal: 14, backgroundColor: '#FAFAFB' },
  input: { flex: 1, fontSize: 16, paddingVertical: 13, color: C.text },
  toggle: { color: C.accent, fontWeight: '700', fontSize: 13 },
  error: { color: '#E11D48', fontSize: 12, fontWeight: '600' },
  banner: { backgroundColor: '#FEF2F2', borderRadius: 12, padding: 12 },
  bannerText: { color: '#B91C1C', fontSize: 13, fontWeight: '600' },
});
