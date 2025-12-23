/**
 * Class Performance Page
 * 
 * Displays class-level analytics for a specific test:
 * - Average score, pass rate
 * - Score distribution
 * - Question-wise performance
 * - Top performers
 */

import { useEffect, useState } from 'react';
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
  IconButton,
} from '@mui/material';
import {
  ArrowBack as ArrowBackIcon,
  TrendingUp as TrendingUpIcon,
  TrendingDown as TrendingDownIcon,
  School as SchoolIcon,
  Assessment as AssessmentIcon,
  CheckCircle as PassIcon,
  Cancel as FailIcon,
} from '@mui/icons-material';
import { fetchClassPerformance } from '../store/slices/evaluationsSlice';

const ClassPerformance = () => {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const testId = searchParams.get('test_id');

  const {
    classPerformance,
    classPerformanceLoading,
    classPerformanceError,
  } = useSelector((state) => state.evaluations);

  useEffect(() => {
    if (testId) {
      dispatch(fetchClassPerformance(testId));
    }
  }, [dispatch, testId]);

  if (!testId) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Alert severity="error">
            No test ID provided. Please select a test from the Tests page.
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

  if (classPerformanceLoading) {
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

  if (classPerformanceError) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Alert severity="error" sx={{ mb: 2 }}>
            {classPerformanceError}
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

  if (!classPerformance) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Alert severity="info">No performance data available for this test.</Alert>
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

  const data = classPerformance;
  const passPercentage = data.total_students
    ? ((data.students_passed / data.total_students) * 100).toFixed(1)
    : 0;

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
            Class Performance - {data.test_id}
          </Typography>
          <Typography variant="body1" color="text.secondary">
            {data.subject || 'Subject'} | Total Students: {data.total_students}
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
                      Average Score
                    </Typography>
                    <Typography variant="h4" fontWeight="bold">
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
                  <PassIcon sx={{ fontSize: 40, color: 'success.main' }} />
                  <Box>
                    <Typography variant="body2" color="text.secondary">
                      Pass Rate
                    </Typography>
                    <Typography variant="h4" fontWeight="bold" color="success.main">
                      {passPercentage}%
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
                      Highest Score
                    </Typography>
                    <Typography variant="h4" fontWeight="bold" color="info.main">
                      {data.highest_score?.toFixed(1) || 0}%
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
                  <TrendingDownIcon sx={{ fontSize: 40, color: 'warning.main' }} />
                  <Box>
                    <Typography variant="body2" color="text.secondary">
                      Lowest Score
                    </Typography>
                    <Typography variant="h4" fontWeight="bold" color="warning.main">
                      {data.lowest_score?.toFixed(1) || 0}%
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        </Grid>

        {/* Question-wise Performance */}
        {data.question_wise_stats && data.question_wise_stats.length > 0 && (
          <Card sx={{ mb: 4 }}>
            <CardContent>
              <Typography variant="h6" fontWeight="bold" gutterBottom>
                Question-wise Performance
              </Typography>
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Question</TableCell>
                      <TableCell>Average Score</TableCell>
                      <TableCell>Performance</TableCell>
                      <TableCell>Difficulty</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {data.question_wise_stats.map((q, idx) => {
                      const avgPercentage = q.max_marks
                        ? (q.average_score / q.max_marks) * 100
                        : 0;
                      return (
                        <TableRow key={idx} hover>
                          <TableCell>
                            <Typography variant="body2" fontWeight="medium">
                              Question {q.question_number}
                            </Typography>
                          </TableCell>
                          <TableCell>
                            {q.average_score?.toFixed(1)} / {q.max_marks}
                          </TableCell>
                          <TableCell>
                            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, width: '200px' }}>
                              <LinearProgress
                                variant="determinate"
                                value={avgPercentage}
                                sx={{ flexGrow: 1, height: 8, borderRadius: 4 }}
                                color={
                                  avgPercentage >= 70
                                    ? 'success'
                                    : avgPercentage >= 40
                                    ? 'warning'
                                    : 'error'
                                }
                              />
                              <Typography variant="body2" fontWeight="bold">
                                {avgPercentage.toFixed(0)}%
                              </Typography>
                            </Box>
                          </TableCell>
                          <TableCell>
                            <Chip
                              label={
                                avgPercentage >= 70
                                  ? 'Easy'
                                  : avgPercentage >= 40
                                  ? 'Medium'
                                  : 'Hard'
                              }
                              color={
                                avgPercentage >= 70
                                  ? 'success'
                                  : avgPercentage >= 40
                                  ? 'warning'
                                  : 'error'
                              }
                              size="small"
                            />
                          </TableCell>
                        </TableRow>
                      );
                    })}
                  </TableBody>
                </Table>
              </TableContainer>
            </CardContent>
          </Card>
        )}

        {/* Top Performers */}
        {data.top_performers && data.top_performers.length > 0 && (
          <Card>
            <CardContent>
              <Typography variant="h6" fontWeight="bold" gutterBottom>
                Top Performers
              </Typography>
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Rank</TableCell>
                      <TableCell>Student ID</TableCell>
                      <TableCell>Score</TableCell>
                      <TableCell>Percentage</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {data.top_performers.map((student, idx) => (
                      <TableRow key={idx} hover>
                        <TableCell>
                          <Chip
                            label={`#${idx + 1}`}
                            color={idx === 0 ? 'primary' : 'default'}
                            size="small"
                          />
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" fontWeight="medium">
                            {student.student_id}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          {student.total_score?.toFixed(1)} / {student.max_marks}
                        </TableCell>
                        <TableCell>
                          <Typography
                            variant="body2"
                            fontWeight="bold"
                            color={student.percentage >= 70 ? 'success.main' : 'text.primary'}
                          >
                            {student.percentage?.toFixed(1)}%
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
      </Container>
    </Box>
  );
};

export default ClassPerformance;

