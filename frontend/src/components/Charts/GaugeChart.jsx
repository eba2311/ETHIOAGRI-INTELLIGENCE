/**
 * GaugeChart Component
 *
 * SVG semicircle gauge with needle pointer.
 *
 * Props:
 *  value   {number}  Current value
 *  min     {number}  Minimum value (default 0)
 *  max     {number}  Maximum value (default 100)
 *  label   {string}  Label below the value
 *  color   {string}  Arc fill colour
 *  height  {number}
 */

import React from 'react';
import PropTypes from 'prop-types';
import { Box, CircularProgress, Typography } from '@mui/material';

const GaugeChart = ({
  value = 0,
  min = 0,
  max = 100,
  label = '',
  color = '#1976d2',
  height = 200,
}) => {
  const clamped = Math.min(Math.max(value, min), max);
  const percent = (clamped - min) / (max - min); // 0–1

  // Semicircle: starts at 180° (left), ends at 0° (right)
  // angle = 180 - percent * 180
  const W = 240;
  const H = 140;
  const cx = W / 2;
  const cy = H - 20;
  const R = 90;

  // Arc path helpers
  function polarToCartesian(angleDeg) {
    const rad = (angleDeg * Math.PI) / 180;
    return {
      x: cx + R * Math.cos(rad),
      y: cy - R * Math.sin(rad),
    };
  }

  const startAngle = 180;
  const endAngle = 0;
  const valueAngle = 180 - percent * 180;

  const bgStart = polarToCartesian(startAngle);
  const bgEnd = polarToCartesian(endAngle);
  const valEnd = polarToCartesian(valueAngle);

  // Needle tip
  const needleTipAngle = 180 - percent * 180;
  const needleTipRad = (needleTipAngle * Math.PI) / 180;
  const needleTipX = cx + (R - 10) * Math.cos(needleTipRad);
  const needleTipY = cy - (R - 10) * Math.sin(needleTipRad);

  const needleBaseLeft = { x: cx - 6, y: cy };
  const needleBaseRight = { x: cx + 6, y: cy };

  // Percentage text
  const displayPercent = `${Math.round(percent * 100)}%`;

  return (
    <Box
      display="flex"
      flexDirection="column"
      alignItems="center"
      justifyContent="center"
      height={height}
    >
      <svg viewBox={`0 0 ${W} ${H}`} width={W * (height / H)} height={height}>
        {/* Background arc */}
        <path
          d={`M ${bgStart.x} ${bgStart.y} A ${R} ${R} 0 0 1 ${bgEnd.x} ${bgEnd.y}`}
          fill="none"
          stroke="#e0e0e0"
          strokeWidth={16}
          strokeLinecap="round"
        />
        {/* Value arc */}
        {percent > 0 && (
          <path
            d={`M ${bgStart.x} ${bgStart.y} A ${R} ${R} 0 ${percent > 0.5 ? 1 : 0} 1 ${valEnd.x} ${valEnd.y}`}
            fill="none"
            stroke={color}
            strokeWidth={16}
            strokeLinecap="round"
          />
        )}
        {/* Needle */}
        <polygon
          points={`${needleTipX},${needleTipY} ${needleBaseLeft.x},${needleBaseLeft.y} ${needleBaseRight.x},${needleBaseRight.y}`}
          fill={color}
        />
        {/* Center circle */}
        <circle cx={cx} cy={cy} r={8} fill={color} />
        {/* Value text */}
        <text
          x={cx}
          y={cy - R / 2 + 10}
          textAnchor="middle"
          fontSize={22}
          fontWeight="700"
          fill={color}
        >
          {displayPercent}
        </text>
        {/* Min / Max labels */}
        <text x={bgStart.x + 6} y={cy + 18} fontSize={11} fill="#888">
          {min}
        </text>
        <text x={bgEnd.x - 18} y={cy + 18} fontSize={11} fill="#888">
          {max}
        </text>
      </svg>
      {label && (
        <Typography variant="caption" color="text.secondary" mt={-1}>
          {label}
        </Typography>
      )}
    </Box>
  );
};

GaugeChart.propTypes = {
  value: PropTypes.number,
  min: PropTypes.number,
  max: PropTypes.number,
  label: PropTypes.string,
  color: PropTypes.string,
  height: PropTypes.number,
};

export default GaugeChart;
