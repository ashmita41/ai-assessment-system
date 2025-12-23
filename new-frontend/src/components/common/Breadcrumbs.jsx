/**
 * Breadcrumb Navigation Component
 * 
 * Displays breadcrumb trail for easy navigation
 */

import { Breadcrumbs as MuiBreadcrumbs, Link, Typography } from '@mui/material';
import { useNavigate, useLocation } from 'react-router-dom';
import NavigateNextIcon from '@mui/icons-material/NavigateNext';

const BreadcrumbsNav = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const pathMap = {
    '/': 'Dashboard',
    '/tests': 'Tests',
    '/upload': 'Upload',
    '/evaluations': 'Evaluations',
    '/processing': 'Processing',
    '/evaluation-results': 'Evaluation Results',
    '/report-card': 'Report Card',
    '/class-performance': 'Class Performance',
    '/student-performance': 'Student Performance',
    '/submissions': 'Submissions',
    '/analytics': 'Analytics',
    '/results': 'Results',
    '/history': 'History',
  };

  const pathnames = location.pathname.split('/').filter((x) => x);

  // Don't show breadcrumbs on dashboard
  if (pathnames.length === 0) {
    return null;
  }

  return (
    <MuiBreadcrumbs 
      separator={<NavigateNextIcon fontSize="small" />}
      sx={{ mb: 2 }}
      aria-label="breadcrumb"
    >
      <Link
        underline="hover"
        color="inherit"
        onClick={() => navigate('/')}
        sx={{ cursor: 'pointer', '&:hover': { color: 'primary.main' } }}
      >
        Home
      </Link>
      {pathnames.map((value, index) => {
        const to = `/${pathnames.slice(0, index + 1).join('/')}`;
        const isLast = index === pathnames.length - 1;

        return isLast ? (
          <Typography color="text.primary" fontWeight="medium" key={to}>
            {pathMap[to] || value.charAt(0).toUpperCase() + value.slice(1)}
          </Typography>
        ) : (
          <Link
            underline="hover"
            color="inherit"
            onClick={() => navigate(to)}
            key={to}
            sx={{ cursor: 'pointer', '&:hover': { color: 'primary.main' } }}
          >
            {pathMap[to] || value.charAt(0).toUpperCase() + value.slice(1)}
          </Link>
        );
      })}
    </MuiBreadcrumbs>
  );
};

export default BreadcrumbsNav;

