/**
 * Report Card Page
 * 
 * Comprehensive student report card with AI-generated feedback
 * Shows:
 * - Student information
 * - Overall score and performance
 * - Question-wise detailed analysis
 * - Comprehensive AI feedback (strengths, improvements, recommendations)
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
  Divider,
  Chip,
  LinearProgress,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Paper,
} from '@mui/material';
import {
  ArrowBack as ArrowBackIcon,
  School as SchoolIcon,
  EmojiEvents as TrophyIcon,
  TrendingUp as TrendingUpIcon,
  Lightbulb as LightbulbIcon,
  FavoriteBorder as HeartIcon,
  CheckCircle as CheckIcon,
  Warning as WarningIcon,
} from '@mui/icons-material';
import { teacherAPI } from '../api/endpoints';

const ReportCard = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const submissionId = searchParams.get('submission_id');
  const testId = searchParams.get('test_id');

  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchReportCard = async () => {
      if (!submissionId) {
        setError('No submission ID provided');
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        const response = await teacherAPI.getReportCard(submissionId);
        setReportData(response);
        setError(null);
      } catch (err) {
        setError(err.message || 'Failed to generate report card');
      } finally {
        setLoading(false);
      }
    };

    fetchReportCard();
  }, [submissionId]);

  if (loading) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="md">
          <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '60vh' }}>
            <CircularProgress size={60} />
            <Typography variant="h6" sx={{ mt: 3 }}>
              Generating Comprehensive Report Card...
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
              Our AI is analyzing the performance and preparing detailed feedback
            </Typography>
          </Box>
        </Container>
      </Box>
    );
  }

  if (error || !reportData) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="md">
          <Alert severity="error" sx={{ mb: 2 }}>
            {error || 'Failed to generate report card'}
          </Alert>
          <Button startIcon={<ArrowBackIcon />} onClick={() => navigate(`/evaluation-results?submission_id=${submissionId}&test_id=${testId}`)}>
            Back to Evaluation Results
          </Button>
        </Container>
      </Box>
    );
  }

  // Extract data from the API response
  const reportCardData = reportData?.data || reportData;
  const { student, test, performance, question_wise_analysis, comprehensive_feedback } = reportCardData;
  const passStatus = performance?.percentage >= 40 ? 'Pass' : 'Needs Improvement';
  const passColor = performance?.percentage >= 40 ? 'success.main' : 'warning.main';

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
      <Container maxWidth="md">
        {/* Header */}
        <Button
          startIcon={<ArrowBackIcon />}
          onClick={() => navigate(`/evaluation-results?submission_id=${submissionId}&test_id=${testId}`)}
          sx={{ mb: 3 }}
        >
          Back to Evaluation Results
        </Button>

        {/* Report Card Container */}
        <Paper elevation={3} sx={{ p: 4, mb: 4, border: '2px solid', borderColor: 'primary.main' }}>
          {/* Title Banner */}
          <Box sx={{ textAlign: 'center', mb: 4, pb: 3, borderBottom: '2px solid', borderColor: 'divider' }}>
            <SchoolIcon sx={{ fontSize: 60, color: 'primary.main', mb: 1 }} />
            <Typography variant="h3" fontWeight="bold" color="primary.main" gutterBottom>
              Student Report Card
            </Typography>
            <Typography variant="h6" color="text.secondary">
              {test.subject} - {test.test_name}
            </Typography>
          </Box>

          {/* Student Information */}
          <Card sx={{ mb: 4, bgcolor: 'primary.light' }}>
            <CardContent>
              <Grid container spacing={2}>
                <Grid item xs={12} sm={6}>
                  <Typography variant="body2" sx={{ opacity: 0.8 }}>
                    Student Name
                  </Typography>
                  <Typography variant="h5" fontWeight="bold">
                    {student.name || 'Unknown'}
                  </Typography>
                </Grid>
                <Grid item xs={6} sm={3}>
                  <Typography variant="body2" sx={{ opacity: 0.8 }}>
                    Roll Number
                  </Typography>
                  <Typography variant="h5" fontWeight="bold">
                    {student.roll_number || 'N/A'}
                  </Typography>
                </Grid>
                <Grid item xs={6} sm={3}>
                  <Typography variant="body2" sx={{ opacity: 0.8 }}>
                    Class
                  </Typography>
                  <Typography variant="h5" fontWeight="bold">
                    {student.class_section || 'N/A'}
                  </Typography>
                </Grid>
              </Grid>
            </CardContent>
          </Card>

          {/* Overall Performance */}
          <Box sx={{ textAlign: 'center', mb: 4 }}>
            <TrophyIcon sx={{ fontSize: 80, color: passColor, mb: 2 }} />
            <Typography variant="h4" fontWeight="bold" gutterBottom>
              {performance.total_score} / {performance.total_max_marks}
            </Typography>
            <Typography variant="h3" fontWeight="bold" color={passColor} gutterBottom>
              {performance.percentage.toFixed(1)}%
            </Typography>
            <Chip 
              label={passStatus} 
              color={performance.percentage >= 40 ? 'success' : 'warning'} 
              size="large" 
              sx={{ fontSize: '1.2rem', py: 3, px: 2 }}
            />
          </Box>

          <Divider sx={{ my: 4 }} />

          {/* Comprehensive AI Feedback */}
          {comprehensive_feedback && (
            <Box sx={{ mb: 4 }}>
              <Typography variant="h5" fontWeight="bold" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <HeartIcon color="error" />
                Comprehensive Feedback
              </Typography>

              {/* Overall Performance */}
              <Card sx={{ mb: 3, bgcolor: 'info.light' }}>
                <CardContent>
                  <Typography variant="h6" fontWeight="bold" gutterBottom>
                    Overall Performance
                  </Typography>
                  <Typography variant="body1">
                    {comprehensive_feedback.overall_performance}
                  </Typography>
                </CardContent>
              </Card>

              {/* Strengths */}
              {comprehensive_feedback.strengths && comprehensive_feedback.strengths.length > 0 && (
                <Card sx={{ mb: 3, bgcolor: 'success.light' }}>
                  <CardContent>
                    <Typography variant="h6" fontWeight="bold" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <CheckIcon />
                      Strengths
                    </Typography>
                    <List>
                      {comprehensive_feedback.strengths.map((strength, idx) => (
                        <ListItem key={idx} disableGutters>
                          <ListItemIcon>
                            <CheckIcon color="success" />
                          </ListItemIcon>
                          <ListItemText primary={strength} />
                        </ListItem>
                      ))}
                    </List>
                  </CardContent>
                </Card>
              )}

              {/* Areas for Improvement */}
              {comprehensive_feedback.areas_for_improvement && comprehensive_feedback.areas_for_improvement.length > 0 && (
                <Card sx={{ mb: 3, bgcolor: 'warning.light' }}>
                  <CardContent>
                    <Typography variant="h6" fontWeight="bold" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <TrendingUpIcon />
                      Areas for Improvement
                    </Typography>
                    <List>
                      {comprehensive_feedback.areas_for_improvement.map((area, idx) => (
                        <ListItem key={idx} disableGutters>
                          <ListItemIcon>
                            <WarningIcon color="warning" />
                          </ListItemIcon>
                          <ListItemText primary={area} />
                        </ListItem>
                      ))}
                    </List>
                  </CardContent>
                </Card>
              )}

              {/* Recommendations */}
              {comprehensive_feedback.recommendations && comprehensive_feedback.recommendations.length > 0 && (
                <Card sx={{ mb: 3, bgcolor: 'secondary.light' }}>
                  <CardContent>
                    <Typography variant="h6" fontWeight="bold" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <LightbulbIcon />
                      Recommendations
                    </Typography>
                    <List>
                      {comprehensive_feedback.recommendations.map((rec, idx) => (
                        <ListItem key={idx} disableGutters>
                          <ListItemIcon>
                            <LightbulbIcon color="secondary" />
                          </ListItemIcon>
                          <ListItemText primary={rec} />
                        </ListItem>
                      ))}
                    </List>
                  </CardContent>
                </Card>
              )}

              {/* Encouragement */}
              {comprehensive_feedback.encouragement && (
                <Card sx={{ bgcolor: 'error.light' }}>
                  <CardContent>
                    <Typography variant="h6" fontWeight="bold" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <HeartIcon />
                      Encouragement
                    </Typography>
                    <Typography variant="body1" sx={{ fontStyle: 'italic', fontSize: '1.1rem' }}>
                      "{comprehensive_feedback.encouragement}"
                    </Typography>
                  </CardContent>
                </Card>
              )}
            </Box>
          )}

          <Divider sx={{ my: 4 }} />

          {/* Question-wise Analysis */}
          <Box>
            <Typography variant="h5" fontWeight="bold" gutterBottom>
              Question-wise Analysis
            </Typography>
            {question_wise_analysis.map((q) => (
              <Card key={q.question_number} sx={{ mb: 2 }}>
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                    <Typography variant="h6" fontWeight="bold">
                      Question {q.question_number}
                    </Typography>
                    <Chip
                      label={`${q.score}/${q.max_marks}`}
                      color={q.percentage >= 70 ? 'success' : q.percentage >= 40 ? 'warning' : 'error'}
                      size="small"
                    />
                  </Box>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                    {q.question}
                  </Typography>
                  <LinearProgress
                    variant="determinate"
                    value={q.percentage}
                    sx={{ height: 10, borderRadius: 5, mb: 2 }}
                    color={q.percentage >= 70 ? 'success' : q.percentage >= 40 ? 'warning' : 'error'}
                  />
                  <Typography variant="body2">
                    <strong>Feedback:</strong> {q.feedback}
                  </Typography>
                </CardContent>
              </Card>
            ))}
          </Box>

          {/* Footer */}
          <Box sx={{ textAlign: 'center', mt: 4, pt: 3, borderTop: '2px solid', borderColor: 'divider' }}>
            <Typography variant="body2" color="text.secondary">
              Generated by AI Assessment System on {new Date(reportCardData.generated_at || reportData.timestamp).toLocaleString()}
            </Typography>
          </Box>
        </Paper>
      </Container>
    </Box>
  );
};

export default ReportCard;

