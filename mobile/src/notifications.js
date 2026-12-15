/**
 * Push notification registration helpers.
 * Expo notifications is optional at runtime; failures are non-fatal.
 */
import { Platform } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';

import { mobileApi } from './api/client';

const DEVICE_ID_KEY = 'ethioagri_device_id';

export async function registerForPushNotifications() {
  try {
    const Notifications = require('expo-notifications');

    const { status: existingStatus } = await Notifications.getPermissionsAsync();
    let status = existingStatus;
    if (existingStatus !== 'granted') {
      const request = await Notifications.requestPermissionsAsync();
      status = request.status;
    }
    if (status !== 'granted') {
      return { registered: false, reason: 'permission_denied' };
    }

    const tokenResponse = await Notifications.getExpoPushTokenAsync();
    const deviceToken = tokenResponse?.data;
    if (!deviceToken) {
      return { registered: false, reason: 'no_token' };
    }

    const { data } = await mobileApi.registerDevice({
      device_token: deviceToken,
      platform: Platform.OS === 'ios' ? 'ios' : 'android',
      device_name: Platform.constants?.Model || Platform.OS,
      os_version: String(Platform.Version),
      app_version: '1.0.0',
    });

    if (data?.device_id) {
      await AsyncStorage.setItem(DEVICE_ID_KEY, String(data.device_id));
    }
    return { registered: true, deviceId: data?.device_id, token: deviceToken };
  } catch (error) {
    return { registered: false, reason: error.message };
  }
}

export async function getStoredDeviceId() {
  try {
    return await AsyncStorage.getItem(DEVICE_ID_KEY);
  } catch {
    return null;
  }
}
