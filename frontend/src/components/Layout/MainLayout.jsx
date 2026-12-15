/**
 * Main Layout Component
 *
 * Provides navigation sidebar, header, language selector, and main content area.
 * All user-facing labels are internationalized (Phase 15).
 */

import React, { useState } from 'react';
import {
  Box,
  Drawer,
  AppBar,
  Toolbar,
  IconButton,
  Typography,
  Avatar,
  Menu,
  MenuItem,
  Divider,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Tooltip,
  useMediaQuery,
  useTheme,
} from '@mui/material';
import MenuIcon from '@mui/icons-material/Menu';
import CloseIcon from '@mui/icons-material/Close';
import DashboardIcon from '@mui/icons-material/Dashboard';
import BarChartIcon from '@mui/icons-material/BarChart';
import SettingsIcon from '@mui/icons-material/Settings';
import LogoutIcon from '@mui/icons-material/Logout';
import BrightnessAutoIcon from '@mui/icons-material/Brightness4';
import LanguageIcon from '@mui/icons-material/Language';
import StorageIcon from '@mui/icons-material/Storage';
import { useNavigate } from 'react-router-dom';

import { useTranslation } from '../../i18n/I18nProvider';
import NotificationPanel from '../Common/NotificationPanel';

const DRAWER_WIDTH = 240;

