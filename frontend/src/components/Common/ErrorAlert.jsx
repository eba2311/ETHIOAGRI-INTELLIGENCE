/**
 * ErrorAlert Component
 *
 * MUI Alert that displays an error message with an optional retry button.
 *
 * Props:
 *  message  {string}    Error text
 *  onRetry  {Function}  Called when the retry button is clicked
 */

import React from 'react';
import PropTypes from 'prop-types';
import { Alert, Button, Box } from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';

const ErrorAlert = ({ message = 'An unexpected error occurred.', onRetry }) => (
  <Box my={2}>
    <Alert
      severity="error"
      action={
        onRetry ? (
          <Button
            color="error"
            size="small"
            startIcon={<RefreshIcon />}
            onClick={onRetry}
            sx={{ whiteSpace: 'nowrap' }}
          >
            Retry
          </Button>
        ) : undefined
      }
    >
      {message}
    </Alert>
  </Box>
);

ErrorAlert.propTypes = {
  message: PropTypes.string,
  onRetry: PropTypes.func,
};

export default ErrorAlert;
