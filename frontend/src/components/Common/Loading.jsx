/**
 * Loading Component
 *
 * Full-page centered spinner with an optional message.
 *
 * Props:
 *  message  {string}  Optional text displayed below the spinner
 */

import React from 'react';
import PropTypes from 'prop-types';
import { Box, CircularProgress, Typography } from '@mui/material';

const Loading = ({ message = '' }) => (
  <Box
    display="flex"
    flexDirection="column"
    justifyContent="center"
    alignItems="center"
    minHeight="100vh"
    gap={2}
  >
    <CircularProgress size={56} thickness={4} />
    {message && (
      <Typography variant="body1" color="text.secondary">
        {message}
      </Typography>
    )}
  </Box>
);

Loading.propTypes = {
  message: PropTypes.string,
};

export default Loading;
