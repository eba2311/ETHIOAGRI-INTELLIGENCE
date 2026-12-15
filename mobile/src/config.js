/**
 * Runtime configuration for the Expo mobile client.
 *
 * `extra.apiUrl` in app.json points at the Android emulator loopback
 * (10.0.2.2). Override at start time with:
 *   EXPO_PUBLIC_API_URL=https://api.example.com/api/v1 npx expo start
 */
import Constants from 'expo-constants';

const DEFAULT_URL = 'http://10.0.2.2:8000/api/v1';

export const API_URL =
  process.env.EXPO_PUBLIC_API_URL ||
  Constants.expoConfig?.extra?.apiUrl ||
  DEFAULT_URL;

export const APP_VERSION = Constants.expoConfig?.version || '1.0.0';
