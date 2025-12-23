/**
 * Dashboard Page with Material UI
 * 
 * Role-based dashboard using MUI components
 */

import { useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { Link } from 'react-router-dom';
import {
  Box,
  Container,
  Typography,
  Grid,
  Card,
  CardContent,
  CardActions,
  Button,
  CircularProgress,
  Alert,
  Avatar,
  Chip,
} from '@mui/material';
import {
  Assignment as AssignmentIcon,
  PendingActions as PendingIcon,
  Description as DescriptionIcon,
  Assessment as AssessmentIcon,
  AssignmentInd as ReviewIcon,
  Upload as UploadIcon,
  Analytics as AnalyticsIcon,
  History as HistoryIcon,
} from '@mui/icons-material';
import { fetchTeacherStats, fetchStudentDashboard } from '../store/slices/dashboardSlice';

const Dashboard = () => {
  const dispatch = useDispatch();
  const { user } = useSelector((state) => state.auth);
  const {
    teacherStats,
    teacherStatsLoading,
    teacherStatsError,
    studentData,
    studentDataLoading,
    studentDataError,
  } = useSelector((state) => state.dashboard);

  useEffect(() => {
    if (user?.role === 'teacher') {
      dispatch(fetchTeacherStats());
    } else if (user?.role === 'student') {
      dispatch(fetchStudentDashboard(user.id));
    }
  }, [dispatch, user]);

  // Teacher Dashboard
  if (user?.role === 'teacher') {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          {/* Header */}
          <Box sx={{ mb: 4 }}>
            <Typography variant="h4" fontWeight="bold" gutterBottom>
              Teacher Dashboard
            </Typography>
            <Typography variant="body1" color="text.secondary">
              Overview of your assessments and reviews
            </Typography>
          </Box>

          {/* Loading State */}
          {teacherStatsLoading && (
            <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
              <CircularProgress />
            </Box>
          )}

          {/* Error State */}
          {teacherStatsError && (
            <Alert severity="error" sx={{ mb: 3 }}>
              {teacherStatsError}
            </Alert>
          )}

          {/* Stats Cards */}
          {teacherStats && (
            <Grid container spacing={3} sx={{ mb: 4 }}>
              <Grid item xs={12} sm={6} md={3}>
                <Card>
                  <CardContent>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <Box>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                          Total Tests
                        </Typography>
                        <Typography variant="h4" fontWeight="bold">
                          {teacherStats.total_tests || 0}
                        </Typography>
                      </Box>
                      <Avatar sx={{ bgcolor: 'primary.light', width: 56, height: 56 }}>
                        <AssignmentIcon />
                      </Avatar>
                    </Box>
                  </CardContent>
                </Card>
              </Grid>

              <Grid item xs={12} sm={6} md={3}>
                <Card>
                  <CardContent>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <Box>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                          Pending Reviews
                        </Typography>
                        <Typography variant="h4" fontWeight="bold">
                          {teacherStats.pending_reviews || 0}
                        </Typography>
                      </Box>
                      <Avatar sx={{ bgcolor: 'warning.light', width: 56, height: 56 }}>
                        <PendingIcon />
                      </Avatar>
                    </Box>
                  </CardContent>
                </Card>
              </Grid>

              <Grid item xs={12} sm={6} md={3}>
                <Card>
                  <CardContent>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <Box>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                          Total Submissions
                        </Typography>
                        <Typography variant="h4" fontWeight="bold">
                          {teacherStats.total_submissions || 0}
                        </Typography>
                      </Box>
                      <Avatar sx={{ bgcolor: 'success.light', width: 56, height: 56 }}>
                        <DescriptionIcon />
                      </Avatar>
                    </Box>
                  </CardContent>
                </Card>
              </Grid>

              <Grid item xs={12} sm={6} md={3}>
                <Card>
                  <CardContent>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <Box>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                          Average Score
                        </Typography>
                        <Typography variant="h4" fontWeight="bold">
                          {teacherStats.average_score
                            ? `${teacherStats.average_score.toFixed(1)}%`
                            : 'N/A'}
                        </Typography>
                      </Box>
                      <Avatar sx={{ bgcolor: 'info.light', width: 56, height: 56 }}>
                        <AssessmentIcon />
                      </Avatar>
                    </Box>
                  </CardContent>
                </Card>
              </Grid>
            </Grid>
          )}

          {/* Quick Actions */}
          <Grid container spacing={3}>
            {/* Test Management - Primary Action */}
            <Grid item xs={12} md={6}>
              <Card sx={{ height: '100%', '&:hover': { boxShadow: 6 }, transition: 'box-shadow 0.3s', border: '2px solid', borderColor: 'primary.main' }}>
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
                    <Avatar sx={{ bgcolor: 'primary.main', width: 56, height: 56 }}>
                      <AssignmentIcon />
                    </Avatar>
                    <Box>
                      <Typography variant="h5" fontWeight="bold">
                        Test Management
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Complete workflow: Create tests, upload materials, view analytics
                      </Typography>
                    </Box>
                  </Box>
                </CardContent>
                <CardActions>
                  <Button component={Link} to="/tests" fullWidth variant="contained" size="large">
                    Manage Tests
                  </Button>
                </CardActions>
              </Card>
            </Grid>

            {/* Evaluations */}
            <Grid item xs={12} md={6}>
              <Card sx={{ height: '100%', '&:hover': { boxShadow: 4 }, transition: 'box-shadow 0.3s' }}>
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
                    <Avatar sx={{ bgcolor: 'warning.light', width: 48, height: 48 }}>
                      <ReviewIcon />
                    </Avatar>
                    <Box>
                      <Typography variant="h6" fontWeight="bold">
                        Evaluations
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Review AI-marked answers that need attention
                      </Typography>
                    </Box>
                  </Box>
                </CardContent>
                <CardActions>
                  <Button component={Link} to="/evaluations" fullWidth variant="contained">
                    Review Now
                  </Button>
                </CardActions>
              </Card>
            </Grid>
          </Grid>
        </Container>
      </Box>
    );
  }

  // Student Dashboard
  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
      <Container maxWidth="lg">
        {/* Header */}
        <Box sx={{ mb: 4 }}>
          <Typography variant="h4" fontWeight="bold" gutterBottom>
            Student Dashboard
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Your performance and test results
          </Typography>
        </Box>

        {/* Loading State */}
        {studentDataLoading && (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
            <CircularProgress />
          </Box>
        )}

        {/* Error State */}
        {studentDataError && (
          <Alert severity="error" sx={{ mb: 3 }}>
            {studentDataError}
          </Alert>
        )}

        {/* Student Stats */}
        {studentData && (
          <Grid container spacing={3} sx={{ mb: 4 }}>
            <Grid item xs={12} sm={4}>
              <Card>
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <Box>
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Available Tests
                      </Typography>
                      <Typography variant="h4" fontWeight="bold">
                        {studentData.availableTests?.length || 0}
                      </Typography>
                    </Box>
                    <Avatar sx={{ bgcolor: 'primary.light', width: 56, height: 56 }}>
                      <AssignmentIcon />
                    </Avatar>
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} sm={4}>
              <Card>
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <Box>
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Recent Tests
                      </Typography>
                      <Typography variant="h4" fontWeight="bold">
                        {studentData.recentHistory?.length || 0}
                      </Typography>
                    </Box>
                    <Avatar sx={{ bgcolor: 'success.light', width: 56, height: 56 }}>
                      <HistoryIcon />
                    </Avatar>
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} sm={4}>
              <Card>
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <Box>
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Average Score
                      </Typography>
                      <Typography variant="h4" fontWeight="bold">
                        {studentData.recentHistory?.length > 0
                          ? `${(
                              studentData.recentHistory.reduce(
                                (sum, test) => sum + (test.percentage || 0),
                                0
                              ) / studentData.recentHistory.length
                            ).toFixed(1)}%`
                          : 'N/A'}
                      </Typography>
                    </Box>
                    <Avatar sx={{ bgcolor: 'info.light', width: 56, height: 56 }}>
                      <AssessmentIcon />
                    </Avatar>
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        )}

        {/* Quick Actions */}
        <Grid container spacing={3}>
          <Grid item xs={12} md={6}>
            <Card sx={{ height: '100%', '&:hover': { boxShadow: 4 }, transition: 'box-shadow 0.3s' }}>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
                  <Avatar sx={{ bgcolor: 'primary.light', width: 48, height: 48 }}>
                    <DescriptionIcon />
                  </Avatar>
                  <Box>
                    <Typography variant="h6" fontWeight="bold">
                      My Results
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      View all test results
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
              <CardActions>
                <Button component={Link} to="/results" fullWidth variant="contained">
                  View Results
                </Button>
              </CardActions>
            </Card>
          </Grid>

          <Grid item xs={12} md={6}>
            <Card sx={{ height: '100%', '&:hover': { boxShadow: 4 }, transition: 'box-shadow 0.3s' }}>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
                  <Avatar sx={{ bgcolor: 'success.light', width: 48, height: 48 }}>
                    <HistoryIcon />
                  </Avatar>
                  <Box>
                    <Typography variant="h6" fontWeight="bold">
                      Performance History
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Track your progress over time
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
              <CardActions>
                <Button component={Link} to="/history" fullWidth variant="contained">
                  View History
                </Button>
              </CardActions>
            </Card>
          </Grid>
        </Grid>
      </Container>
    </Box>
  );
};

export default Dashboard;
