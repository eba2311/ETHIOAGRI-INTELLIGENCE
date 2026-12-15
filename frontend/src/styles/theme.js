/**
 * MUI Theme Definitions
 *
 * lightTheme — default white-background theme
 * darkTheme  — dark-background theme
 *
 * Agriculture accent: secondary = #388e3c (green)
 */

const sharedTypography = {
  fontFamily: "'Inter', 'Roboto', sans-serif",
  h1: { fontWeight: 700 },
  h2: { fontWeight: 700 },
  h3: { fontWeight: 600 },
  h4: { fontWeight: 600 },
  h5: { fontWeight: 600 },
  h6: { fontWeight: 600 },
  button: { textTransform: 'none', fontWeight: 500 },
};

const sharedComponents = {
  MuiCard: {
    styleOverrides: {
      root: {
        borderRadius: 12,
        boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
      },
    },
  },
  MuiButton: {
    styleOverrides: {
      root: {
        borderRadius: 8,
        paddingLeft: 20,
        paddingRight: 20,
      },
      containedPrimary: {
        boxShadow: 'none',
        '&:hover': { boxShadow: '0 2px 6px rgba(0,0,0,0.2)' },
      },
    },
  },
  MuiPaper: {
    styleOverrides: {
      root: {
        borderRadius: 12,
      },
      elevation1: {
        boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
      },
    },
  },
  MuiTableHead: {
    styleOverrides: {
      root: {
        '& .MuiTableCell-head': {
          fontWeight: 700,
        },
      },
    },
  },
  MuiChip: {
    styleOverrides: {
      root: {
        borderRadius: 6,
      },
    },
  },
};

export const lightTheme = {
  palette: {
    mode: 'light',
    primary: {
      main: '#1976d2',
      light: '#42a5f5',
      dark: '#1565c0',
      contrastText: '#ffffff',
    },
    secondary: {
      main: '#388e3c',
      light: '#66bb6a',
      dark: '#2e7d32',
      contrastText: '#ffffff',
    },
    background: {
      default: '#f5f7fa',
      paper: '#ffffff',
    },
    text: {
      primary: '#1a1a2e',
      secondary: '#546e7a',
    },
    success: { main: '#388e3c' },
    warning: { main: '#f57c00' },
    error:   { main: '#d32f2f' },
    info:    { main: '#0097a7' },
  },
  typography: sharedTypography,
  shape: { borderRadius: 8 },
  components: sharedComponents,
};

export const darkTheme = {
  palette: {
    mode: 'dark',
    primary: {
      main: '#1976d2',
      light: '#42a5f5',
      dark: '#1565c0',
      contrastText: '#ffffff',
    },
    secondary: {
      main: '#388e3c',
      light: '#66bb6a',
      dark: '#2e7d32',
      contrastText: '#ffffff',
    },
    background: {
      default: '#121212',
      paper: '#1e1e1e',
    },
    text: {
      primary: '#e0e0e0',
      secondary: '#9e9e9e',
    },
    success: { main: '#66bb6a' },
    warning: { main: '#ffa726' },
    error:   { main: '#ef5350' },
    info:    { main: '#26c6da' },
  },
  typography: sharedTypography,
  shape: { borderRadius: 8 },
  components: {
    ...sharedComponents,
    MuiCard: {
      styleOverrides: {
        root: {
          borderRadius: 12,
          boxShadow: '0 2px 8px rgba(0,0,0,0.3)',
          backgroundColor: '#1e1e1e',
        },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: {
          borderRadius: 12,
          backgroundColor: '#1e1e1e',
        },
        elevation1: {
          boxShadow: '0 2px 8px rgba(0,0,0,0.3)',
        },
      },
    },
  },
};
