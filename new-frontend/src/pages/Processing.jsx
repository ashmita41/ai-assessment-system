/**
 * Processing Page
 * 
 * Monitor and control submission processing:
 * - Trigger processing
 * - View processing status with progress
 * - Reprocess submissions
 * - View processing results
 * - View processing statistics
 */

import { useState, useEffect, useRef, useMemo } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  Box,
  Container,
  Typography,
  Card,
  CardContent,
  TextField,
  Button,
  LinearProgress,
  CircularProgress,
  Alert,
  Grid,
  Chip,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Snackbar,
} from '@mui/material';
import {
  PlayArrow as PlayIcon,
  Refresh as RefreshIcon,
  Visibility as ViewIcon,
  CheckCircle as CompletedIcon,
  Error as ErrorIcon,
  HourglassEmpty as ProcessingIcon,
  Pending as PendingIcon,
} from '@mui/icons-material';
import {
  triggerProcessing,
  fetchProcessingStatus,
  reprocessSubmission,
  fetchProcessingResults,
  fetchProcessingStats,
  setCurrentSubmission,
} from '../store/slices/processingSlice';

const Processing = () => {
  const dispatch = useDispatch();
  const {
    status,
    statusLoading,
    statusError,
    results,
    resultsLoading,
    resultsError,
    stats,
    statsLoading,
    statsError,
    triggering,
    triggerError,
    reprocessing,
    reprocessError,
  } = useSelector((state) => state.processing);

  const location = useLocation();
  const navigate = useNavigate();
  
  // Get submission ID from URL params
  const urlSubmissionId = useMemo(() => {
    const params = new URLSearchParams(location.search);
    return params.get('submission_id') || '';
  }, [location.search]);
  
  // Get test ID from URL params
  const testId = useMemo(() => {
    const params = new URLSearchParams(location.search);
    return params.get('test_id') || '';
  }, [location.search]);
  
  // Initialize state with URL param value (lazy initialization)
  const [submissionId, setSubmissionId] = useState(() => {
    const params = new URLSearchParams(window.location.search);
    return params.get('submission_id') || '';
  });
  const [resultsDialogOpen, setResultsDialogOpen] = useState(false);
  const [toastOpen, setToastOpen] = useState(false);
  const [toastMessage, setToastMessage] = useState('');
  const [toastSeverity, setToastSeverity] = useState('error');
  
  // Use ref to track polling interval and URL param sync
  const pollingIntervalRef = useRef(null);
  const lastUrlIdRef = useRef(submissionId);
  const hasHandledFailureRef = useRef(false);

  // Fetch stats on mount
  useEffect(() => {
    dispatch(fetchProcessingStats());
  }, [dispatch]);

  // Fetch status on mount if URL has submission_id
  useEffect(() => {
    if (urlSubmissionId) {
      dispatch(fetchProcessingStatus(urlSubmissionId));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // Only run once on mount

  // Handle URL param changes after initial mount - sync to input field
  const handleUrlParamChange = (newId) => {
    if (newId && newId !== lastUrlIdRef.current) {
      lastUrlIdRef.current = newId;
      setSubmissionId(newId);
      hasHandledFailureRef.current = false; // Reset failure flag for new submission
      dispatch(fetchProcessingStatus(newId));
    }
  };
  
  // Watch for URL changes
  useEffect(() => {
    handleUrlParamChange(urlSubmissionId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [urlSubmissionId]);

  // Auto-poll status if processing
  useEffect(() => {
    console.log('🔍 Status changed:', status?.status, 'Submission ID:', status?.submission_id);
    
    // Clear any existing interval first
    if (pollingIntervalRef.current) {
      console.log('🧹 Clearing existing polling interval');
      clearInterval(pollingIntervalRef.current);
      pollingIntervalRef.current = null;
    }

    // Stop polling if status is completed or failed
    if (status?.status === 'completed' || status?.status === 'failed') {
      console.log(`⏹️ Status is ${status?.status}, not starting polling`);
      // Handle failed status - show toast and redirect
      if (status?.status === 'failed' && !hasHandledFailureRef.current) {
        hasHandledFailureRef.current = true;
        setToastMessage(status?.error_message || status?.message || 'Processing failed. Please try again.');
        setToastSeverity('error');
        setToastOpen(true);
        
        // Redirect to evaluation screen after showing toast
        setTimeout(() => {
          const redirectUrl = testId 
            ? `/evaluation-results?submission_id=${status.submission_id}&test_id=${testId}`
            : `/evaluation-results?submission_id=${status.submission_id}`;
          navigate(redirectUrl);
        }, 2000); // Wait 2 seconds before redirect to show toast
      }
      return;
    }

    // Only poll if status is processing or pending
    if (status?.status === 'processing' || status?.status === 'pending') {
      const currentSubmissionId = status?.submission_id;
      if (!currentSubmissionId) return;

      const interval = setInterval(async () => {
        try {
          console.log('🔄 Polling status for:', currentSubmissionId);
          // Fetch fresh status
          const result = await dispatch(fetchProcessingStatus(currentSubmissionId));
          
          // Check if the action was fulfilled and get the payload
          if (result.type === 'processing/fetchProcessingStatus/fulfilled') {
            const freshStatus = result.payload;
            console.log('📥 Fresh status received:', freshStatus?.status);
            
            // Check if we should stop polling based on fresh status
            if (freshStatus?.status === 'completed' || freshStatus?.status === 'failed') {
              console.log(`✅ Status is ${freshStatus?.status}, stopping polling`);
              // Clear interval immediately
              if (pollingIntervalRef.current) {
                clearInterval(pollingIntervalRef.current);
                pollingIntervalRef.current = null;
              }
              
              // Handle failed status
              if (freshStatus?.status === 'failed' && !hasHandledFailureRef.current) {
                console.log('❌ Processing failed, showing toast and redirecting...');
                hasHandledFailureRef.current = true;
                setToastMessage(freshStatus?.error_message || freshStatus?.message || 'Processing failed. Please try again.');
                setToastSeverity('error');
                setToastOpen(true);
                
                // Redirect to evaluation screen after showing toast
                setTimeout(() => {
                  const redirectUrl = testId 
                    ? `/evaluation-results?submission_id=${freshStatus.submission_id}&test_id=${testId}`
                    : `/evaluation-results?submission_id=${freshStatus.submission_id}`;
                  console.log('🚀 Redirecting to:', redirectUrl);
                  navigate(redirectUrl);
                }, 2000);
              }
            }
          }
        } catch (error) {
          console.error('Error polling status:', error);
          // Continue polling on error
        }
      }, 10000); // Poll every 10 seconds
      pollingIntervalRef.current = interval;
    }

    // Cleanup on unmount or when dependencies change
    return () => {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
        pollingIntervalRef.current = null;
      }
    };
  }, [status?.status, status?.submission_id, status?.error_message, status?.message, dispatch, navigate, testId]);

  const handleTriggerProcessing = () => {
    if (!submissionId.trim()) {
      alert('Please enter a submission ID');
      return;
    }
    hasHandledFailureRef.current = false; // Reset failure flag when starting new processing
    dispatch(triggerProcessing({ submissionId: submissionId.trim(), force: false }))
      .then(() => {
        dispatch(setCurrentSubmission(submissionId.trim()));
        dispatch(fetchProcessingStatus(submissionId.trim()));
      });
  };

  const handleCheckStatus = () => {
    if (!submissionId.trim()) {
      alert('Please enter a submission ID');
      return;
    }
    dispatch(fetchProcessingStatus(submissionId.trim()));
  };

  const handleReprocess = () => {
    if (!submissionId.trim()) {
      alert('Please enter a submission ID');
      return;
    }
    dispatch(reprocessSubmission(submissionId.trim()))
      .then(() => {
        dispatch(fetchProcessingStatus(submissionId.trim()));
      });
  };

  const handleViewResults = async () => {
    if (!submissionId.trim()) {
      alert('Please enter a submission ID');
      return;
    }
    await dispatch(fetchProcessingResults(submissionId.trim()));
    setResultsDialogOpen(true);
  };

  const getStatusIcon = (statusValue) => {
    switch (statusValue) {
      case 'completed':
        return <CompletedIcon color="success" />;
      case 'failed':
        return <ErrorIcon color="error" />;
      case 'processing':
        return <ProcessingIcon color="warning" />;
      case 'pending':
        return <PendingIcon />;
      default:
        return null;
    }
  };

  const getStatusColor = (statusValue) => {
    switch (statusValue) {
      case 'completed':
        return 'success';
      case 'failed':
        return 'error';
      case 'processing':
        return 'warning';
      case 'pending':
        return 'default';
      default:
        return 'default';
    }
  };

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
      <Container maxWidth="lg">
        {/* Header */}
        <Box sx={{ mb: 4 }}>
          <Typography variant="h4" fontWeight="bold" gutterBottom>
            Submission Processing
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Monitor and control submission processing pipeline
          </Typography>
        </Box>

        <Grid container spacing={3}>
          {/* Left Column - Controls */}
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" fontWeight="bold" gutterBottom>
                  Process Submission
                </Typography>

                <TextField
                  fullWidth
                  label="Submission ID"
                  value={submissionId}
                  onChange={(e) => setSubmissionId(e.target.value)}
                  placeholder="e.g., sub_694915d566a0daccaffc6ac7"
                  sx={{ mb: 2, mt: 2 }}
                />

                <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
                  <Button
                    variant="contained"
                    startIcon={<PlayIcon />}
                    onClick={handleTriggerProcessing}
                    disabled={triggering || !submissionId.trim()}
                    fullWidth
                  >
                    {triggering ? 'Starting...' : 'Start Processing'}
                  </Button>
                  <Button
                    variant="outlined"
                    startIcon={<RefreshIcon />}
                    onClick={handleCheckStatus}
                    disabled={statusLoading || !submissionId.trim()}
                  >
                    Check Status
                  </Button>
                </Box>

                <Box sx={{ display: 'flex', gap: 2 }}>
                  <Button
                    variant="outlined"
                    color="warning"
                    onClick={handleReprocess}
                    disabled={reprocessing || !submissionId.trim()}
                    fullWidth
                  >
                    {reprocessing ? 'Reprocessing...' : 'Reprocess'}
                  </Button>
                  <Button
                    variant="outlined"
                    color="info"
                    startIcon={<ViewIcon />}
                    onClick={handleViewResults}
                    disabled={resultsLoading || !submissionId.trim()}
                    fullWidth
                  >
                    View Results
                  </Button>
                </Box>

                {triggerError && (
                  <Alert severity="error" sx={{ mt: 2 }}>
                    {triggerError}
                  </Alert>
                )}

                {reprocessError && (
                  <Alert severity="error" sx={{ mt: 2 }}>
                    {reprocessError}
                  </Alert>
                )}
              </CardContent>
            </Card>

            {/* Processing Status */}
            {status && (
              <Card sx={{ mt: 3 }}>
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
                    {getStatusIcon(status.status)}
                    <Typography variant="h6" fontWeight="bold">
                      Processing Status
                    </Typography>
                    <Chip
                      label={status.status}
                      color={getStatusColor(status.status)}
                      size="small"
                    />
                  </Box>

                  {status.progress !== undefined && (
                    <Box sx={{ mb: 2 }}>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                        <Typography variant="body2" color="text.secondary">
                          Progress
                        </Typography>
                        <Typography variant="body2" fontWeight="bold">
                          {status.progress}%
                        </Typography>
                      </Box>
                      <LinearProgress variant="determinate" value={status.progress} />
                    </Box>
                  )}

                  {status.message && (
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      {status.message}
                    </Typography>
                  )}

                  {status.error_message && (
                    <Alert severity="error" sx={{ mt: 2 }}>
                      {status.error_message}
                    </Alert>
                  )}

                  <Box sx={{ mt: 2 }}>
                    <Typography variant="caption" display="block" color="text.secondary">
                      Submission ID: {status.submission_id}
                    </Typography>
                    {status.student_id && (
                      <Typography variant="caption" display="block" color="text.secondary">
                        Student ID: {status.student_id}
                      </Typography>
                    )}
                  </Box>
                </CardContent>
              </Card>
            )}

            {statusLoading && (
              <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
                <CircularProgress />
              </Box>
            )}

            {statusError && (
              <Alert severity="error" sx={{ mt: 2 }}>
                {statusError}
              </Alert>
            )}
          </Grid>

          {/* Right Column - Statistics */}
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" fontWeight="bold" gutterBottom>
                  Processing Statistics
                </Typography>

                {statsLoading ? (
                  <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
                    <CircularProgress />
                  </Box>
                ) : stats ? (
                  <Box>
                    <Grid container spacing={2} sx={{ mt: 1 }}>
                      <Grid item xs={6}>
                        <Typography variant="body2" color="text.secondary">
                          Total Submissions
                        </Typography>
                        <Typography variant="h5" fontWeight="bold">
                          {stats.total_submissions || 0}
                        </Typography>
                      </Grid>
                      <Grid item xs={6}>
                        <Typography variant="body2" color="text.secondary">
                          Success Rate
                        </Typography>
                        <Typography variant="h5" fontWeight="bold" color="success.main">
                          {stats.success_rate?.toFixed(1) || 0}%
                        </Typography>
                      </Grid>
                      <Grid item xs={6}>
                        <Typography variant="body2" color="text.secondary">
                          Completed
                        </Typography>
                        <Typography variant="h5" fontWeight="bold" color="success.main">
                          {stats.completed || 0}
                        </Typography>
                      </Grid>
                      <Grid item xs={6}>
                        <Typography variant="body2" color="text.secondary">
                          Failed
                        </Typography>
                        <Typography variant="h5" fontWeight="bold" color="error.main">
                          {stats.failed || 0}
                        </Typography>
                      </Grid>
                    </Grid>

                    {stats.status_breakdown && (
                      <Box sx={{ mt: 3 }}>
                        <Typography variant="subtitle2" fontWeight="bold" gutterBottom>
                          Status Breakdown
                        </Typography>
                        <TableContainer>
                          <Table size="small">
                            <TableBody>
                              {Object.entries(stats.status_breakdown).map(([statusKey, count]) => (
                                <TableRow key={statusKey}>
                                  <TableCell>
                                    <Chip
                                      label={statusKey}
                                      color={getStatusColor(statusKey)}
                                      size="small"
                                    />
                                  </TableCell>
                                  <TableCell align="right">
                                    <Typography variant="body2" fontWeight="bold">
                                      {count}
                                    </Typography>
                                  </TableCell>
                                </TableRow>
                              ))}
                            </TableBody>
                          </Table>
                        </TableContainer>
                      </Box>
                    )}
                  </Box>
                ) : (
                  <Alert severity="info">No statistics available</Alert>
                )}

                {statsError && (
                  <Alert severity="error" sx={{ mt: 2 }}>
                    {statsError}
                  </Alert>
                )}
              </CardContent>
            </Card>
          </Grid>
        </Grid>

        {/* Results Dialog */}
        <Dialog
          open={resultsDialogOpen}
          onClose={() => setResultsDialogOpen(false)}
          maxWidth="md"
          fullWidth
        >
          <DialogTitle>Processing Results</DialogTitle>
          <DialogContent>
            {resultsLoading ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
                <CircularProgress />
              </Box>
            ) : results ? (
              <Box>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  Submission ID: {results.submission_id}
                </Typography>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  Test ID: {results.test_id}
                </Typography>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  Student ID: {results.student_id || 'N/A'}
                </Typography>
                <Typography variant="body2" color="text.secondary" gutterBottom sx={{ mb: 2 }}>
                  Status: {results.status}
                </Typography>

                {results.extracted_answers && results.extracted_answers.length > 0 && (
                  <Box sx={{ mt: 2 }}>
                    <Typography variant="subtitle2" fontWeight="bold" gutterBottom>
                      Extracted Answers ({results.extracted_answers.length})
                    </Typography>
                    <TableContainer>
                      <Table size="small">
                        <TableHead>
                          <TableRow>
                            <TableCell>Question</TableCell>
                            <TableCell>Answer</TableCell>
                            <TableCell>Confidence</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {results.extracted_answers.slice(0, 5).map((answer, idx) => (
                            <TableRow key={idx}>
                              <TableCell>Q{answer.question_number || idx + 1}</TableCell>
                              <TableCell>
                                {answer.answer_text?.substring(0, 50) || 'N/A'}...
                              </TableCell>
                              <TableCell>
                                <Chip
                                  label={answer.extraction_confidence || 'N/A'}
                                  size="small"
                                  color={
                                    answer.extraction_confidence === 'high'
                                      ? 'success'
                                      : answer.extraction_confidence === 'medium'
                                      ? 'warning'
                                      : 'default'
                                  }
                                />
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  </Box>
                )}
              </Box>
            ) : (
              <Alert severity="info">No results available</Alert>
            )}

            {resultsError && (
              <Alert severity="error" sx={{ mt: 2 }}>
                {resultsError}
              </Alert>
            )}
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setResultsDialogOpen(false)}>Close</Button>
          </DialogActions>
        </Dialog>

        {/* Toast Notification */}
        <Snackbar
          open={toastOpen}
          autoHideDuration={6000}
          onClose={() => setToastOpen(false)}
          anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
        >
          <Alert 
            onClose={() => setToastOpen(false)} 
            severity={toastSeverity} 
            sx={{ width: '100%' }}
          >
            {toastMessage}
          </Alert>
        </Snackbar>
      </Container>
    </Box>
  );
};

export default Processing;

