/**
 * HeatMap Component
 *
 * Grid-based heat map — no external map library required.
 * Cell background opacity scales linearly from 0 → 1 relative to the
 * min/max value in the dataset.
 *
 * Props:
 *  data        {object[]}
 *  nameKey     {string}   Field used as the cell label
 *  valueKey    {string}   Numeric field that drives colour intensity
 *  height      {number}
 *  colorScale  {string}   Base hex colour for the heat gradient (default green)
 *  loading     {boolean}
 */

import React, { useMemo } from 'react';
import PropTypes from 'prop-types';
import {
  Box,
  CircularProgress,
  Typography,
  Tooltip,
  Grid,
} from '@mui/material';

function hexToRgb(hex) {
  const clean = hex.replace('#', '');
  const r = parseInt(clean.substring(0, 2), 16);
  const g = parseInt(clean.substring(2, 4), 16);
  const b = parseInt(clean.substring(4, 6), 16);
  return { r, g, b };
}

const HeatMap = ({
  data = [],
  nameKey = 'name',
  valueKey = 'value',
  height = 320,
  colorScale = '#388e3c',
  loading = false,
}) => {
  const { min, max, rgb } = useMemo(() => {
    if (!data.length) return { min: 0, max: 1, rgb: hexToRgb(colorScale) };
    const values = data.map((d) => Number(d[valueKey]) || 0);
    return {
      min: Math.min(...values),
      max: Math.max(...values),
      rgb: hexToRgb(colorScale),
    };
  }, [data, valueKey, colorScale]);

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

  const range = max - min || 1;

  return (
    <Box sx={{ height, overflowY: 'auto', p: 1 }}>
      <Grid container spacing={1}>
        {data.map((item, idx) => {
          const rawValue = Number(item[valueKey]) || 0;
          const opacity = 0.15 + ((rawValue - min) / range) * 0.80;
          const bgColor = `rgba(${rgb.r}, ${rgb.g}, ${rgb.b}, ${opacity.toFixed(2)})`;
          const textColor = opacity > 0.5 ? '#fff' : 'inherit';

          return (
            <Grid item xs={6} sm={4} md={3} key={item[nameKey] ?? idx}>
              <Tooltip
                title={`${item[nameKey]}: ${rawValue.toLocaleString()}`}
                placement="top"
                arrow
              >
                <Box
                  sx={{
                    backgroundColor: bgColor,
                    borderRadius: 2,
                    p: 1.5,
                    textAlign: 'center',
                    cursor: 'default',
                    transition: 'transform 0.15s',
                    '&:hover': { transform: 'scale(1.04)' },
                  }}
                >
                  <Typography
                    variant="caption"
                    sx={{ fontWeight: 600, color: textColor, display: 'block' }}
                  >
                    {item[nameKey]}
                  </Typography>
                  <Typography variant="body2" sx={{ color: textColor }}>
                    {rawValue.toLocaleString()}
                  </Typography>
                </Box>
              </Tooltip>
            </Grid>
          );
        })}
      </Grid>
    </Box>
  );
};

HeatMap.propTypes = {
  data: PropTypes.arrayOf(PropTypes.object),
  nameKey: PropTypes.string,
  valueKey: PropTypes.string,
  height: PropTypes.number,
  colorScale: PropTypes.string,
  loading: PropTypes.bool,
};

export default HeatMap;