const MainLayout = ({ children, onThemeToggle, onLogout }) => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [anchorEl, setAnchorEl] = useState(null);
  const [langAnchorEl, setLangAnchorEl] = useState(null);
  const navigate = useNavigate();
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'));
  const { t, locale, setLocale, languages } = useTranslation();

  const user = JSON.parse(localStorage.getItem('user') || '{}');

  const handleDrawerToggle = () => setMobileOpen(!mobileOpen);
  const handleMenuOpen = (event) => setAnchorEl(event.currentTarget);
  const handleMenuClose = () => setAnchorEl(null);
  const handleLangOpen = (event) => setLangAnchorEl(event.currentTarget);
  const handleLangClose = () => setLangAnchorEl(null);

  const handleNavigate = (path) => {
    navigate(path);
    if (isMobile) setMobileOpen(false);
  };

  const handleLogout = () => {
    handleMenuClose();
    onLogout();
    navigate('/login');
  };

  const handleSelectLanguage = (code) => {
    setLocale(code);
    handleLangClose();
  };

  const dashboards = [
    { title: t('nav.executive'), path: '/dashboard/executive', icon: <DashboardIcon /> },
    { title: t('nav.forecasting'), path: '/dashboard/forecasting', icon: <BarChartIcon /> },
    { title: t('nav.inventory'), path: '/dashboard/inventory', icon: <BarChartIcon /> },
    { title: t('nav.purchasing'), path: '/dashboard/purchasing', icon: <BarChartIcon /> },
    { title: t('nav.financial'), path: '/dashboard/financial', icon: <BarChartIcon /> },
    { title: t('nav.geographic'), path: '/dashboard/geographic', icon: <BarChartIcon /> },
  ];

  const currentLanguage = languages.find((l) => l.code === locale);

  const drawerContent = (
    <Box sx={{ width: DRAWER_WIDTH }}>
      <Box sx={{ p: 2, textAlign: 'center' }}>
        <Typography variant="h6" sx={{ fontWeight: 'bold', color: 'primary.main' }}>
          ETHIOAGRI
        </Typography>
        <Typography variant="caption" color="textSecondary">
          INTELLIGENCE
        </Typography>
      </Box>

      <Divider />

      <Typography variant="subtitle2" sx={{ p: 2, fontWeight: 'bold' }}>
        {t('nav.dashboards')}
      </Typography>

      <List>
        {dashboards.map((dashboard) => (
          <ListItem
            button
            key={dashboard.path}
            onClick={() => handleNavigate(dashboard.path)}
            sx={{ '&:hover': { backgroundColor: 'action.hover' } }}
          >
            <ListItemIcon>{dashboard.icon}</ListItemIcon>
            <ListItemText primary={dashboard.title} />
          </ListItem>
        ))}
      </List>

      <Divider />

      <Typography variant="subtitle2" sx={{ p: 2, fontWeight: 'bold' }}>
        {t('nav.tools')}
      </Typography>

      <List>
        <ListItem button onClick={() => handleNavigate('/command-center')}>
          <ListItemIcon>
            <DashboardIcon />
          </ListItemIcon>
          <ListItemText primary="Command Center" />
        </ListItem>

        <ListItem button onClick={() => handleNavigate('/reports')}>
          <ListItemIcon>
            <BarChartIcon />
          </ListItemIcon>
          <ListItemText primary={t('nav.reports')} />
        </ListItem>

        <ListItem button onClick={() => handleNavigate('/operations')}>
          <ListItemIcon>
            <StorageIcon />
          </ListItemIcon>
          <ListItemText primary="Operations" />
        </ListItem>

        <ListItem button onClick={() => handleNavigate('/settings')}>
          <ListItemIcon>
            <SettingsIcon />
          </ListItemIcon>
          <ListItemText primary={t('nav.settings')} />
        </ListItem>
      </List>
    </Box>
  );

  return (
    <Box sx={{ display: 'flex' }}>
      <AppBar position="fixed" sx={{ zIndex: (theme) => theme.zIndex.drawer + 1 }}>
        <Toolbar>
          <IconButton
            color="inherit"
            aria-label="toggle drawer"
            edge="start"
            onClick={handleDrawerToggle}
            sx={{ mr: 2, display: { md: 'none' } }}
          >
            {mobileOpen ? <CloseIcon /> : <MenuIcon />}
          </IconButton>

          <Typography variant="h6" sx={{ flexGrow: 1 }}>
            {t('app.name')}
          </Typography>

          {/* Language selector */}
          <Tooltip title={t('nav.language')}>
            <IconButton color="inherit" onClick={handleLangOpen} sx={{ mr: 1 }}>
              <LanguageIcon />
            </IconButton>
          </Tooltip>
          <Menu
            anchorEl={langAnchorEl}
            open={Boolean(langAnchorEl)}
            onClose={handleLangClose}
          >
            {languages.map((lang) => (
              <MenuItem
                key={lang.code}
                selected={lang.code === locale}
                onClick={() => handleSelectLanguage(lang.code)}
              >
                {lang.nativeName}
                {lang.code !== lang.label ? ` (${lang.label})` : ''}
              </MenuItem>
            ))}
          </Menu>

          {/* Theme Toggle */}
          <Tooltip title={t('nav.toggleTheme')}>
            <IconButton color="inherit" onClick={onThemeToggle} sx={{ mr: 2 }}>
              <BrightnessAutoIcon />
            </IconButton>
          </Tooltip>

          <NotificationPanel />

          {/* User Menu */}
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Avatar
              sx={{ cursor: 'pointer', backgroundColor: 'secondary.main' }}
              onClick={handleMenuOpen}
            >
              {user.username ? user.username.charAt(0).toUpperCase() : 'U'}
            </Avatar>
            <Menu anchorEl={anchorEl} open={Boolean(anchorEl)} onClose={handleMenuClose}>
              <MenuItem disabled>
                <Typography variant="body2">{user.email}</Typography>
              </MenuItem>
              <Divider />
              <MenuItem disabled>
                <LanguageIcon fontSize="small" sx={{ mr: 1 }} />
                {currentLanguage?.nativeName}
              </MenuItem>
              <MenuItem onClick={() => handleNavigate('/settings')}>
                <SettingsIcon fontSize="small" sx={{ mr: 1 }} />
                {t('nav.settings')}
              </MenuItem>
              <MenuItem onClick={handleLogout}>
                <LogoutIcon fontSize="small" sx={{ mr: 1 }} />
                {t('nav.logout')}
              </MenuItem>
            </Menu>
          </Box>
        </Toolbar>
      </AppBar>

      <Drawer
        variant="permanent"
        sx={{
          display: { xs: 'none', md: 'block' },
          width: DRAWER_WIDTH,
          flexShrink: 0,
          '& .MuiDrawer-paper': {
            width: DRAWER_WIDTH,
            boxSizing: 'border-box',
            mt: 8,
          },
        }}
      >
        {drawerContent}
      </Drawer>

      <Drawer
        variant="temporary"
        anchor="left"
        open={mobileOpen}
        onClose={handleDrawerToggle}
        sx={{
          display: { xs: 'block', md: 'none' },
          '& .MuiDrawer-paper': {
            width: DRAWER_WIDTH,
            boxSizing: 'border-box',
          },
        }}
      >
        {drawerContent}
      </Drawer>

      <Box
        component="main"
        sx={{
          flexGrow: 1,
          p: { xs: 1, md: 3 },
          width: { xs: '100%', md: `calc(100% - ${DRAWER_WIDTH}px)` },
          mt: 8,
        }}
      >
        {children}
      </Box>
    </Box>
  );
};

export default MainLayout;
