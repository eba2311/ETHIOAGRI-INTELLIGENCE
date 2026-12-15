import React, { useState } from 'react';
import {
  Alert,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';

import { API_URL, APP_VERSION } from '../config';
import { useAuth } from '../context/AuthContext';
import { getStoredDeviceId, registerForPushNotifications } from '../notifications';
import { authApi } from '../api/client';
import { colors, radius, spacing } from '../theme';

export default function ProfileScreen() {
  const { user, logout } = useAuth();
  const [pushStatus, setPushStatus] = useState('Not registered');
  const [deviceId, setDeviceId] = useState(null);
  const [busy, setBusy] = useState(false);
  const [showPasswordForm, setShowPasswordForm] = useState(false);
  const [passwordForm, setPasswordForm] = useState({
    current: '',
    next: '',
    confirm: '',
  });
  const [passwordBusy, setPasswordBusy] = useState(false);

  const handleRegisterPush = async () => {
    setBusy(true);
    const result = await registerForPushNotifications();
    if (result.registered) {
      setPushStatus('Registered');
      setDeviceId(result.deviceId);
      Alert.alert('Notifications enabled', 'This device will receive push alerts.');
    } else {
      setPushStatus(`Failed: ${result.reason}`);
    }
    setBusy(false);
  };

  const handleShowDevice = async () => {
    const id = await getStoredDeviceId();
    setDeviceId(id);
  };

  const onLogout = () => {
    Alert.alert('Sign out', 'Are you sure you want to sign out?', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Sign out', style: 'destructive', onPress: logout },
    ]);
  };

  const handleChangePassword = async () => {
    if (!passwordForm.current || !passwordForm.next || !passwordForm.confirm) {
      Alert.alert('Password change', 'Complete all password fields.');
      return;
    }
    if (passwordForm.next !== passwordForm.confirm) {
      Alert.alert('Password change', 'New password and confirmation do not match.');
      return;
    }
    if (passwordForm.next.length < 12) {
      Alert.alert('Password change', 'The new password must contain at least 12 characters.');
      return;
    }

    setPasswordBusy(true);
    try {
      await authApi.changePassword(
        passwordForm.current,
        passwordForm.next,
        passwordForm.confirm
      );
      setPasswordForm({ current: '', next: '', confirm: '' });
      setShowPasswordForm(false);
      Alert.alert('Password changed', 'Your password was updated successfully.');
    } catch (error) {
      Alert.alert('Password change failed', error.message || 'Please try again.');
    } finally {
      setPasswordBusy(false);
    }
  };

  const roles = (user?.roles || []).map((role) => role.name || role).join(', ') || 'User';

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.avatar}>
        <Text style={styles.avatarText}>
          {(user?.first_name?.[0] || user?.email?.[0] || 'U').toUpperCase()}
        </Text>
      </View>

      <Text style={styles.name}>
        {[user?.first_name, user?.last_name].filter(Boolean).join(' ') || 'User'}
      </Text>
      <Text style={styles.email}>{user?.email}</Text>
      <Text style={styles.roles}>{roles}</Text>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>Push notifications</Text>
        <Text style={styles.cardText}>Status: {pushStatus}</Text>
        {deviceId ? <Text style={styles.cardText}>Device ID: {deviceId}</Text> : null}
        <TouchableOpacity style={styles.secondaryButton} onPress={handleRegisterPush} disabled={busy}>
          <Text style={styles.secondaryButtonText}>
            {busy ? 'Registering…' : 'Register this device'}
          </Text>
        </TouchableOpacity>
        <TouchableOpacity onPress={handleShowDevice}>
          <Text style={styles.link}>Show stored device</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>Security</Text>
        {showPasswordForm ? (
          <>
            <Text style={styles.cardText}>Update account password</Text>
            <TextInput
              style={styles.input}
              secureTextEntry
              placeholder="Current password"
              value={passwordForm.current}
              onChangeText={(value) =>
                setPasswordForm((current) => ({ ...current, current: value }))
              }
            />
            <TextInput
              style={styles.input}
              secureTextEntry
              placeholder="New password"
              value={passwordForm.next}
              onChangeText={(value) =>
                setPasswordForm((current) => ({ ...current, next: value }))
              }
            />
            <TextInput
              style={styles.input}
              secureTextEntry
              placeholder="Confirm new password"
              value={passwordForm.confirm}
              onChangeText={(value) =>
                setPasswordForm((current) => ({ ...current, confirm: value }))
              }
            />
            <TouchableOpacity
              style={styles.secondaryButton}
              onPress={handleChangePassword}
              disabled={passwordBusy}
            >
              <Text style={styles.secondaryButtonText}>
                {passwordBusy ? 'Updating…' : 'Update password'}
              </Text>
            </TouchableOpacity>
            <TouchableOpacity onPress={() => setShowPasswordForm(false)}>
              <Text style={styles.link}>Cancel</Text>
            </TouchableOpacity>
          </>
        ) : (
          <TouchableOpacity
            style={styles.secondaryButton}
            onPress={() => setShowPasswordForm(true)}
          >
            <Text style={styles.secondaryButtonText}>Change password</Text>
          </TouchableOpacity>
        )}
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>About</Text>
        <Text style={styles.cardText}>ETHIOAGRI INTELLIGENCE Mobile v{APP_VERSION}</Text>
        <Text style={styles.cardTextMuted}>{API_URL}</Text>
      </View>

      <TouchableOpacity style={styles.logoutButton} onPress={onLogout}>
        <Text style={styles.logoutText}>Sign out</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.lg, alignItems: 'center', paddingBottom: spacing.xl },
  avatar: {
    width: 84,
    height: 84,
    borderRadius: 42,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: spacing.md,
  },
  avatarText: { color: '#fff', fontSize: 34, fontWeight: '800' },
  name: { fontSize: 22, fontWeight: '800', color: colors.text, marginTop: spacing.md },
  email: { fontSize: 14, color: colors.textMuted, marginTop: 2 },
  roles: { fontSize: 12, color: colors.secondary, marginTop: spacing.xs, fontWeight: '600' },
  card: {
    width: '100%',
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: spacing.md,
    marginTop: spacing.lg,
    elevation: 1,
  },
  cardTitle: { fontSize: 16, fontWeight: '700', color: colors.text, marginBottom: spacing.sm },
  cardText: { fontSize: 13, color: colors.text, marginBottom: spacing.xs },
  cardTextMuted: { fontSize: 11, color: colors.textMuted, marginBottom: spacing.xs },
  secondaryButton: {
    marginTop: spacing.sm,
    backgroundColor: colors.primary,
    borderRadius: radius.sm,
    paddingVertical: spacing.sm,
    alignItems: 'center',
  },
  secondaryButtonText: { color: '#fff', fontWeight: '700' },
  input: {
    width: '100%',
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.sm,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    marginBottom: spacing.sm,
    color: colors.text,
    backgroundColor: '#fff',
  },
  link: { color: colors.secondary, marginTop: spacing.sm, fontWeight: '600' },
  logoutButton: {
    width: '100%',
    marginTop: spacing.lg,
    backgroundColor: '#fdecea',
    borderRadius: radius.sm,
    paddingVertical: spacing.md,
    alignItems: 'center',
  },
  logoutText: { color: colors.danger, fontWeight: '800' },
});
