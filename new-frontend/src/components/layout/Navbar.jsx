/**
 * Navbar Component with Material UI
 * 
 * Professional navigation bar using MUI AppBar
 */

import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useSelector, useDispatch } from 'react-redux';
import {
  AppBar,
  Toolbar,
  Typography,
  Button,
  IconButton,
  Menu,
  MenuItem,
  Avatar,
  Box,
  Drawer,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Divider,
  Chip,
} from '@mui/material';
import {
  Dashboard as DashboardIcon,
  Assignment as AssignmentIcon,
  Upload as UploadIcon,
  Analytics as AnalyticsIcon,
  Description as DescriptionIcon,
  History as HistoryIcon,
  Menu as MenuIcon,
  Close as CloseIcon,
  AccountCircle,
  SwapHoriz,
  Logout,
  School,
  Person,
  Quiz as QuizIcon,
  Folder as FolderIcon,
  LaptopChromebook as LaptopChromebookIcon,
} from '@mui/icons-material';
import { switchRole } from '../../store/slices/authSlice';

const Navbar = () => {
  const location = useLocation();
  const dispatch = useDispatch();
  const { user } = useSelector((state) => state.auth);
  const [anchorEl, setAnchorEl] = useState(null);
  const [mobileOpen, setMobileOpen] = useState(false);

  // Navigation links based on user role
  const getNavLinks = () => {
    if (user?.role === 'teacher') {
      // Streamlined workflow for teachers
      return [
        { path: '/', label: 'Dashboard', icon: <DashboardIcon /> },
        { path: '/tests', label: 'Tests', icon: <QuizIcon /> },
        { path: '/upload', label: 'Upload', icon: <UploadIcon /> },
        { path: '/evaluations', label: 'Evaluations', icon: <AssignmentIcon /> },
        // { path: '/processing', label: 'Processing', icon: <AnalyticsIcon /> },
      ];
    } else {
      // Minimal navigation for students
      return [
        { path: '/', label: 'Dashboard', icon: <DashboardIcon /> },
        { path: '/results', label: 'My Results', icon: <DescriptionIcon /> },
        { path: '/history', label: 'History', icon: <HistoryIcon /> },
      ];
    }
  };

  const navLinks = getNavLinks();

  const isActive = (path) => {
    if (path === '/') {
      return location.pathname === '/';
    }
    return location.pathname.startsWith(path);
  };

  const handleMenuOpen = (event) => {
    setAnchorEl(event.currentTarget);
  };

  const handleMenuClose = () => {
    setAnchorEl(null);
  };

  const handleRoleSwitch = () => {
    dispatch(switchRole(user?.role === 'teacher' ? 'student' : 'teacher'));
    handleMenuClose();
  };

  const drawer = (
    <Box sx={{ width: 250 }}>
      <Box sx={{ p: 2, display: 'flex', alignItems: 'center', gap: 2 }}>
        <Avatar sx={{ bgcolor: 'primary.main' }}>AI</Avatar>
        <Box>
          <Typography variant="subtitle2" fontWeight="bold">
            {user?.name}
          </Typography>
          <Chip
            label={user?.role === 'teacher' ? 'Teacher' : 'Student'}
            size="small"
            icon={user?.role === 'teacher' ? <School /> : <Person />}
            color="primary"
            variant="outlined"
          />
        </Box>
      </Box>
      <Divider />
      <List>
        {navLinks.map((link) => (
          <ListItem key={link.path} disablePadding>
            <ListItemButton
              component={Link}
              to={link.path}
              selected={isActive(link.path)}
              onClick={() => setMobileOpen(false)}
            >
              <ListItemIcon sx={{ color: isActive(link.path) ? 'primary.main' : 'inherit' }}>
                {link.icon}
              </ListItemIcon>
              <ListItemText primary={link.label} />
            </ListItemButton>
          </ListItem>
        ))}
      </List>
      <Divider />
      {import.meta.env.DEV && (
        <List>
          <ListItem disablePadding>
            <ListItemButton onClick={handleRoleSwitch}>
              <ListItemIcon>
                <SwapHoriz />
              </ListItemIcon>
              <ListItemText primary="Switch Role" />
            </ListItemButton>
          </ListItem>
        </List>
      )}
    </Box>
  );

  return (
    <>
      <AppBar position="sticky" elevation={1} sx={{ bgcolor: 'background.paper', color: 'text.primary' }}>
        <Toolbar>
          {/* Logo */}
          <Box component={Link} to="/" sx={{ display: 'flex', alignItems: 'center', gap: 0.5, textDecoration: 'none', color: 'inherit', mr: 8 }}>
            <IconButton edge="start" color="inherit" aria-label="logo" sx={{ mr: -0.5 }}>
              <LaptopChromebookIcon />
            </IconButton>
            <Typography variant="h6" component="div" sx={{ fontWeight: 700, display: { xs: 'none', sm: 'block' } }}>
              Saathi.AI
            </Typography>
          </Box>

          {/* Desktop Navigation */}
          <Box sx={{ flexGrow: 1, display: { xs: 'none', md: 'flex' }, gap: 0.5 }}>
            {navLinks.map((link) => (
              <Button
                key={link.path}
                component={Link}
                to={link.path}
                startIcon={link.icon}
                sx={{
                  color: isActive(link.path) ? 'primary.main' : 'text.secondary',
                  bgcolor: isActive(link.path) ? 'primary.light' : 'transparent',
                  '&:hover': {
                    bgcolor: isActive(link.path) ? 'primary.light' : 'action.hover',
                  },
                }}
              >
                {link.label}
              </Button>
            ))}
          </Box>

          {/* User Menu */}
          <Box sx={{ display: { xs: 'none', md: 'flex' }, alignItems: 'center', gap: 1 }}>
            <Chip
              avatar={<Avatar sx={{ bgcolor: 'primary.main' }}>{user?.name?.charAt(0) || 'U'}</Avatar>}
              label={user?.name}
              variant="outlined"
              onClick={handleMenuOpen}
              sx={{ cursor: 'pointer' }}
            />
            <Menu
              anchorEl={anchorEl}
              open={Boolean(anchorEl)}
              onClose={handleMenuClose}
              anchorOrigin={{
                vertical: 'bottom',
                horizontal: 'right',
              }}
              transformOrigin={{
                vertical: 'top',
                horizontal: 'right',
              }}
            >
              <MenuItem disabled>
                <ListItemIcon>
                  <AccountCircle fontSize="small" />
                </ListItemIcon>
                <Box>
                  <Typography variant="body2" fontWeight="bold">
                    {user?.name}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {user?.email}
                  </Typography>
                </Box>
              </MenuItem>
              <Divider />
              {import.meta.env.DEV && (
                <MenuItem onClick={handleRoleSwitch}>
                  <ListItemIcon>
                    <SwapHoriz fontSize="small" />
                  </ListItemIcon>
                  Switch Role
                </MenuItem>
              )}
              <MenuItem onClick={handleMenuClose}>
                <ListItemIcon>
                  <Logout fontSize="small" />
                </ListItemIcon>
                Logout
              </MenuItem>
            </Menu>
          </Box>

          {/* Mobile Menu Button */}
          <IconButton
            color="inherit"
            aria-label="open drawer"
            edge="start"
            onClick={() => setMobileOpen(true)}
            sx={{ display: { md: 'none' } }}
          >
            <MenuIcon />
          </IconButton>
        </Toolbar>
      </AppBar>

      {/* Mobile Drawer */}
      <Drawer
        anchor="left"
        open={mobileOpen}
        onClose={() => setMobileOpen(false)}
        ModalProps={{
          keepMounted: true, // Better open performance on mobile.
        }}
      >
        {drawer}
      </Drawer>
    </>
  );
};

export default Navbar;
