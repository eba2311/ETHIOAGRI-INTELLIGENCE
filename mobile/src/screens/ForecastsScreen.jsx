import React, { useCallback, useState } from 'react';
import {
  ActivityIndicator,
  FlatList,
  RefreshControl,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useFocusEffect } from '@react-navigation/native';

import { mobileApi } from '../api/client';
import { colors, radius, spacing } from '../theme';

const formatNumber = (value) =>
  String(Math.round(Number(value) || 0)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');

const formatDate = (value) => {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString();
};

const statusColor = (status) => {
  switch ((status || '').toUpperCase()) {
    case 'APPROVED':
    case 'ACTIVE':
      return colors.primary;
    case 'DRAFT':
      return colors.warning;
    case 'ARCHIVED':
      return colors.textMuted;
    default:
      return colors.secondary;
  }
};

export default function ForecastsScreen() {
  const [forecasts, setForecasts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setError('');
    try {
      const { data } = await mobileApi.forecasts(50);
      setForecasts(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Unable to load forecasts.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      load();
    }, [load])
  );

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  return (
    <FlatList
      style={styles.screen}
      contentContainerStyle={styles.content}
      data={forecasts}
      keyExtractor={(item) => String(item.id)}
      refreshControl={
        <RefreshControl
          refreshing={refreshing}
          onRefresh={() => {
            setRefreshing(true);
            load();
          }}
          tintColor={colors.primary}
        />
      }
      ListHeaderComponent={
        <View style={styles.header}>
          <Text style={styles.title}>Demand Forecasts</Text>
          <Text style={styles.subtitle}>{forecasts.length} forecast(s) available</Text>
          {error ? <Text style={styles.error}>{error}</Text> : null}
        </View>
      }
      ListEmptyComponent={
        <View style={styles.emptyCard}>
          <Text style={styles.emptyText}>No forecasts generated yet.</Text>
        </View>
      }
      renderItem={({ item }) => (
        <View style={styles.card}>
          <View style={styles.cardHeader}>
            <Text style={styles.cardTitle} numberOfLines={1}>
              {item.product || 'Unknown product'}
            </Text>
            <View style={[styles.badge, { backgroundColor: statusColor(item.status) }]}>
              <Text style={styles.badgeText}>{(item.status || 'DRAFT').toUpperCase()}</Text>
            </View>
          </View>
          <Text style={styles.metric}>
            {formatNumber(item.predicted_quantity)} units predicted
          </Text>
          <Text style={styles.cardMeta}>
            {item.district || 'All districts'} · confidence{' '}
            {Math.round((Number(item.confidence_level) || 0) * 100)}%
          </Text>
          <Text style={styles.cardDates}>
            {formatDate(item.forecast_start_date)} → {formatDate(item.forecast_end_date)}
          </Text>
        </View>
      )}
    />
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.md, paddingBottom: spacing.xl },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: colors.background },
  header: { marginBottom: spacing.md },
  title: { fontSize: 22, fontWeight: '800', color: colors.text },
  subtitle: { fontSize: 13, color: colors.textMuted, marginTop: 2 },
  error: { color: colors.danger, marginTop: spacing.sm },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: spacing.md,
    marginBottom: spacing.sm,
    elevation: 1,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  cardTitle: { flex: 1, fontSize: 15, fontWeight: '700', color: colors.text, marginRight: spacing.sm },
  badge: {
    borderRadius: radius.sm,
    paddingHorizontal: spacing.sm,
    paddingVertical: 2,
  },
  badgeText: { color: '#fff', fontSize: 10, fontWeight: '800', letterSpacing: 0.5 },
  metric: { fontSize: 18, fontWeight: '800', color: colors.primary, marginTop: spacing.sm },
  cardMeta: { fontSize: 12, color: colors.textMuted, marginTop: 2 },
  cardDates: { fontSize: 11, color: colors.textMuted, marginTop: spacing.sm },
  emptyCard: {
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: spacing.lg,
    alignItems: 'center',
  },
  emptyText: { color: colors.textMuted },
});
