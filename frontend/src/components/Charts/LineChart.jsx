/**
 * Line Chart Component
 * 
 * Reusable line chart for trend analysis
 */

import React from 'react';
import {
  LineChart as RechartsLineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { CircularProgress, Box } from '@mui/material';

const LineChart = ({
  data = [],
  dataKey = 'value',
  xAxisKey = 'name',
  height = 300,
  color = '#8884d8',
  loading = false,
  multiple = false,
  dataKeys = [],
  colors = [],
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
        <p>No data available</p>
      </Box>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <RechartsLineChart data={data} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey={xAxisKey} />
        <YAxis />
        <Tooltip
          contentStyle={{
            backgroundColor: '#f9f9f9',
            border: '1px solid #ccc',
            borderRadius: '4px',
          }}
          formatter={(value) => {
            if (typeof value === 'number') {
              return `$${value.toLocaleString()}`;
            }
            return value;
          }}
        />
        <Legend />

        {multiple && dataKeys.length > 0 ? (
          dataKeys.map((key, index) => (
            <Line
              key={key}
              type="monotone"
              dataKey={key}
              stroke={colors[index] || `hsl(${(index * 60) % 360}, 70%, 50%)`}
              dot={false}
              isAnimationActive={true}
            />
          ))
        ) : (
          <Line
            type="monotone"
            dataKey={dataKey}
            stroke={color}
            dot={false}
            isAnimationActive={true}
          />
        )}
      </RechartsLineChart>
    </ResponsiveContainer>
  );
};

export default LineChart;
