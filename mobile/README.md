# VendorPulse Mobile (Expo Go)

Field app for NGO coordinators: sign-in, threat map, zone risk with explanations, bridge-capital authorization, dispatch tracking, and scenario simulation. Light theme, branded splash, works in Expo Go.

## Run on your phone

1. **Start the backend** from the repo root so the phone can reach it:
   ```bash
   python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```
   On Windows, allow Python through the firewall for **Private** networks when prompted.

2. **Point the app at it.** Copy `.env.example` to `.env` and set your computer's LAN IP (`ipconfig` → Wi-Fi IPv4):
   ```
   EXPO_PUBLIC_API_BASE=http://<your-ip>:8000/api
   ```
   The phone and computer must be on the same Wi-Fi. For judges on other networks, use the deployed backend URL instead (or `npx expo start --tunnel`, which tunnels the app but not the API).

3. **Start Expo** and scan the QR code with Expo Go (Android) or the Camera app (iOS):
   ```bash
   npm install
   npx expo start
   ```

4. **Create an account** on the sign-in screen (name, email, password ≥ 8 characters). Your session is kept in the phone's secure keystore for 30 days.

## Structure

```
src/app/_layout.tsx          Root stack: auth guard (Stack.Protected), splash, providers
src/app/(auth)/              Sign in, create account
src/app/(tabs)/index.tsx     Threats: map, counts, priority list
src/app/(tabs)/dispatches.tsx Dispatch audit log + status workflow
src/app/(tabs)/settings.tsx  Account + sign out, live vs scenario, how it works, benchmarks
src/app/zone/[id].tsx        Zone detail: 3-day horizon, drivers, evidence, authorize
src/lib/                     API client, auth (SecureStore), state (AsyncStorage cache), notifications
src/components/              UI kit, forms, launch splash, map (risk-map.web.tsx = web fallback)
```

## Notes

- Everything here runs in Expo Go and in standalone builds without API keys: the map is Leaflet + OpenStreetMap (CARTO tiles) in a WebView; AsyncStorage, SecureStore and local notifications are bundled.
- Remote push notifications on Android need a development build (`eas build --profile development`); the app currently uses local notifications when a zone newly turns CRITICAL.
- Checks before committing: `npx tsc --noEmit`, `npx expo lint`, `npx expo-doctor`.
