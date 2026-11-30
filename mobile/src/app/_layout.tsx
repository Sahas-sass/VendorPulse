import { useEffect } from 'react';
import { DefaultTheme, Stack, ThemeProvider, router } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';

import { LaunchOverlay } from '@/components/launch-overlay';
import { Colors } from '@/constants/theme';
import { AuthProvider, useAuth } from '@/lib/auth';
import { subscribeToAlertTaps } from '@/lib/notifications';
import { AppStateProvider } from '@/lib/store';

// Keep the native splash up until we know whether the user is signed in
SplashScreen.preventAutoHideAsync();

const theme = {
  ...DefaultTheme,
  colors: { ...DefaultTheme.colors, primary: Colors.light.accent, background: Colors.light.background },
};

function RootNavigator() {
  const { status } = useAuth();
  const signedIn = status === 'signedIn';

  useEffect(() => {
    if (status !== 'loading') SplashScreen.hideAsync();
  }, [status]);

  useEffect(
    () => subscribeToAlertTaps((zoneId) => router.push({ pathname: '/zone/[id]', params: { id: zoneId } })),
    [],
  );

  if (status === 'loading') return null;

  return (
    <>
      <Stack screenOptions={{ headerTintColor: Colors.light.accent, headerBackTitle: 'Back' }}>
        <Stack.Protected guard={signedIn}>
          <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
          <Stack.Screen name="zone/[id]" options={{ title: 'Zone' }} />
        </Stack.Protected>
        <Stack.Protected guard={!signedIn}>
          <Stack.Screen name="(auth)" options={{ headerShown: false }} />
        </Stack.Protected>
      </Stack>
      <LaunchOverlay />
    </>
  );
}

export default function RootLayout() {
  return (
    <ThemeProvider value={theme}>
      <AuthProvider>
        <AppStateProvider>
          <StatusBar style="dark" />
          <RootNavigator />
        </AppStateProvider>
      </AuthProvider>
    </ThemeProvider>
  );
}
