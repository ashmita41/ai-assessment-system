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

  // State
  const [processingStatus, setProcessingStatus] = useState(null);
  const [evaluationData, setEvaluationData] = useState(null);
  const [evaluationLoading, setEvaluationLoading] = useState(false);
  const [error, setError] = useState(null);

  // Review dialog state
  const [reviewDialogOpen, setReviewDialogOpen] = useState(false);
  const [selectedAnswer, setSelectedAnswer] = useState(null);
  const [newScore, setNewScore] = useState('');
  const [teacherComment, setTeacherComment] = useState('');
  const [overriding, setOverriding] = useState(false);
  const [redirectCountdown, setRedirectCountdown] = useState(null);

  // Polling ref to track polling state
  const pollingRef = useRef({
    isActive: false,
    timeoutId: null,
  });

  // Check if evaluation is complete or failed
  const evaluationIsComplete = processingStatus?.status === 'completed';
  const processingFailed = processingStatus?.status === 'failed';

  // Poll processing status until complete or failed
  useEffect(() => {
    if (!submissionId) return;
    
    // Reset polling state for new submission
    pollingRef.current.isActive = true;
    pollingRef.current.timeoutId = null;
    
    const stopPolling = () => {
      pollingRef.current.isActive = false;
      if (pollingRef.current.timeoutId) {
        clearTimeout(pollingRef.current.timeoutId);
        pollingRef.current.timeoutId = null;
        console.log('🛑 Polling stopped');
      }
    };
    
    const fetchStatus = async () => {
      // Check if polling should continue
      if (!pollingRef.current.isActive) {
        console.log('⏸️ Polling is no longer active, skipping fetch');
        return;
      }
    
      try {
        console.log('🔄 Fetching processing status for:', submissionId);
        const response = await processingAPI.getProcessingStatus(submissionId);
        
        // Check again after async operation
        if (!pollingRef.current.isActive) {
          console.log('⏸️ Polling stopped during fetch, aborting');
          return;
        }
        
        // Extract status data from axios response
        // Axios response structure: { data: ProcessingStatusResponse, status: 200, ... }
        // ProcessingStatusResponse: { submission_id, status: 'failed'|'completed'|..., ... }
        const statusData = response?.data;
        const processingStatus = statusData?.status;
        
        // Debug logging to understand response structure
        console.log('🔍 Response structure:', {
          hasResponse: !!response,
          hasData: !!response?.data,
          responseKeys: response ? Object.keys(response) : [],
          statusDataKeys: statusData ? Object.keys(statusData) : [],
          processingStatus,
          httpStatus: response?.status, // This is HTTP 200
        });
        
        // Validate we have valid status data
        if (!statusData || !processingStatus) {
          console.error('❌ Invalid response - missing status data:', {
            response,
            statusData,
            processingStatus,
          });
          // Retry after delay
          if (pollingRef.current.isActive) {
            pollingRef.current.timeoutId = setTimeout(fetchStatus, 10000);
          }
          return;
        }
        
        // Validate processingStatus is a valid value
        const validStatuses = ['pending', 'processing', 'completed', 'failed'];
        if (!validStatuses.includes(processingStatus)) {
          console.error('❌ Invalid processing status value:', processingStatus);
          // Retry after delay
          if (pollingRef.current.isActive) {
            pollingRef.current.timeoutId = setTimeout(fetchStatus, 10000);
          }
          return;
        }
        
        console.log('📥 Status received:', {
          processingStatus,
          submissionId: statusData?.submission_id,
          progress: statusData?.progress_percentage,
          errorMessage: statusData?.error_message,
        });
        
        // Validate we have a valid status
        if (!processingStatus) {
          console.error('❌ No processing status in response:', statusData);
          // Retry after delay
          if (pollingRef.current.isActive) {
            pollingRef.current.timeoutId = setTimeout(fetchStatus, 10000);
          }
          return;
        }
        
        // Update state with fresh status
        setProcessingStatus(statusData);
        setError(null);
        
        // Check if we should stop polling
        if (processingStatus === 'completed' || processingStatus === 'failed') {
          console.log(`✅ Processing ${processingStatus.toUpperCase()}, stopping polling`);
          stopPolling();
          
          // Handle failed status
          if (processingStatus === 'failed') {
            const errorMsg = statusData.error_message || statusData.message || 'Processing failed. Please try again.';
            console.log('❌ Processing failed:', errorMsg);
            setError(errorMsg);
            // Note: Toast and redirect can be added here if needed
          }
          
          return; // Exit - don't schedule another poll
        }
        
        // Status is still processing/pending - schedule next poll
        if (pollingRef.current.isActive) {
          console.log(`⏳ Status: ${processingStatus}, scheduling next poll in 10s...`);
          pollingRef.current.timeoutId = setTimeout(fetchStatus, 10000);
        }
        
      } catch (err) {
        // Check if polling should continue after error
        if (!pollingRef.current.isActive) {
          console.log('⏸️ Polling stopped, not retrying after error');
          return;
        }
        
        console.error('❌ Error fetching status:', err);
        setError(err.message || 'Failed to fetch processing status');
        
        // Retry on error (with exponential backoff could be added here)
        pollingRef.current.timeoutId = setTimeout(fetchStatus, 10000);
      }
    };
  
    // Start polling
    console.log('🚀 Starting status polling for submission:', submissionId);
    fetchStatus();
      
    // Cleanup function
    return () => {
      console.log('🧹 Cleaning up polling for submission:', submissionId);
      stopPolling();
    };
  }, [submissionId]);

  // Fetch evaluation results when complete
  useEffect(() => {
    if (!evaluationIsComplete || !submissionId) return;

    const fetchEvaluation = async () => {
      try {
        setEvaluationLoading(true);
        const response = await teacherAPI.getEvaluationResults(submissionId);
        setEvaluationData(response);
        setError(null);
        
        // Smooth scroll to top when results appear
        setTimeout(() => {
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }, 100);
      } catch (err) {
        setError(err.message || 'Failed to fetch evaluation results');
      } finally {
        setEvaluationLoading(false);
      }
    };

    fetchEvaluation();
  }, [evaluationIsComplete, submissionId]);

  // Auto-redirect to Report Card after evaluation completes
  useEffect(() => {
    if (!evaluationData || !submissionId || !testId) return;

    // Start countdown from 3
    setRedirectCountdown(3);
    console.log('✓ Evaluation complete! Redirecting to report card in 3 seconds...');
    
    // Update countdown every second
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
  }, [evaluationData, submissionId, testId, navigate]);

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

  // Evaluation Loading (Fetching Results)
  if (evaluationLoading) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
        <Container maxWidth="lg">
          <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '60vh', gap: 3 }}>
            <CheckIcon sx={{ fontSize: 100, color: 'success.main' }} />
            <Typography variant="h4" fontWeight="bold" color="success.main">
              ✅ Evaluation Complete!
            </Typography>
            <Typography variant="h6" color="text.secondary">
              Loading results...
            </Typography>
            {redirectCountdown !== null && redirectCountdown > 0 && (
              <Typography variant="h5" color="primary.main" sx={{ mt: 2 }}>
                Redirecting to Report Card in {redirectCountdown}...
              </Typography>
            )}
            <CircularProgress size={40} />
          </Box>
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
        <Box sx={{ display: 'flex', gap: 2, justifyContent: 'center', mb: 4 }}>
          {testId && (
            <Button
              variant="contained"
              size="large"
              onClick={() => navigate(`/class-performance?test_id=${testId}`)}
            >
              View Full Class Performance
            </Button>
          )}
          <Button
            variant="contained"
            color="success"
            size="large"
            startIcon={<SchoolIcon />}
            onClick={() => navigate(`/report-card?submission_id=${submissionId}`)}
          >
            Generate Report Card
          </Button>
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
