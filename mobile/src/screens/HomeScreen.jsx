import React, { useCallback, useState } from 'react';
import {
  ActivityIndicator,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { useFocusEffect } from '@react-navigation/native';

import { mobileApi } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { colors, radius, spacing } from '../theme';

const formatNumber = (value) =>
  String(Math.round(Number(value) || 0)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');

function MetricCard({ label, value, accent, hint }) {
  return (
    <View style={[styles.metricCard, { borderLeftColor: accent }]}>
      <Text style={styles.metricLabel}>{label}</Text>
      <Text style={styles.metricValue}>{value}</Text>
      {hint ? <Text style={styles.metricHint}>{hint}</Text> : null}
    </View>
  );
}

export default function HomeScreen({ navigation }) {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setError('');
    try {
      const [summaryRes, alertsRes] = await Promise.all([
        mobileApi.quickSummary(),
        mobileApi.alerts(10),
      ]);
      setSummary(summaryRes.data);
      setAlerts(Array.isArray(alertsRes.data) ? alertsRes.data : []);
    } catch (err) {
      setError(err.message || 'Unable to load dashboard.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      setLoading(true);
      load();
    }, [load])
  );

  const onRefresh = () => {
    setRefreshing(true);
    load();
  };

  if (loading && !summary) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  const displayName =
    [user?.first_name, user?.last_name].filter(Boolean).join(' ') || user?.email || 'there';

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      refreshControl={
        <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.primary} />
      }
    >
      <Text style={styles.greeting}>Welcome back,</Text>
      <Text style={styles.name}>{displayName}</Text>

      {error ? (
        <View style={styles.errorBox}>
          <Text style={styles.errorText}>{error}</Text>
        </View>
      ) : null}

      <View style={styles.metricsGrid}>
        <MetricCard
          label="Revenue today"
          value={`ETB ${formatNumber(summary?.revenue_today)}`}
          accent={colors.primary}
        />
        <MetricCard
          label="Orders today"
          value={formatNumber(summary?.orders_today)}
          accent={colors.secondary}
        />
        <MetricCard
          label="Low stock alerts"
          value={formatNumber(summary?.low_stock_alerts)}
          accent={colors.warning}
        />
        <MetricCard
          label="Active alerts"
          value={formatNumber(alerts.length)}
          accent={colors.danger}
        />
      </View>

      <View style={styles.sectionHeader}>
        <Text style={styles.sectionTitle}>Latest alerts</Text>
        <TouchableOpacity onPress={() => navigation.navigate('Alerts')}>
          <Text style={styles.link}>View all</Text>
        </TouchableOpacity>
      </View>

      {alerts.length === 0 ? (
        <View style={styles.emptyCard}>
          <Text style={styles.emptyText}>No active alerts. Everything looks healthy.</Text>
        </View>
      ) : (
        alerts.slice(0, 5).map((alert, index) => (
          <View key={`${alert.type}-${index}`} style={styles.alertCard}>
            <View
              style={[
                styles.severityDot,
                {
                  backgroundColor:
                    alert.severity === 'HIGH' || alert.severity === 'CRITICAL'
                      ? colors.danger
                      : colors.warning,
                },
              ]}
            />
            <View style={styles.alertBody}>
              <Text style={styles.alertTitle}>{alert.title}</Text>
              <Text style={styles.alertMessage} numberOfLines={2}>
                {alert.message}
              </Text>
            </View>
          </View>
        ))
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.md, paddingBottom: spacing.xl },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: colors.background },
  greeting: { fontSize: 15, color: colors.textMuted },
  name: { fontSize: 24, fontWeight: '800', color: colors.text, marginBottom: spacing.md },
  metricsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
  },
  metricCard: {
    width: '48%',
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    borderLeftWidth: 4,
    padding: spacing.md,
    marginBottom: spacing.md,
    shadowColor: '#000',
    shadowOpacity: 0.06,
    shadowRadius: 6,
    shadowOffset: { width: 0, height: 2 },
    elevation: 2,
  },
  metricLabel: { fontSize: 12, color: colors.textMuted, fontWeight: '600' },
  metricValue: { fontSize: 20, fontWeight: '800', color: colors.text, marginTop: spacing.xs },
  metricHint: { fontSize: 11, color: colors.textMuted, marginTop: 2 },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: spacing.sm,
    marginBottom: spacing.sm,
  },
  sectionTitle: { fontSize: 17, fontWeight: '700', color: colors.text },
  link: { color: colors.secondary, fontWeight: '600' },
  alertCard: {
    flexDirection: 'row',
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: spacing.md,
    marginBottom: spacing.sm,
    alignItems: 'flex-start',
    elevation: 1,
  },
  severityDot: { width: 10, height: 10, borderRadius: 5, marginTop: 6, marginRight: spacing.sm },
  alertBody: { flex: 1 },
  alertTitle: { fontSize: 14, fontWeight: '700', color: colors.text },
  alertMessage: { fontSize: 12, color: colors.textMuted, marginTop: 2 },
  emptyCard: {
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: spacing.lg,
    alignItems: 'center',
  },
  emptyText: { color: colors.textMuted, textAlign: 'center' },
  errorBox: {
    backgroundColor: '#fdecea',
    borderRadius: radius.sm,
    padding: spacing.sm,
    marginBottom: spacing.md,
  },
  errorText: { color: colors.danger, fontSize: 13 },
});
