/**
 * Evaluation Results Page
 * 
 * Shows comprehensive evaluation results after submission processing:
 * - Loading state while processing
 * - Flagged answers review (if any)
 * - All students' marks
 * - Average marks and statistics
 * - Question-wise performance
 */

import { useEffect, useState, useRef } from 'react';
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
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Divider,
  TextField,
} from '@mui/material';
import {
  ArrowBack as ArrowBackIcon,
  CheckCircle as CompletedIcon,
  Check as CheckIcon,
  HourglassEmpty as ProcessingIcon,
  School as SchoolIcon,
  Assessment as AssessmentIcon,
  Warning as WarningIcon,
  Edit as EditIcon,
} from '@mui/icons-material';
import { processingAPI, teacherAPI } from '../api/endpoints';

const EvaluationResults = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const submissionId = searchParams.get('submission_id');
  const testId = searchParams.get('test_id');

  // Use ref to track completion without triggering re-renders
  const isCompleteRef = useRef(false);
  const redirectInitiatedRef = useRef(false);

  // State
  const [processingStatus, setProcessingStatus] = useState(null);
  const [evaluationData, setEvaluationData] = useState(null);
  const [error, setError] = useState(null);
  const [redirecting, setRedirecting] = useState(false);
  const [redirectCountdown, setRedirectCountdown] = useState(3);

  // Review dialog state
  const [reviewDialogOpen, setReviewDialogOpen] = useState(false);
  const [selectedAnswer, setSelectedAnswer] = useState(null);
  const [newScore, setNewScore] = useState('');
  const [teacherComment, setTeacherComment] = useState('');
  const [overriding, setOverriding] = useState(false);

  // Check if evaluation is complete or failed
  const evaluationIsComplete = processingStatus?.status === 'completed';
  const processingFailed = processingStatus?.status === 'failed';

  // Poll processing status until complete or failed
  useEffect(() => {
    if (!submissionId) return;
    
    let intervalId = null;
    let isMounted = true;

    const fetchStatus = async () => {
      // Stop polling if already complete or failed
      if (isCompleteRef.current || !isMounted) return;

      try {
        const response = await processingAPI.getProcessingStatus(submissionId);
        if (!isMounted) return;
        
        // Extract data from axios response
        const statusData = response.data || response;
        setProcessingStatus(statusData);
        
        // Mark as complete and stop polling on 'completed' or 'failed'
        if (statusData.status === 'completed' || statusData.status === 'failed') {
          isCompleteRef.current = true;
          console.log(`✓ Processing ${statusData.status}, stopping poll`);
          if (intervalId) {
            clearInterval(intervalId);
            intervalId = null;
          }
        }
        setError(null);
      } catch (err) {
        if (!isMounted) return;
        console.error('Error fetching status:', err);
        // Don't set error on every poll failure, just log it
        // Only stop polling after multiple failures
      }
    };

    // Initial fetch
    fetchStatus();

    // Set up polling with 10 second interval (reduced frequency)
    intervalId = setInterval(fetchStatus, 10000);
      
    return () => {
      isMounted = false;
      if (intervalId) {
        clearInterval(intervalId);
        console.log('✓ Polling cleanup');
      }
    };
  }, [submissionId]);

  // Redirect to report-card when status becomes "completed"
  useEffect(() => {
    if (!evaluationIsComplete || !submissionId || !testId || redirectInitiatedRef.current) return;

    // Mark redirect as initiated to prevent multiple redirects
    redirectInitiatedRef.current = true;
    setRedirecting(true);
    setRedirectCountdown(3);

    console.log('✓ Processing completed! Redirecting to report card...');

    // Countdown timer
    const countdownInterval = setInterval(() => {
      setRedirectCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(countdownInterval);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    // Redirect after 3 seconds
    const redirectTimer = setTimeout(() => {
      console.log('🚀 Redirecting to report card...');
      navigate(`/report-card?submission_id=${submissionId}&test_id=${testId}`);
    }, 3000);

    return () => {
      clearTimeout(redirectTimer);
      clearInterval(countdownInterval);
    };
  }, [evaluationIsComplete, submissionId, testId, navigate]);

  // Note: Class performance can be viewed by clicking "View Full Class Performance" button

  const handleReviewAnswer = (answer) => {
    setSelectedAnswer(answer);
    setNewScore(answer.ai_score?.toString() || '0');
    setTeacherComment('');
    setReviewDialogOpen(true);
  };

  const handleSubmitOverride = async () => {
    if (!selectedAnswer || !evaluationData) return;

    try {
      setOverriding(true);
      await teacherAPI.overrideScore({
        evaluation_id: evaluationData.evaluation_id,
        question_number: selectedAnswer.question_number,
        new_score: parseFloat(newScore),
        teacher_comment: teacherComment || 'Score adjusted after review',
        teacher_id: 'teacher_001', // TODO: Get from auth
        override_reason: 'teacher_review',
      });

      // Refresh evaluation data
      const response = await teacherAPI.getEvaluationResults(submissionId);
      setEvaluationData(response);
      
      setReviewDialogOpen(false);
      alert('Score updated successfully!');
    } catch (err) {
      alert('Failed to update score: ' + (err.message || 'Unknown error'));
    } finally {
      setOverriding(false);
    }
  };

  if (!submissionId) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Alert severity="error">
            No submission ID provided. Please upload a submission first.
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

  // Failed State
  if (processingFailed) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Box sx={{ mb: 4 }}>
            <Button
              startIcon={<ArrowBackIcon />}
              onClick={() => navigate('/tests')}
              sx={{ mb: 2 }}
            >
              Back to Tests
            </Button>
          </Box>
          <Alert severity="error" sx={{ mb: 3 }}>
            <Typography variant="h6" gutterBottom>Processing Failed</Typography>
            <Typography variant="body2">
              {processingStatus?.message || 'An error occurred during processing.'}
            </Typography>
          </Alert>
          <Card>
            <CardContent>
              <Typography variant="body1" gutterBottom>
                Submission ID: <strong>{submissionId}</strong>
              </Typography>
              <Typography variant="body2" color="text.secondary" gutterBottom>
                The submission could not be processed. Please try re-uploading or contact support.
              </Typography>
              <Box sx={{ mt: 3, display: 'flex', gap: 2 }}>
                <Button variant="contained" onClick={() => navigate('/upload')}>
                  Upload Again
                </Button>
                <Button variant="outlined" onClick={() => navigate('/tests')}>
                  View Tests
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Container>
      </Box>
    );
  }

  // Loading/Processing State
  if (!evaluationIsComplete) {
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
              Evaluation in Progress
            </Typography>
            <Typography variant="body1" color="text.secondary">
              Submission ID: {submissionId}
            </Typography>
          </Box>

          {/* Processing Card - Simple, no progress bar */}
          <Card elevation={3}>
            <CardContent>
              <Box sx={{ textAlign: 'center', py: 8 }}>
                <Box sx={{ mb: 4 }}>
                  <CircularProgress size={80} thickness={4} />
                </Box>
                <Typography variant="h5" fontWeight="bold" gutterBottom color="primary">
                  🔄 Processing Your Submission
                </Typography>
                <Typography variant="h6" color="text.secondary" sx={{ mb: 4, maxWidth: 600, mx: 'auto' }}>
                  Please wait while we analyze the answers and generate comprehensive feedback...
                </Typography>

                {/* Simple Status Message */}
                {processingStatus?.message && (
                  <Chip 
                    label={processingStatus.message} 
                    color="primary" 
                    variant="outlined"
                    sx={{ fontSize: '0.95rem', py: 2, px: 1 }}
                  />
                )}

                {/* Estimated Time */}
                <Typography variant="body2" color="text.secondary" sx={{ mt: 4, fontStyle: 'italic' }}>
                  ⏱️ Estimated time: 1-2 minutes
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Container>
      </Box>
    );
  }

  // Evaluation Complete - Show redirecting UI when status is completed
  if (evaluationIsComplete && redirecting) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Card elevation={3}>
            <CardContent>
              <Box sx={{ textAlign: 'center', py: 8 }}>
                <CompletedIcon sx={{ fontSize: 100, color: 'success.main', mb: 3 }} />
                <Typography variant="h4" fontWeight="bold" color="success.main" gutterBottom>
                  ✅ Evaluation Complete!
                </Typography>
                <Typography variant="h6" color="text.secondary" sx={{ mb: 4 }}>
                  Your submission has been processed successfully.
                </Typography>
                <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 2 }}>
                  <CircularProgress size={40} sx={{ mt: 2 }} />
                  <Typography variant="h5" color="primary.main" sx={{ mt: 2 }}>
                    Redirecting to report card in {redirectCountdown}...
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Please wait while we prepare your results
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Container>
      </Box>
    );
  }

  // Error State
  if (error) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
          <Button startIcon={<ArrowBackIcon />} onClick={() => navigate('/tests')}>
            Back to Tests
          </Button>
        </Container>
      </Box>
    );
  }

  // No evaluation data
  if (!evaluationData) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Alert severity="info" sx={{ mb: 2 }}>
            No evaluation data found for this submission.
          </Alert>
          <Button startIcon={<ArrowBackIcon />} onClick={() => navigate('/tests')}>
            Back to Tests
          </Button>
        </Container>
      </Box>
    );
  }

  // Results State
  const flaggedAnswers = evaluationData.answer_evaluations?.filter(
    (ans) => evaluationData.flagged_answers?.includes(ans.question_number)
  ) || [];

  return (
    <Box 
      sx={{ 
        minHeight: '100vh', 
        bgcolor: 'background.default', 
        py: 4,
        animation: 'fadeIn 0.5s ease-in',
        '@keyframes fadeIn': {
          from: { opacity: 0, transform: 'translateY(20px)' },
          to: { opacity: 1, transform: 'translateY(0)' }
        }
      }}
    >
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
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <CompletedIcon sx={{ fontSize: 40, color: 'success.main' }} />
            <Box>
              <Typography variant="h4" fontWeight="bold">
                Evaluation Complete!
              </Typography>
              <Typography variant="body1" color="text.secondary">
                Test: {testId} | Submission: {submissionId}
              </Typography>
            </Box>
          </Box>
        </Box>

        {/* Flagged Answers for Review */}
        {evaluationData.needs_teacher_review && flaggedAnswers.length > 0 && (
          <Alert severity="warning" icon={<WarningIcon />} sx={{ mb: 4 }}>
            <Typography variant="subtitle1" fontWeight="bold" gutterBottom>
              ⚠️ {flaggedAnswers.length} Answer(s) Need Your Review
            </Typography>
            <Typography variant="body2">
              Please review and update marks for flagged answers before viewing final results.
            </Typography>
          </Alert>
        )}

        {/* Overall Statistics */}
        <Grid container spacing={3} sx={{ mb: 4 }}>
          <Grid item xs={12} sm={6} md={3}>
            <Card>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <SchoolIcon sx={{ fontSize: 40, color: 'primary.main' }} />
                  <Box>
                    <Typography variant="body2" color="text.secondary">
                      Total Score
                    </Typography>
                    <Typography variant="h5" fontWeight="bold">
                      {evaluationData.total_final_score?.toFixed(1)} / {evaluationData.total_max_marks}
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
                  <AssessmentIcon sx={{ fontSize: 40, color: 'success.main' }} />
                  <Box>
                    <Typography variant="body2" color="text.secondary">
                      Percentage
                    </Typography>
                    <Typography variant="h5" fontWeight="bold" color="success.main">
                      {evaluationData.percentage?.toFixed(1)}%
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} sm={6} md={3}>
            <Card>
              <CardContent>
                <Box>
                  <Typography variant="body2" color="text.secondary" gutterBottom>
                    Cheating Risk
                  </Typography>
                  <Chip
                    label={evaluationData.cheating_risk || 'none'}
                    color={
                      evaluationData.cheating_risk === 'high'
                        ? 'error'
                        : evaluationData.cheating_risk === 'medium'
                        ? 'warning'
                        : 'success'
                    }
                    size="medium"
                  />
                </Box>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} sm={6} md={3}>
            <Card>
              <CardContent>
                <Box>
                  <Typography variant="body2" color="text.secondary" gutterBottom>
                    Questions
                  </Typography>
                  <Typography variant="h5" fontWeight="bold">
                    {evaluationData.answer_evaluations?.length || 0}
                  </Typography>
                  {evaluationData.low_confidence_count > 0 && (
                    <Chip 
                      label={`${evaluationData.low_confidence_count} low confidence`} 
                      size="small" 
                      color="warning" 
                      sx={{ mt: 1 }}
                    />
                  )}
                </Box>
              </CardContent>
            </Card>
          </Grid>
        </Grid>

        {/* Student Info & Evaluation Details */}
        <Card sx={{ mb: 4, bgcolor: 'primary.light', color: 'primary.contrastText' }}>
          <CardContent>
            <Grid container spacing={2} alignItems="center">
              {evaluationData.student_name && (
                <Grid item xs={12} sm={4}>
                  <Typography variant="body2" sx={{ opacity: 0.9 }}>
                    Student Name
                  </Typography>
                  <Typography variant="h6" fontWeight="bold">
                    {evaluationData.student_name}
                  </Typography>
                </Grid>
              )}
              {evaluationData.student_roll_number && (
                <Grid item xs={6} sm={2}>
                  <Typography variant="body2" sx={{ opacity: 0.9 }}>
                    Roll Number
                  </Typography>
                  <Typography variant="h6" fontWeight="bold">
                    {evaluationData.student_roll_number}
                  </Typography>
                </Grid>
              )}
              {evaluationData.student_class && (
                <Grid item xs={6} sm={2}>
                  <Typography variant="body2" sx={{ opacity: 0.9 }}>
                    Class
                  </Typography>
                  <Typography variant="h6" fontWeight="bold">
                    {evaluationData.student_class}
                  </Typography>
                </Grid>
              )}
              {evaluationData.evaluated_at && (
                <Grid item xs={12} sm={4}>
                  <Typography variant="body2" sx={{ opacity: 0.9 }}>
                    Evaluated At
                  </Typography>
                  <Typography variant="body1" fontWeight="bold">
                    {new Date(evaluationData.evaluated_at).toLocaleString()}
                  </Typography>
                </Grid>
              )}
            </Grid>
          </CardContent>
        </Card>

        {/* Flagged Answers Table */}
        {flaggedAnswers.length > 0 && (
          <Card sx={{ mb: 4 }}>
            <CardContent>
              <Typography variant="h6" fontWeight="bold" gutterBottom color="warning.main">
                ⚠️ Flagged Answers - Require Review
              </Typography>
              <Divider sx={{ mb: 2 }} />
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Q#</TableCell>
                      <TableCell>Question</TableCell>
                      <TableCell>Student Answer</TableCell>
                      <TableCell>AI Score</TableCell>
                      <TableCell>Reason</TableCell>
                      <TableCell align="center">Action</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {flaggedAnswers.map((answer) => (
                      <TableRow key={answer.question_number} hover>
                        <TableCell>
                          <Chip label={`Q${answer.question_number}`} size="small" />
                        </TableCell>
                        <TableCell>{answer.question_text?.substring(0, 50)}...</TableCell>
                        <TableCell>
                          {answer.student_answer
                            ? answer.student_answer.substring(0, 50) + '...'
                            : '(Empty)'}
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" fontWeight="bold">
                            {answer.ai_score} / {answer.max_marks}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Chip
                            label={answer.confidence_level}
                            color={
                              answer.confidence_level === 'low'
                                ? 'error'
                                : answer.confidence_level === 'medium'
                                ? 'warning'
                                : 'success'
                            }
                            size="small"
                          />
                        </TableCell>
                        <TableCell align="center">
                          <Button
                            size="small"
                            variant="outlined"
                            startIcon={<EditIcon />}
                            onClick={() => handleReviewAnswer(answer)}
                          >
                            Review
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </CardContent>
          </Card>
        )}

        {/* All Answers Table */}
        <Card sx={{ mb: 4 }}>
          <CardContent>
            <Typography variant="h6" fontWeight="bold" gutterBottom>
              All Answers - Detailed Breakdown
            </Typography>
            <Divider sx={{ mb: 2 }} />
            <TableContainer>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Q#</TableCell>
                    <TableCell>Question</TableCell>
                    <TableCell>Score</TableCell>
                    <TableCell>Performance</TableCell>
                    <TableCell>Confidence</TableCell>
                    <TableCell>Flags</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {evaluationData.answer_evaluations?.map((answer) => {
                    const percentage = answer.max_marks
                      ? (answer.final_score / answer.max_marks) * 100
                      : 0;
                    return (
                      <TableRow key={answer.question_number} hover>
                        <TableCell>
                          <Chip label={`Q${answer.question_number}`} size="small" />
                        </TableCell>
                        <TableCell>{answer.question_text?.substring(0, 60)}...</TableCell>
                        <TableCell>
                          <Typography variant="body2" fontWeight="bold">
                            {answer.final_score?.toFixed(1)} / {answer.max_marks}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, minWidth: 150 }}>
                            <LinearProgress
                              variant="determinate"
                              value={percentage}
                              sx={{ flexGrow: 1, height: 8, borderRadius: 4 }}
                              color={
                                percentage >= 70
                                  ? 'success'
                                  : percentage >= 40
                                  ? 'warning'
                                  : 'error'
                              }
                            />
                            <Typography variant="body2" fontWeight="bold">
                              {percentage.toFixed(0)}%
                            </Typography>
                          </Box>
                        </TableCell>
                        <TableCell>
                          <Chip
                            label={answer.confidence_level}
                            color={
                              answer.confidence_level === 'high'
                                ? 'success'
                                : answer.confidence_level === 'medium'
                                ? 'warning'
                                : 'error'
                            }
                            size="small"
                          />
                        </TableCell>
                        <TableCell>
                          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                            {answer.cheating_flags && answer.cheating_flags.length > 0 ? (
                              <>
                                {answer.cheating_flags.slice(0, 2).map((flag, idx) => (
                                  <Chip
                                    key={idx}
                                    label={flag.replace(/_/g, ' ')}
                                    color={
                                      answer.cheating_risk === 'high' 
                                        ? 'error' 
                                        : answer.cheating_risk === 'medium' 
                                        ? 'warning' 
                                        : 'info'
                                    }
                                    size="small"
                                  />
                                ))}
                                {answer.cheating_flags.length > 2 && (
                                  <Chip
                                    label={`+${answer.cheating_flags.length - 2}`}
                                    size="small"
                                    variant="outlined"
                                  />
                                )}
                              </>
                            ) : (
                              <Chip label="none" color="success" size="small" variant="outlined" />
                            )}
                          </Box>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </TableContainer>
          </CardContent>
        </Card>

        {/* Action Buttons */}
        <Box sx={{ display: 'flex', gap: 2, justifyContent: 'center', mb: 4, flexWrap: 'wrap' }}>
          <Button
            variant="contained"
            color="primary"
            size="large"
            startIcon={<SchoolIcon />}
            onClick={() => navigate(`/student-results?submission_id=${submissionId}&test_id=${testId}`)}
            sx={{ fontSize: '1.1rem', py: 1.5 }}
          >
            Click here to view results
          </Button>
          {testId && (
            <Button
              variant="outlined"
              size="large"
              onClick={() => navigate(`/class-performance?test_id=${testId}`)}
            >
              View Full Class Performance
            </Button>
          )}
        </Box>

        {/* Review Dialog */}
        <Dialog open={reviewDialogOpen} onClose={() => setReviewDialogOpen(false)} maxWidth="md" fullWidth>
          <DialogTitle>Review Answer</DialogTitle>
          <DialogContent>
            {selectedAnswer && (
              <Box>
                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  Question {selectedAnswer.question_number}
                </Typography>
                <Typography variant="body1" fontWeight="bold" gutterBottom>
                  {selectedAnswer.question_text}
                </Typography>

                <Divider sx={{ my: 2 }} />

                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  Model Answer:
                </Typography>
                <Typography variant="body2" sx={{ mb: 2, p: 2, bgcolor: 'success.light', borderRadius: 1 }}>
                  {selectedAnswer.model_answer}
                </Typography>

                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  Student Answer:
                </Typography>
                <Typography variant="body2" sx={{ mb: 2, p: 2, bgcolor: 'grey.100', borderRadius: 1 }}>
                  {selectedAnswer.student_answer || '(No answer provided)'}
                </Typography>

                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  AI Justification:
                </Typography>
                <Typography variant="body2" sx={{ mb: 2, p: 2, bgcolor: 'info.light', borderRadius: 1 }}>
                  {selectedAnswer.ai_justification}
                </Typography>

                {/* Key Points Analysis */}
                {(selectedAnswer.key_points_matched?.length > 0 || selectedAnswer.key_points_missed?.length > 0) && (
                  <Box sx={{ mb: 3 }}>
                    {selectedAnswer.key_points_matched?.length > 0 && (
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="subtitle2" color="success.main" gutterBottom>
                          ✓ Key Points Matched:
                        </Typography>
                        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                          {selectedAnswer.key_points_matched.map((point, idx) => (
                            <Chip 
                              key={idx} 
                              label={point} 
                              size="small" 
                              color="success" 
                              variant="outlined"
                            />
                          ))}
                        </Box>
                      </Box>
                    )}
                    
                    {selectedAnswer.key_points_missed?.length > 0 && (
                      <Box>
                        <Typography variant="subtitle2" color="error.main" gutterBottom>
                          ✗ Key Points Missed:
                        </Typography>
                        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                          {selectedAnswer.key_points_missed.map((point, idx) => (
                            <Chip 
                              key={idx} 
                              label={point} 
                              size="small" 
                              color="error" 
                              variant="outlined"
                            />
                          ))}
                        </Box>
                      </Box>
                    )}
                  </Box>
                )}

                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                  <Typography variant="subtitle2">
                    Current AI Score: {selectedAnswer.ai_score} / {selectedAnswer.max_marks}
                  </Typography>
                  <Chip 
                    label={`Confidence: ${selectedAnswer.confidence_level}`}
                    color={
                      selectedAnswer.confidence_level === 'high' 
                        ? 'success' 
                        : selectedAnswer.confidence_level === 'medium' 
                        ? 'warning' 
                        : 'error'
                    }
                    size="small"
                  />
                </Box>

                <TextField
                  fullWidth
                  type="number"
                  label="New Score"
                  value={newScore}
                  onChange={(e) => setNewScore(e.target.value)}
                  inputProps={{ min: 0, max: selectedAnswer.max_marks, step: 0.5 }}
                  sx={{ mb: 2, mt: 1 }}
                />

                <TextField
                  fullWidth
                  label="Teacher Comment"
                  multiline
                  rows={3}
                  value={teacherComment}
                  onChange={(e) => setTeacherComment(e.target.value)}
                  placeholder="Explain why you're changing this score..."
                />
              </Box>
            )}
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setReviewDialogOpen(false)}>Cancel</Button>
            <Button
              variant="contained"
              onClick={handleSubmitOverride}
              disabled={overriding || !newScore}
            >
              {overriding ? 'Saving...' : 'Save Override'}
            </Button>
          </DialogActions>
        </Dialog>
      </Container>
    </Box>
  );
};

export default EvaluationResults;
