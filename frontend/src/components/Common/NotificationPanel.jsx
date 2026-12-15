/**
 * NotificationPanel Component
 *
 * Bell icon with unread badge in the AppBar. Clicking it opens a slide-out
 * Drawer listing all notifications from the Redux store.
 *
 * Usage: drop inside any AppBar Toolbar — it is self-contained.
 */

import React, { useState } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import {
  Badge,
  IconButton,
  Drawer,
  Box,
  Typography,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  ListItemSecondaryAction,
  Divider,
  Button,
  Tooltip,
  Chip,
} from '@mui/material';
import NotificationsIcon from '@mui/icons-material/Notifications';
import InfoIcon from '@mui/icons-material/Info';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import WarningIcon from '@mui/icons-material/Warning';
import ErrorIcon from '@mui/icons-material/Error';
import CampaignIcon from '@mui/icons-material/Campaign';
import DoneAllIcon from '@mui/icons-material/DoneAll';
import DeleteSweepIcon from '@mui/icons-material/DeleteSweep';
import CloseIcon from '@mui/icons-material/Close';

import {
  markRead,
  markAllRead,
  removeNotification,
  clearAll,
} from '../../store/slices/notificationSlice';
import { formatDate } from '../../utils/formatters';

const TYPE_META = {
  info:    { icon: <InfoIcon fontSize="small" />,         color: 'info' },
  success: { icon: <CheckCircleIcon fontSize="small" />,  color: 'success' },
  warning: { icon: <WarningIcon fontSize="small" />,      color: 'warning' },
  error:   { icon: <ErrorIcon fontSize="small" />,        color: 'error' },
  alert:   { icon: <CampaignIcon fontSize="small" />,     color: 'warning' },
};

const NotificationPanel = () => {
  const dispatch = useDispatch();
  const { notifications, unreadCount } = useSelector((state) => state.notification);
  const [open, setOpen] = useState(false);

  const handleOpen = () => setOpen(true);
  const handleClose = () => setOpen(false);

  const handleMarkRead = (id) => dispatch(markRead(id));
  const handleMarkAllRead = () => dispatch(markAllRead());
  const handleRemove = (id) => dispatch(removeNotification(id));
  const handleClearAll = () => dispatch(clearAll());

  const meta = (type) => TYPE_META[type] || TYPE_META.info;

  return (
    <>
      <Tooltip title="Notifications">
        <IconButton color="inherit" onClick={handleOpen} size="large">
          <Badge badgeContent={unreadCount} color="error" max={99}>
            <NotificationsIcon />
          </Badge>
        </IconButton>
      </Tooltip>

      <Drawer anchor="right" open={open} onClose={handleClose}>
        <Box sx={{ width: 360, display: 'flex', flexDirection: 'column', height: '100%' }}>
          {/* Header */}
          <Box
            sx={{
              p: 2,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              borderBottom: 1,
              borderColor: 'divider',
            }}
          >
            <Box display="flex" alignItems="center" gap={1}>
              <Typography variant="h6" fontWeight={700}>
                Notifications
              </Typography>
              {unreadCount > 0 && (
                <Chip label={unreadCount} color="error" size="small" />
              )}
            </Box>
            <IconButton size="small" onClick={handleClose}>
              <CloseIcon fontSize="small" />
            </IconButton>
          </Box>

          {/* Toolbar */}
          {notifications.length > 0 && (
            <Box
              sx={{
                px: 2,
                py: 1,
                display: 'flex',
                gap: 1,
                borderBottom: 1,
                borderColor: 'divider',
              }}
            >
              <Button
                size="small"
                startIcon={<DoneAllIcon />}
                onClick={handleMarkAllRead}
                disabled={unreadCount === 0}
              >
                Mark all read
              </Button>
              <Button
                size="small"
                color="error"
                startIcon={<DeleteSweepIcon />}
                onClick={handleClearAll}
              >
                Clear all
              </Button>
            </Box>
          )}

          {/* List */}
          <Box sx={{ flexGrow: 1, overflowY: 'auto' }}>
            {notifications.length === 0 ? (
              <Box
                display="flex"
                flexDirection="column"
                alignItems="center"
                justifyContent="center"
                height="100%"
                gap={2}
                p={4}
              >
                <NotificationsIcon sx={{ fontSize: 48, color: 'text.disabled' }} />
                <Typography variant="body2" color="text.secondary" textAlign="center">
                  You're all caught up. No notifications.
                </Typography>
              </Box>
            ) : (
              <List disablePadding>
                {notifications.map((n, idx) => {
                  const { icon, color } = meta(n.type);
                  return (
                    <React.Fragment key={n.id ?? idx}>
                      <ListItem
                        alignItems="flex-start"
                        sx={{
                          backgroundColor: n.read
                            ? 'transparent'
                            : 'action.hover',
                          cursor: 'pointer',
                          '&:hover': { backgroundColor: 'action.selected' },
                          pr: 6,
                        }}
                        onClick={() => !n.read && handleMarkRead(n.id)}
                      >
                        <ListItemIcon sx={{ mt: 0.5, minWidth: 36, color: `${color}.main` }}>
                          {icon}
                        </ListItemIcon>
                        <ListItemText
                          primary={
                            <Typography
                              variant="body2"
                              fontWeight={n.read ? 400 : 700}
                              noWrap
                            >
                              {n.title}
                            </Typography>
                          }
                          secondary={
                            <>
                              <Typography
                                variant="caption"
                                color="text.secondary"
                                component="span"
                                display="block"
                                sx={{
                                  overflow: 'hidden',
                                  textOverflow: 'ellipsis',
                                  whiteSpace: 'nowrap',
                                }}
                              >
                                {n.message}
                              </Typography>
                              <Typography
                                variant="caption"
                                color="text.disabled"
                                component="span"
                              >
                                {formatDate(n.timestamp, 'medium')}
                              </Typography>
                            </>
                          }
                        />
                        <ListItemSecondaryAction>
                          <Tooltip title="Dismiss">
                            <IconButton
                              edge="end"
                              size="small"
                              onClick={(e) => {
                                e.stopPropagation();
                                handleRemove(n.id);
                              }}
                            >
                              <CloseIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                        </ListItemSecondaryAction>
                      </ListItem>
                      {idx < notifications.length - 1 && (
                        <Divider component="li" />
                      )}
                    </React.Fragment>
                  );
                })}
              </List>
            )}
          </Box>
        </Box>
      </Drawer>
    </>
  );
};

export default NotificationPanel;
