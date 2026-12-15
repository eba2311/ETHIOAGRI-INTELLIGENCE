/**
 * BarChart Component
 *
 * Responsive Recharts BarChart.
 *
 * Props:
 *  data       {object[]}  Chart data array
 *  dataKey    {string}    Key for single-series value
 *  xAxisKey   {string}    Key for x-axis labels
 *  height     {number}    Container height in pixels
 *  color      {string}    Single-series bar colour
 *  loading    {boolean}
 *  multiple   {boolean}   Enable multi-series mode
 *  dataKeys   {string[]}  Keys for multi-series bars
 *  colors     {string[]}  Colours for multi-series bars
 */

import React from 'react';
import PropTypes from 'prop-types';
import {
  BarChart as RechartsBarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Cell,
} from 'recharts';
import { Box, CircularProgress, Typography } from '@mui/material';
import { CHART_COLORS } from '../../utils/constants';

const BarChart = ({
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
      <Box
        display="flex"
        flexDirection="column"
        justifyContent="center"
        alignItems="center"
        height={height}
        gap={1}
      >
        <Typography variant="body2" color="text.secondary">
          No data available
        </Typography>
      </Box>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <RechartsBarChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,0.08)" />
        <XAxis
          dataKey={xAxisKey}
          tick={{ fontSize: 12 }}
          tickLine={false}
          axisLine={false}
        />
        <YAxis tick={{ fontSize: 12 }} tickLine={false} axisLine={false} />
        <Tooltip
          contentStyle={{
            backgroundColor: '#fff',
            border: '1px solid #e0e0e0',
            borderRadius: 8,
            fontSize: 13,
          }}
        />
        {(multiple && dataKeys.length > 0 ? dataKeys.length > 1 : false) && <Legend />}

        {multiple && dataKeys.length > 0 ? (
          dataKeys.map((key, idx) => (
            <Bar
              key={key}
              dataKey={key}
              fill={colors[idx % colors.length]}
              radius={[4, 4, 0, 0]}
              maxBarSize={60}
            />
          ))
        ) : (
          <Bar dataKey={dataKey} fill={color} radius={[4, 4, 0, 0]} maxBarSize={60}>
            {data.map((_, idx) => (
              <Cell
                key={`cell-${idx}`}
                fill={colors[idx % colors.length] || color}
              />
            ))}
          </Bar>
        )}
      </RechartsBarChart>
    </ResponsiveContainer>
  );
};

BarChart.propTypes = {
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

export default BarChart;
