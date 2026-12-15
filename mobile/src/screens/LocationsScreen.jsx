import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  FlatList,
  RefreshControl,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';

import { mobileApi } from '../api/client';
import { colors, radius, spacing } from '../theme';

export default function LocationsScreen() {
  const [regions, setRegions] = useState([]);
  const [zones, setZones] = useState([]);
  const [districts, setDistricts] = useState([]);
  const [kebeles, setKebeles] = useState([]);
  const [selectedRegion, setSelectedRegion] = useState(null);
  const [selectedZone, setSelectedZone] = useState(null);
  const [selectedDistrict, setSelectedDistrict] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');

  const loadRegions = useCallback(async () => {
    setError('');
    try {
      const { data } = await mobileApi.regions();
      setRegions(Array.isArray(data) ? data : []);
    } catch (requestError) {
      setError(requestError.message || 'Unable to load regions.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadRegions();
  }, [loadRegions]);

  const selectRegion = async (region) => {
    setSelectedRegion(region);
    setSelectedZone(null);
    setSelectedDistrict(null);
    setZones([]);
    setDistricts([]);
    setKebeles([]);
    setError('');
    try {
      const { data } = await mobileApi.zones(region.id);
      setZones(Array.isArray(data) ? data : []);
    } catch (requestError) {
      setError(requestError.message || 'Unable to load zones.');
    }
  };

  const selectZone = async (zone) => {
    setSelectedZone(zone);
    setSelectedDistrict(null);
    setDistricts([]);
    setKebeles([]);
    setError('');
    try {
      const { data } = await mobileApi.districts(zone.id);
      setDistricts(Array.isArray(data) ? data : []);
    } catch (requestError) {
      setError(requestError.message || 'Unable to load districts.');
    }
  };

  const selectDistrict = async (district) => {
    setSelectedDistrict(district);
    setKebeles([]);
    setError('');
    try {
      const { data } = await mobileApi.kebeles(district.id);
      setKebeles(Array.isArray(data) ? data : []);
    } catch (requestError) {
      setError(requestError.message || 'Unable to load ganda/kebeles.');
    }
  };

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
      data={[{ id: 'hierarchy' }]}
      keyExtractor={(item) => item.id}
      refreshControl={
        <RefreshControl
          refreshing={refreshing}
          onRefresh={() => {
            setRefreshing(true);
            loadRegions();
          }}
          tintColor={colors.primary}
        />
      }
      renderItem={() => (
        <View>
          <Text style={styles.title}>Administrative Locations</Text>
          <Text style={styles.subtitle}>
            Region → Aanaa/Zone → Woreda/District → Ganda/Kebele
          </Text>
          {error ? <Text style={styles.error}>{error}</Text> : null}

          <Text style={styles.sectionTitle}>Region</Text>
          <View style={styles.optionGrid}>
            {regions.map((region) => (
              <TouchableOpacity
                key={region.id}
                style={[
                  styles.option,
                  selectedRegion?.id === region.id && styles.optionSelected,
                ]}
                onPress={() => selectRegion(region)}
              >
                <Text
                  style={[
                    styles.optionText,
                    selectedRegion?.id === region.id && styles.optionTextSelected,
                  ]}
                  numberOfLines={2}
                >
                  {region.name}
                </Text>
              </TouchableOpacity>
            ))}
          </View>

          {selectedRegion ? (
            <>
              <Text style={styles.sectionTitle}>Aanaa / Zone</Text>
              <View style={styles.optionGrid}>
                {zones.map((zone) => (
                  <TouchableOpacity
                    key={zone.id}
                    style={[
                      styles.option,
                      selectedZone?.id === zone.id && styles.optionSelected,
                    ]}
                    onPress={() => selectZone(zone)}
                  >
                    <Text
                      style={[
                        styles.optionText,
                        selectedZone?.id === zone.id && styles.optionTextSelected,
                      ]}
                      numberOfLines={2}
                    >
                      {zone.name}
                    </Text>
                  </TouchableOpacity>
                ))}
              </View>
            </>
          ) : null}

          {selectedZone ? (
            <>
              <Text style={styles.sectionTitle}>Woreda / District</Text>
              <View style={styles.optionGrid}>
                {districts.map((district) => (
                  <TouchableOpacity
                    key={district.id}
                    style={[
                      styles.option,
                      selectedDistrict?.id === district.id && styles.optionSelected,
                    ]}
                    onPress={() => selectDistrict(district)}
                  >
                    <Text
                      style={[
                        styles.optionText,
                        selectedDistrict?.id === district.id &&
                          styles.optionTextSelected,
                      ]}
                      numberOfLines={2}
                    >
                      {district.name}
                    </Text>
                  </TouchableOpacity>
                ))}
              </View>
            </>
          ) : null}

          {selectedDistrict ? (
            <>
              <Text style={styles.sectionTitle}>Ganda / Kebele</Text>
              {kebeles.length ? (
                kebeles.map((kebele) => (
                  <View key={kebele.id} style={styles.kebeleCard}>
                    <Text style={styles.kebeleName}>{kebele.name}</Text>
                    <Text style={styles.kebeleMeta}>
                      {kebele.code}
                      {kebele.name_om ? ` · Oromo: ${kebele.name_om}` : ''}
                      {kebele.name_am ? ` · Amharic: ${kebele.name_am}` : ''}
                    </Text>
                  </View>
                ))
              ) : (
                <View style={styles.emptyCard}>
                  <Text style={styles.emptyText}>
                    No verified ganda/kebele records for this woreda.
                  </Text>
                </View>
              )}
            </>
          ) : null}
        </View>
      )}
    />
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.md, paddingBottom: spacing.xl },
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.background,
  },
  title: { fontSize: 22, fontWeight: '800', color: colors.text },
  subtitle: { fontSize: 12, color: colors.textMuted, marginTop: 3, marginBottom: spacing.md },
  error: { color: colors.danger, marginBottom: spacing.sm },
  sectionTitle: {
    marginTop: spacing.md,
    marginBottom: spacing.sm,
    fontSize: 15,
    fontWeight: '800',
    color: colors.text,
  },
  optionGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  option: {
    width: '48%',
    minHeight: 54,
    justifyContent: 'center',
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.md,
    padding: spacing.sm,
  },
  optionSelected: { backgroundColor: colors.primary, borderColor: colors.primary },
  optionText: { color: colors.text, fontSize: 13, fontWeight: '700', textAlign: 'center' },
  optionTextSelected: { color: '#fff' },
  kebeleCard: {
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: spacing.md,
    marginBottom: spacing.sm,
  },
  kebeleName: { color: colors.text, fontSize: 15, fontWeight: '800' },
  kebeleMeta: { color: colors.textMuted, fontSize: 12, marginTop: 3 },
  emptyCard: {
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: spacing.lg,
    alignItems: 'center',
  },
  emptyText: { color: colors.textMuted, textAlign: 'center' },
});
