/**
 * Student Results Page
 * 
 * Displays student cards for a submission (when multiple students are in one submission)
 * Shows each student's name, roll number, score, and percentage
 * Clicking on a student card navigates to their report card
 */

import { useEffect, useState } from 'react';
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
  Chip,
  Avatar,
} from '@mui/material';
import {
  ArrowBack as ArrowBackIcon,
  School as SchoolIcon,
  Person as PersonIcon,
  EmojiEvents as TrophyIcon,
} from '@mui/icons-material';
import { teacherAPI } from '../api/endpoints';

const StudentResults = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const submissionId = searchParams.get('submission_id');
  const testId = searchParams.get('test_id');

  const [studentsData, setStudentsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchStudents = async () => {
      if (!submissionId) {
        setError('No submission ID provided');
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        const response = await teacherAPI.getSubmissionStudents(submissionId);
        const data = response.data || response;
        setStudentsData(data);
        setError(null);
      } catch (err) {
        setError(err.message || 'Failed to fetch student results');
      } finally {
        setLoading(false);
      }
    };

    fetchStudents();
  }, [submissionId]);

  const handleStudentClick = (studentSubmissionId) => {
    navigate(`/report-card?submission_id=${studentSubmissionId}&test_id=${testId}`);
  };

  if (!submissionId) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Alert severity="error">
            No submission ID provided. Please go back and try again.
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

  if (loading) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '60vh' }}>
            <CircularProgress size={60} />
            <Typography variant="h6" sx={{ mt: 3 }}>
              Loading Student Results...
            </Typography>
          </Box>
        </Container>
      </Box>
    );
  }

  if (error || !studentsData) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Alert severity="error" sx={{ mb: 2 }}>
            {error || 'Failed to load student results'}
          </Alert>
          <Button startIcon={<ArrowBackIcon />} onClick={() => navigate(`/evaluation-results?submission_id=${submissionId}&test_id=${testId}`)}>
            Back to Evaluation Results
          </Button>
        </Container>
      </Box>
    );
  }

  const students = studentsData.students || [];

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
      <Container maxWidth="lg">
        {/* Header */}
        <Box sx={{ mb: 4 }}>
          <Button
            startIcon={<ArrowBackIcon />}
            onClick={() => navigate(`/evaluation-results?submission_id=${submissionId}&test_id=${testId}`)}
            sx={{ mb: 2 }}
          >
            Back to Evaluation Results
          </Button>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <SchoolIcon sx={{ fontSize: 40, color: 'primary.main' }} />
            <Box>
              <Typography variant="h4" fontWeight="bold">
                Student Results
              </Typography>
              <Typography variant="body1" color="text.secondary">
                {students.length} Student{students.length !== 1 ? 's' : ''} | Submission: {submissionId}
              </Typography>
            </Box>
          </Box>
        </Box>

        {/* Student Cards */}
        {students.length === 0 ? (
          <Alert severity="info">
            No students found for this submission.
          </Alert>
        ) : (
          <Grid container spacing={3}>
            {students.map((student) => {
              const percentage = student.percentage || (student.max_marks > 0 ? (student.total_score / student.max_marks) * 100 : 0);
              const passStatus = percentage >= 40 ? 'Pass' : 'Needs Improvement';
              const passColor = percentage >= 40 ? 'success' : 'warning';
              const scoreColor = percentage >= 70 ? 'success.main' : percentage >= 40 ? 'warning.main' : 'error.main';

              return (
                <Grid item xs={12} sm={6} md={4} key={student.submission_id}>
                  <Card
                    sx={{
                      height: '100%',
                      cursor: 'pointer',
                      transition: 'transform 0.2s, box-shadow 0.2s',
                      '&:hover': {
                        transform: 'translateY(-4px)',
                        boxShadow: 6,
                      },
                    }}
                    onClick={() => handleStudentClick(student.submission_id)}
                  >
                    <CardContent>
                      {/* Student Avatar and Name */}
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
                        <Avatar sx={{ bgcolor: 'primary.main', width: 56, height: 56 }}>
                          <PersonIcon />
                        </Avatar>
                        <Box sx={{ flexGrow: 1 }}>
                          <Typography variant="h6" fontWeight="bold">
                            {student.student_name || 'Unknown Student'}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            Roll: {student.roll_number || 'N/A'}
                          </Typography>
                          {student.class_section && (
                            <Typography variant="body2" color="text.secondary">
                              Class: {student.class_section}
                            </Typography>
                          )}
                        </Box>
                      </Box>

                      <Box sx={{ borderTop: 1, borderColor: 'divider', pt: 2, mt: 2 }}>
                        {/* Score Display */}
                        <Box sx={{ textAlign: 'center', mb: 2 }}>
                          <Box sx={{ display: 'flex', alignItems: 'baseline', justifyContent: 'center', gap: 1 }}>
                            <TrophyIcon sx={{ fontSize: 32, color: scoreColor }} />
                            <Typography variant="h4" fontWeight="bold" color={scoreColor}>
                              {percentage.toFixed(1)}%
                            </Typography>
                          </Box>
                          <Typography variant="body1" color="text.secondary" sx={{ mt: 1 }}>
                            {student.total_score?.toFixed(1) || 0} / {student.max_marks || 0} marks
                          </Typography>
                          <Chip
                            label={passStatus}
                            color={passColor}
                            size="small"
                            sx={{ mt: 1 }}
                          />
                        </Box>

                        {/* Click to View Text */}
                        <Box sx={{ textAlign: 'center', mt: 2 }}>
                          <Typography variant="body2" color="primary.main" sx={{ fontWeight: 'medium' }}>
                            Click to view full report card →
                          </Typography>
                        </Box>
                      </Box>
                    </CardContent>
                  </Card>
                </Grid>
              );
            })}
          </Grid>
        )}
      </Container>
    </Box>
  );
};

export default StudentResults;

