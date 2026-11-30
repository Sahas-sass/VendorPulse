import { useEffect, useState } from 'react';
import { Image, StyleSheet, Text } from 'react-native';
import Animated, { Easing, useAnimatedStyle, useSharedValue, withDelay, withTiming } from 'react-native-reanimated';

const TEXT_IN_MS = 450;
const HOLD_MS = 650;
const FADE_MS = 350;

/**
 * Branded launch screen shown briefly after the native splash hides. It continues the native
 * splash (same teal background) so the transition is seamless, and it also gives Expo Go users
 * a proper splash, since Expo Go shows its own loader instead of the app's native splash.
 */
export function LaunchOverlay() {
  const [visible, setVisible] = useState(true);
  const opacity = useSharedValue(1);
  const textIn = useSharedValue(0);

  useEffect(() => {
    textIn.value = withTiming(1, { duration: TEXT_IN_MS, easing: Easing.out(Easing.cubic) });
    opacity.value = withDelay(TEXT_IN_MS + HOLD_MS, withTiming(0, { duration: FADE_MS }));
    const t = setTimeout(() => setVisible(false), TEXT_IN_MS + HOLD_MS + FADE_MS + 50);
    return () => clearTimeout(t);
  }, [opacity, textIn]);

  const wrapStyle = useAnimatedStyle(() => ({ opacity: opacity.value }));
  const textStyle = useAnimatedStyle(() => ({
    opacity: textIn.value,
    transform: [{ translateY: (1 - textIn.value) * 12 }],
  }));

  if (!visible) return null;

  return (
    <Animated.View pointerEvents="none" style={[styles.wrap, wrapStyle]}>
      <Image source={require('@/assets/images/splash-icon.png')} style={styles.logo} resizeMode="contain" />
      <Animated.View style={[styles.textBlock, textStyle]}>
        <Text style={styles.title}>VendorPulse</Text>
        <Text style={styles.tag}>Protect vendors before the disruption hits</Text>
      </Animated.View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  wrap: { ...StyleSheet.absoluteFill, backgroundColor: '#0F766E', alignItems: 'center', justifyContent: 'center', gap: 8 },
  logo: { width: 160, height: 160 },
  textBlock: { alignItems: 'center' },
  title: { color: '#FFFFFF', fontSize: 32, fontWeight: '800', letterSpacing: 0.3 },
  tag: { color: 'rgba(255,255,255,0.8)', fontSize: 14, fontWeight: '600', marginTop: 4 },
});
