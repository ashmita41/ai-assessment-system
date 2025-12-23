/**
 * Student Performance Page
 * 
 * Displays individual student performance across tests:
 * - Test results
 * - Performance trends
 * - Strengths and weaknesses
 * - Improvement suggestions
 */

import { useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { useSearchParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Container,
  Typography,
  Card,
  CardContent,
  Grid,
  CircularProgress,
  Alert,
  Button,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  LinearProgress,
  Divider,
} from '@mui/material';
import {
  ArrowBack as ArrowBackIcon,
  TrendingUp as TrendingUpIcon,
  School as SchoolIcon,
  Assessment as AssessmentIcon,
  CheckCircle as PassIcon,
} from '@mui/icons-material';
import { fetchStudentPerformance } from '../store/slices/evaluationsSlice';

const StudentPerformance = () => {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const studentId = searchParams.get('student_id');

  const {
    studentPerformance,
    studentPerformanceLoading,
    studentPerformanceError,
  } = useSelector((state) => state.evaluations);

  useEffect(() => {
    if (studentId) {
      dispatch(fetchStudentPerformance(studentId));
    }
  }, [dispatch, studentId]);

  if (!studentId) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Alert severity="error">
            No student ID provided. Please enter a student ID.
          </Alert>
          <Button
            startIcon={<ArrowBackIcon />}
            onClick={() => navigate('/tests')}
            sx={{ mt: 2 }}
          >
            Back to Tests
          </Button>
        </Container>
      </Box>
    );
  }

  if (studentPerformanceLoading) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
            <CircularProgress />
          </Box>
        </Container>
      </Box>
    );
  }

  if (studentPerformanceError) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Alert severity="error" sx={{ mb: 2 }}>
            {studentPerformanceError}
          </Alert>
          <Button
            startIcon={<ArrowBackIcon />}
            onClick={() => navigate('/tests')}
          >
            Back to Tests
          </Button>
        </Container>
      </Box>
    );
  }

  if (!studentPerformance) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Alert severity="info">No performance data available for this student.</Alert>
          <Button
            startIcon={<ArrowBackIcon />}
            onClick={() => navigate('/tests')}
            sx={{ mt: 2 }}
          >
            Back to Tests
          </Button>
        </Container>
      </Box>
    );
  }

  const data = studentPerformance;

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
      <Container maxWidth="lg">
        {/* Header */}
        <Box sx={{ mb: 4 }}>
          <Button
            startIcon={<ArrowBackIcon />}
            onClick={() => navigate('/tests')}
            sx={{ mb: 2 }}
          >
            Back to Tests
          </Button>
          <Typography variant="h4" fontWeight="bold" gutterBottom>
            Student Performance - {data.student_id}
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Detailed performance analysis
          </Typography>
        </Box>

        {/* Overview Stats */}
        <Grid container spacing={3} sx={{ mb: 4 }}>
          <Grid item xs={12} sm={6} md={3}>
            <Card>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <AssessmentIcon sx={{ fontSize: 40, color: 'primary.main' }} />
                  <Box>
                    <Typography variant="body2" color="text.secondary">
                      Tests Taken
                    </Typography>
                    <Typography variant="h4" fontWeight="bold">
                      {data.total_tests || 0}
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} sm={6} md={3}>
            <Card>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <SchoolIcon sx={{ fontSize: 40, color: 'success.main' }} />
                  <Box>
                    <Typography variant="body2" color="text.secondary">
                      Average Score
                    </Typography>
                    <Typography variant="h4" fontWeight="bold" color="success.main">
                      {data.average_percentage?.toFixed(1) || 0}%
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} sm={6} md={3}>
            <Card>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <TrendingUpIcon sx={{ fontSize: 40, color: 'info.main' }} />
                  <Box>
                    <Typography variant="body2" color="text.secondary">
                      Best Score
                    </Typography>
                    <Typography variant="h4" fontWeight="bold" color="info.main">
                      {data.best_score?.toFixed(1) || 0}%
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} sm={6} md={3}>
            <Card>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <PassIcon sx={{ fontSize: 40, color: 'warning.main' }} />
                  <Box>
                    <Typography variant="body2" color="text.secondary">
                      Tests Passed
                    </Typography>
                    <Typography variant="h4" fontWeight="bold" color="warning.main">
                      {data.tests_passed || 0}
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        </Grid>

        {/* Test Results */}
        {data.test_results && data.test_results.length > 0 && (
          <Card sx={{ mb: 4 }}>
            <CardContent>
              <Typography variant="h6" fontWeight="bold" gutterBottom>
                Test Results
              </Typography>
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Test ID</TableCell>
                      <TableCell>Subject</TableCell>
                      <TableCell>Score</TableCell>
                      <TableCell>Percentage</TableCell>
                      <TableCell>Status</TableCell>
                      <TableCell>Date</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {data.test_results.map((test, idx) => (
                      <TableRow key={idx} hover>
                        <TableCell>
                          <Typography variant="body2" fontWeight="medium">
                            {test.test_id}
                          </Typography>
                        </TableCell>
                        <TableCell>{test.subject || 'N/A'}</TableCell>
                        <TableCell>
                          {test.total_score?.toFixed(1)} / {test.max_marks}
                        </TableCell>
                        <TableCell>
                          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, width: '150px' }}>
                            <LinearProgress
                              variant="determinate"
                              value={test.percentage || 0}
                              sx={{ flexGrow: 1, height: 8, borderRadius: 4 }}
                              color={
                                test.percentage >= 70
                                  ? 'success'
                                  : test.percentage >= 40
                                  ? 'warning'
                                  : 'error'
                              }
                            />
                            <Typography variant="body2" fontWeight="bold">
                              {test.percentage?.toFixed(0)}%
                            </Typography>
                          </Box>
                        </TableCell>
                        <TableCell>
                          <Chip
                            label={test.status === 'pass' ? 'Pass' : 'Fail'}
                            color={test.status === 'pass' ? 'success' : 'error'}
                            size="small"
                          />
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" color="text.secondary">
                            {test.test_date
                              ? new Date(test.test_date).toLocaleDateString()
                              : 'N/A'}
                          </Typography>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </CardContent>
          </Card>
        )}

        {/* Strengths and Weaknesses */}
        <Grid container spacing={3}>
          {data.strong_areas && data.strong_areas.length > 0 && (
            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography variant="h6" fontWeight="bold" gutterBottom color="success.main">
                    Strengths
                  </Typography>
                  <Divider sx={{ mb: 2 }} />
                  {data.strong_areas.map((area, idx) => (
                    <Box key={idx} sx={{ mb: 2 }}>
                      <Typography variant="body2" fontWeight="medium">
                        {area.topic || area.chapter || `Area ${idx + 1}`}
                      </Typography>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 0.5 }}>
                        <LinearProgress
                          variant="determinate"
                          value={area.score_percentage || 0}
                          sx={{ flexGrow: 1, height: 6, borderRadius: 3 }}
                          color="success"
                        />
                        <Typography variant="caption" color="text.secondary">
                          {area.score_percentage?.toFixed(0)}%
                        </Typography>
                      </Box>
                    </Box>
                  ))}
                </CardContent>
              </Card>
            </Grid>
          )}

          {data.weak_areas && data.weak_areas.length > 0 && (
            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography variant="h6" fontWeight="bold" gutterBottom color="error.main">
                    Areas for Improvement
                  </Typography>
                  <Divider sx={{ mb: 2 }} />
                  {data.weak_areas.map((area, idx) => (
                    <Box key={idx} sx={{ mb: 2 }}>
                      <Typography variant="body2" fontWeight="medium">
                        {area.topic || area.chapter || `Area ${idx + 1}`}
                      </Typography>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 0.5 }}>
                        <LinearProgress
                          variant="determinate"
                          value={area.score_percentage || 0}
                          sx={{ flexGrow: 1, height: 6, borderRadius: 3 }}
                          color="error"
                        />
                        <Typography variant="caption" color="text.secondary">
                          {area.score_percentage?.toFixed(0)}%
                        </Typography>
                      </Box>
                    </Box>
                  ))}
                </CardContent>
              </Card>
            </Grid>
          )}
        </Grid>
      </Container>
    </Box>
  );
};

export default StudentPerformance;

