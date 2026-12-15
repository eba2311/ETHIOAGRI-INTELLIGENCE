/**
 * Filter Redux Slice
 *
 * Shared filter state used across all dashboards.
 */

import { createSlice } from '@reduxjs/toolkit';

const initialState = {
  dateRange: {
    start: null, // ISO string or null
    end: null,   // ISO string or null
  },
  selectedRegions: [],   // array of region ids
  selectedProducts: [],  // array of product ids
  selectedSuppliers: [], // array of supplier ids
  period: 'MONTHLY',    // 'DAILY' | 'WEEKLY' | 'MONTHLY' | 'QUARTERLY' | 'YEARLY'
};

const filterSlice = createSlice({
  name: 'filters',
  initialState,

  reducers: {
    /**
     * @param {{start: string|null, end: string|null}} action.payload
     */
    setDateRange(state, action) {
      state.dateRange = action.payload;
    },

    /**
     * @param {number[]} action.payload
     */
    setSelectedRegions(state, action) {
      state.selectedRegions = action.payload;
    },

    /**
     * @param {number[]} action.payload
     */
    setSelectedProducts(state, action) {
      state.selectedProducts = action.payload;
    },

    /**
     * @param {number[]} action.payload
     */
    setSelectedSuppliers(state, action) {
      state.selectedSuppliers = action.payload;
    },

    /**
     * @param {'DAILY'|'WEEKLY'|'MONTHLY'|'QUARTERLY'|'YEARLY'} action.payload
     */
    setPeriod(state, action) {
      state.period = action.payload;
    },

    /** Reset all filters to defaults. */
    resetFilters() {
      return initialState;
    },
  },
});

export const {
  setDateRange,
  setSelectedRegions,
  setSelectedProducts,
  setSelectedSuppliers,
  setPeriod,
  resetFilters,
} = filterSlice.actions;

export default filterSlice.reducer;
