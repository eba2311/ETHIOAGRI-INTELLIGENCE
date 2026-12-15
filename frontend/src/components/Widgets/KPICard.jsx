/**
 * KPI Card Component
 * 
 * Displays key performance indicators with trend indicators
 */

import React from 'react';
import {
  Card,
  CardContent,
  Typography,
  Box,
  Chip,
  Icon,
} from '@mui/material';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import TrendingDownIcon from '@mui/icons-material/TrendingDown';
import TrendingFlatIcon from '@mui/icons-material/TrendingFlat';

const KPICard = ({
  title,
  value,
  change,
  changeType = 'neutral',
  icon,
  onClick,
}) => {
  const getChangeColor = () => {
    switch (changeType) {
      case 'positive':
        return 'success';
      case 'negative':
        return 'error';
      default:
        return 'default';
    }
  };

  const getTrendIcon = () => {
    switch (changeType) {
      case 'positive':
        return <TrendingUpIcon fontSize="small" />;
      case 'negative':
        return <TrendingDownIcon fontSize="small" />;
      default:
        return <TrendingFlatIcon fontSize="small" />;
    }
  };

  return (
    <Card
      sx={{
        height: '100%',
        cursor: onClick ? 'pointer' : 'default',
        '&:hover': onClick ? { boxShadow: 4 } : {},
        transition: 'box-shadow 0.3s ease-in-out',
      }}
      onClick={onClick}
    >
      <CardContent>
        {/* Icon and Title */}
        <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={2}>
          <Box>
            <Typography color="textSecondary" gutterBottom variant="caption">
              {title}
            </Typography>
          </Box>
          {icon && <span style={{ fontSize: '24px' }}>{icon}</span>}
        </Box>

        {/* Value */}
        <Typography variant="h5" component="div" sx={{ fontWeight: 'bold', mb: 1 }}>
          {value}
        </Typography>

        {/* Change/Trend */}
        <Box display="flex" alignItems="center" gap={0.5}>
          <Chip
            size="small"
            label={change}
            icon={getTrendIcon()}
            color={getChangeColor()}
            variant="outlined"
            sx={{
              '& .MuiChip-label': {
                fontSize: '0.75rem',
              },
            }}
          />
        </Box>
      </CardContent>
    </Card>
  );
};

export default KPICard;
