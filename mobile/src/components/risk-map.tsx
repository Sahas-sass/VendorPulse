import { useEffect, useRef, type ComponentType, type Ref } from 'react';
import { Linking, StyleSheet, View, type ViewStyle } from 'react-native';
import { WebView as RNWebView } from 'react-native-webview';
import { router } from 'expo-router';

import { STATUS_META } from '@/lib/format';
import type { ZonePrediction } from '@/lib/types';

/**
 * Risk map using Leaflet + OpenStreetMap standard tiles inside a WebView.
 * (CARTO's basemaps were tried first but now return "API KEY REQUIRED" tiles.)
 * No API key or billing account is needed, and it works the same in Expo Go, Android APKs and iOS.
 * Leaflet is loaded from unpkg with Subresource Integrity hashes, so only the exact 1.9.4 files run.
 * The web build uses risk-map.web.tsx instead.
 */

const BASE_URL = 'https://vendorpulse.local/';

// react-native-webview 14's exported props type (iOS & Android & Windows intersection) collapses to
// `never` with TypeScript 6 / RN 0.88 types, so declare the subset of props this map uses.
interface MapWebViewHandle {
  injectJavaScript: (script: string) => void;
}
interface MapWebViewProps {
  ref?: Ref<MapWebViewHandle>;
  source: { html: string; baseUrl: string };
  originWhitelist: string[];
  onMessage: (e: { nativeEvent: { data: string } }) => void;
  onShouldStartLoadWithRequest: (req: { url: string }) => boolean;
  scrollEnabled?: boolean;
  nestedScrollEnabled?: boolean;
  setSupportMultipleWindows?: boolean;
  javaScriptEnabled?: boolean;
  style?: ViewStyle;
}
const WebView = RNWebView as unknown as ComponentType<MapWebViewProps>;

function buildHtml(center: [number, number] | null) {
  return `<!doctype html><html><head>
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
  integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
  integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
<style>
  html,body,#map{margin:0;height:100%;background:#EEF2F4;font-family:-apple-system,Roboto,sans-serif}
  .pin{display:inline-block;white-space:nowrap;padding:3px 8px;border-radius:999px;color:#fff;font-size:11px;
       font-weight:800;box-shadow:0 1px 4px rgba(0,0,0,.25);transform:translate(-50%,-50%)}
  .leaflet-control-attribution{font-size:9px}
  .leaflet-tile-pane{filter:saturate(.35) brightness(1.04)}
</style></head><body><div id="map"></div><script>
  var map = L.map('map', { zoomControl:false, dragging:false, scrollWheelZoom:false, boxZoom:false, keyboard:false,
                           touchZoom:true, doubleClickZoom:true, attributionControl:true });
  map.setView(${JSON.stringify(center ?? [6.9285, 79.858])}, ${center ? 15 : 14});
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom:19, attribution:'&copy; OpenStreetMap contributors'
  }).addTo(map);
  var layer = L.layerGroup().addTo(map);
  var fitted = ${center ? 'true' : 'false'};
  window.vpSetZones = function (zones) {
    layer.clearLayers();
    var pts = [];
    zones.forEach(function (z) {
      var go = function () { window.ReactNativeWebView.postMessage(z.id); };
      L.circle([z.lat, z.lon], { radius:z.r, color:z.color, weight:z.focus ? 3 : 1.5, fillColor:z.color, fillOpacity:.25 })
        .on('click', go).addTo(layer);
      var el = document.createElement('div');
      el.className = 'pin'; el.style.background = z.color; el.textContent = z.label;
      L.marker([z.lat, z.lon], { icon: L.divIcon({ className:'', html:el, iconSize:null }) }).on('click', go).addTo(layer);
      pts.push([z.lat, z.lon]);
    });
    if (!fitted && pts.length) { map.fitBounds(pts, { padding:[36, 36] }); fitted = true; }
  };
  window.ReactNativeWebView.postMessage('ready');
</script></body></html>`;
}

export function RiskMap({ zones, height = 260, focusId }: { zones: ZonePrediction[]; height?: number; focusId?: string }) {
  const ref = useRef<MapWebViewHandle>(null);
  const ready = useRef(false);
  const focus = zones.find((z) => z.zone_id === focusId);
  const html = buildHtml(focus ? [focus.lat, focus.lon] : null);

  const payload = JSON.stringify(
    zones.map((z) => ({
      id: z.zone_id,
      lat: z.lat,
      lon: z.lon,
      r: 220 + z.collapse_probability * 4,
      color: STATUS_META[z.status].color,
      label: `${z.block_code} · ${Math.round(z.collapse_probability)}%`,
      focus: z.zone_id === focusId,
    })),
  );

  // Push fresh data into the already-loaded map instead of reloading the page
  useEffect(() => {
    if (ready.current) ref.current?.injectJavaScript(`window.vpSetZones(${payload}); true;`);
  }, [payload]);

  function onMessage(e: { nativeEvent: { data: string } }) {
    const msg = e.nativeEvent.data;
    if (msg === 'ready') {
      ready.current = true;
      ref.current?.injectJavaScript(`window.vpSetZones(${payload}); true;`);
    } else if (msg && msg !== focusId) {
      router.push({ pathname: '/zone/[id]', params: { id: msg } });
    }
  }

  return (
    <View style={[styles.wrap, { height }]}>
      <WebView
        ref={ref}
        source={{ html, baseUrl: BASE_URL }}
        originWhitelist={['*']}
        onMessage={onMessage}
        scrollEnabled={false}
        nestedScrollEnabled={false}
        setSupportMultipleWindows={false}
        javaScriptEnabled
        style={styles.web}
        // Keep the map self-contained: open the attribution links in the browser
        onShouldStartLoadWithRequest={(req) => {
          if (req.url === 'about:blank' || req.url.startsWith(BASE_URL)) return true;
          Linking.openURL(req.url);
          return false;
        }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { borderRadius: 18, overflow: 'hidden', backgroundColor: '#EEF2F4' },
  web: { backgroundColor: 'transparent' },
});
