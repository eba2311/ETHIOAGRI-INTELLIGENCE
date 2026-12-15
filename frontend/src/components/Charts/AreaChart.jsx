/**
 * AreaChart Component
 *
 * Recharts AreaChart with gradient fill.
 *
 * Props:
 *  data      {object[]}
 *  dataKey   {string}    Key for single-series value
 *  xAxisKey  {string}
 *  height    {number}
 *  color     {string}
 *  loading   {boolean}
 *  multiple  {boolean}
 *  dataKeys  {string[]}
 *  colors    {string[]}
 */

import React from 'react';
import PropTypes from 'prop-types';
import {
  AreaChart as RechartsAreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { Box, CircularProgress, Typography } from '@mui/material';
import { CHART_COLORS } from '../../utils/constants';

const AreaChart = ({
  data = [],
  dataKey = 'value',
  xAxisKey = 'name',
  height = 300,
  color = CHART_COLORS[0],
  loading = false,
  multiple = false,
  dataKeys = [],
  colors = CHART_COLORS,
}) => {
  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" height={height}>
        <CircularProgress size={40} />
      </Box>
    );
  }

  if (!data || data.length === 0) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" height={height}>
        <Typography variant="body2" color="text.secondary">
          No data available
        </Typography>
      </Box>
    );
  }

  const series = multiple && dataKeys.length > 0 ? dataKeys : [dataKey];
  const seriesColors = multiple && dataKeys.length > 0 ? colors : [color];

  return (
    <ResponsiveContainer width="100%" height={height}>
      <RechartsAreaChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 5 }}>
        <defs>
          {series.map((key, idx) => (
            <linearGradient key={`grad-${key}`} id={`grad-${key}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={seriesColors[idx % seriesColors.length]} stopOpacity={0.3} />
              <stop offset="95%" stopColor={seriesColors[idx % seriesColors.length]} stopOpacity={0} />
            </linearGradient>
          ))}
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,0.08)" />
        <XAxis dataKey={xAxisKey} tick={{ fontSize: 12 }} tickLine={false} axisLine={false} />
        <YAxis tick={{ fontSize: 12 }} tickLine={false} axisLine={false} />
        <Tooltip
          contentStyle={{
            backgroundColor: '#fff',
            border: '1px solid #e0e0e0',
            borderRadius: 8,
            fontSize: 13,
          }}
        />
        {series.length > 1 && <Legend />}
        {series.map((key, idx) => (
          <Area
            key={key}
            type="monotone"
            dataKey={key}
            stroke={seriesColors[idx % seriesColors.length]}
            fill={`url(#grad-${key})`}
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 5 }}
          />
        ))}
      </RechartsAreaChart>
    </ResponsiveContainer>
  );
};

AreaChart.propTypes = {
  data: PropTypes.arrayOf(PropTypes.object),
  dataKey: PropTypes.string,
  xAxisKey: PropTypes.string,
  height: PropTypes.number,
  color: PropTypes.string,
  loading: PropTypes.bool,
  multiple: PropTypes.bool,
  dataKeys: PropTypes.arrayOf(PropTypes.string),
  colors: PropTypes.arrayOf(PropTypes.string),
};

export default AreaChart;
