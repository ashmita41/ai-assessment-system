/**
 * Test Upload Status Component
 * 
 * Displays upload status for a specific test including:
 * - Question paper upload status
 * - Answer key upload status
 * - Submission statistics
 */

import { useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Chip,
  CircularProgress,
  Alert,
  Grid,
  Divider,
  Link,
} from '@mui/material';
import {
  CheckCircle as CheckCircleIcon,
  Cancel as CancelIcon,
  Description as DescriptionIcon,
  Key as KeyIcon,
  Assignment as AssignmentIcon,
} from '@mui/icons-material';
import { fetchTestUploadStatus } from '../../store/slices/uploadStatusSlice';

const TestUploadStatus = ({ testId, onRefresh }) => {
  const dispatch = useDispatch();
  const { testUploadStatus, testUploadStatusLoading, testUploadStatusError } = useSelector(
    (state) => state.uploadStatus
  );

  useEffect(() => {
    if (testId) {
      dispatch(fetchTestUploadStatus(testId));
    }
  }, [dispatch, testId, onRefresh]);

  if (!testId) {
    return (
      <Alert severity="info">
        Enter a Test ID to view upload status
      </Alert>
    );
  }

  if (testUploadStatusLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (testUploadStatusError) {
    return (
      <Alert severity="error">
        {testUploadStatusError}
      </Alert>
    );
  }

  if (!testUploadStatus) {
    return null;
  }

  const { question_paper, answer_key, submissions } = testUploadStatus;

  return (
    <Card sx={{ mt: 3 }}>
      <CardContent>
        <Typography variant="h6" fontWeight="bold" gutterBottom>
          Upload Status for: {testUploadStatus.test_id}
        </Typography>
        {testUploadStatus.test_name && (
          <Typography variant="body2" color="text.secondary" gutterBottom>
            {testUploadStatus.test_name}
          </Typography>
        )}

        <Divider sx={{ my: 2 }} />

        <Grid container spacing={2}>
          {/* Question Paper Status */}
          <Grid item xs={12} md={4}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <DescriptionIcon color={question_paper?.uploaded ? 'success' : 'disabled'} />
              <Typography variant="subtitle2" fontWeight="bold">
                Question Paper
              </Typography>
              <Chip
                icon={question_paper?.uploaded ? <CheckCircleIcon /> : <CancelIcon />}
                label={question_paper?.uploaded ? 'Uploaded' : 'Not Uploaded'}
                color={question_paper?.uploaded ? 'success' : 'default'}
                size="small"
              />
            </Box>
            {question_paper?.uploaded && (
              <Box sx={{ pl: 4 }}>
                <Typography variant="caption" display="block" color="text.secondary">
                  Pages: {question_paper.page_count || 'N/A'}
                </Typography>
                {question_paper.s3_url && (
                  <Link href={question_paper.s3_url} target="_blank" rel="noopener" variant="caption">
                    View PDF
                  </Link>
                )}
              </Box>
            )}
          </Grid>

          {/* Answer Key Status */}
          <Grid item xs={12} md={4}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <KeyIcon color={answer_key?.uploaded ? 'success' : 'disabled'} />
              <Typography variant="subtitle2" fontWeight="bold">
                Answer Key
              </Typography>
              <Chip
                icon={answer_key?.uploaded ? <CheckCircleIcon /> : <CancelIcon />}
                label={answer_key?.uploaded ? 'Uploaded' : 'Not Uploaded'}
                color={answer_key?.uploaded ? 'success' : 'default'}
                size="small"
              />
            </Box>
            {answer_key?.uploaded && (
              <Box sx={{ pl: 4 }}>
                <Typography variant="caption" display="block" color="text.secondary">
                  Pages: {answer_key.page_count || 'N/A'}
                </Typography>
                {answer_key.s3_url && (
                  <Link href={answer_key.s3_url} target="_blank" rel="noopener" variant="caption">
                    View PDF
                  </Link>
                )}
              </Box>
            )}
          </Grid>

          {/* Submissions Status */}
          <Grid item xs={12} md={4}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <AssignmentIcon color="primary" />
              <Typography variant="subtitle2" fontWeight="bold">
                Submissions
              </Typography>
            </Box>
            {submissions && (
              <Box sx={{ pl: 4 }}>
                <Typography variant="body2" fontWeight="bold">
                  Total: {submissions.total || 0}
                </Typography>
                {submissions.status_breakdown && (
                  <Box sx={{ mt: 1 }}>
                    <Chip
                      label={`Pending: ${submissions.status_breakdown.pending || 0}`}
                      size="small"
                      sx={{ mr: 0.5, mb: 0.5 }}
                    />
                    <Chip
                      label={`Processing: ${submissions.status_breakdown.processing || 0}`}
                      size="small"
                      color="warning"
                      sx={{ mr: 0.5, mb: 0.5 }}
                    />
                    <Chip
                      label={`Completed: ${submissions.status_breakdown.completed || 0}`}
                      size="small"
                      color="success"
                      sx={{ mr: 0.5, mb: 0.5 }}
                    />
                    {(submissions.status_breakdown.failed || 0) > 0 && (
                      <Chip
                        label={`Failed: ${submissions.status_breakdown.failed || 0}`}
                        size="small"
                        color="error"
                        sx={{ mr: 0.5, mb: 0.5 }}
                      />
                    )}
                  </Box>
                )}
              </Box>
            )}
          </Grid>
        </Grid>
      </CardContent>
    </Card>
  );
};

export default TestUploadStatus;

