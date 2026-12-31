import type { CapacitorConfig } from '@capacitor/cli';

// Capacitor Android shell (ADR-0011): binds to the local Wi-Fi bridge without internet,
// allows plain ws:// to LAN bridge IP (10.51.2.x / 192.168.x.x), keeps screen awake outdoors.
const config: CapacitorConfig = {
  appId: 'com.openlivesonar.app',
  appName: 'Open Live Sonar',
  webDir: '../build/app/dist',
  server: {
    androidScheme: 'http',
    cleartext: true,
  },
  android: {
    allowMixedContent: true,
    backgroundColor: '#05080f',
  },
};

export default config;
