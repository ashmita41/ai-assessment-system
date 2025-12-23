/**
 * Submissions Page
 * 
 * Displays list of submissions with filters
 * Shows processing status and submission details
 */

import { useEffect, useState } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Container,
  Typography,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  CircularProgress,
  Alert,
  TextField,
  MenuItem,
  Grid,
  Card,
  CardContent,
  Button,
} from '@mui/material';
import {
  Pending as PendingIcon,
  HourglassEmpty as ProcessingIcon,
  CheckCircle as CompletedIcon,
  Error as FailedIcon,
} from '@mui/icons-material';
import { fetchSubmissions, setSubmissionsFilters } from '../store/slices/uploadStatusSlice';

const Submissions = () => {
  const dispatch = useDispatch();
  const {
    submissions,
    submissionsTotal,
    submissionsLoading,
    submissionsError,
    submissionsFilters,
  } = useSelector((state) => state.uploadStatus);

  const navigate = useNavigate();
  const [testIdFilter, setTestIdFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  useEffect(() => {
    const params = {};
    if (submissionsFilters.test_id) params.test_id = submissionsFilters.test_id;
    if (submissionsFilters.status) params.status = submissionsFilters.status;
    params.limit = 50;
    params.offset = 0;

    dispatch(fetchSubmissions(params));
  }, [dispatch, submissionsFilters]);

  const handleTestIdChange = (e) => {
    const value = e.target.value;
    setTestIdFilter(value);
    dispatch(setSubmissionsFilters({ test_id: value || null }));
  };

  const handleStatusChange = (e) => {
    const value = e.target.value;
    setStatusFilter(value);
    dispatch(setSubmissionsFilters({ status: value || null }));
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'pending':
        return <PendingIcon fontSize="small" />;
      case 'processing':
        return <ProcessingIcon fontSize="small" />;
      case 'completed':
        return <CompletedIcon fontSize="small" />;
      case 'failed':
        return <FailedIcon fontSize="small" />;
      default:
        return null;
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'pending':
        return 'default';
      case 'processing':
        return 'warning';
      case 'completed':
        return 'success';
      case 'failed':
        return 'error';
      default:
        return 'default';
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    try {
      return new Date(dateString).toLocaleString();
    } catch {
      return dateString;
    }
  };

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
      <Container maxWidth="lg">
        {/* Header */}
        <Box sx={{ mb: 4 }}>
          <Typography variant="h4" fontWeight="bold" gutterBottom>
            Submissions
          </Typography>
          <Typography variant="body1" color="text.secondary">
            View and filter student submissions
          </Typography>
        </Box>

        {/* Filters */}
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Grid container spacing={2}>
              <Grid item xs={12} md={6}>
                <TextField
                  fullWidth
                  label="Filter by Test ID"
                  value={testIdFilter}
                  onChange={handleTestIdChange}
                  placeholder="e.g., Class_5_Science_Test"
                />
              </Grid>
              <Grid item xs={12} md={6}>
                <TextField
                  fullWidth
                  select
                  label="Filter by Status"
                  value={statusFilter}
                  onChange={handleStatusChange}
                >
                  <MenuItem value="">All Statuses</MenuItem>
                  <MenuItem value="pending">Pending</MenuItem>
                  <MenuItem value="processing">Processing</MenuItem>
                  <MenuItem value="completed">Completed</MenuItem>
                  <MenuItem value="failed">Failed</MenuItem>
                  <MenuItem value="manual_review">Manual Review</MenuItem>
                </TextField>
              </Grid>
            </Grid>
          </CardContent>
        </Card>

        {/* Loading State */}
        {submissionsLoading && (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
            <CircularProgress />
          </Box>
        )}

        {/* Error State */}
        {submissionsError && (
          <Alert severity="error" sx={{ mb: 3 }}>
            {submissionsError}
          </Alert>
        )}

        {/* Submissions Table */}
        {!submissionsLoading && (
          <>
            <Box sx={{ mb: 2 }}>
              <Typography variant="body2" color="text.secondary">
                Showing {submissions.length} of {submissionsTotal} submissions
              </Typography>
            </Box>

            {submissions.length === 0 ? (
              <Alert severity="info">No submissions found matching the filters.</Alert>
            ) : (
              <TableContainer component={Paper}>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Submission ID</TableCell>
                      <TableCell>Test ID</TableCell>
                      <TableCell>Student ID</TableCell>
                      <TableCell align="center">Status</TableCell>
                      <TableCell>Pages</TableCell>
                      <TableCell>File Size</TableCell>
                      <TableCell>Uploaded</TableCell>
                      <TableCell>Processed</TableCell>
                      <TableCell align="right">Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {submissions.map((submission) => (
                      <TableRow key={submission.submission_id} hover>
                        <TableCell>
                          <Typography variant="body2" fontWeight="medium">
                            {submission.submission_id}
                          </Typography>
                        </TableCell>
                        <TableCell>{submission.test_id}</TableCell>
                        <TableCell>{submission.student_id || 'N/A'}</TableCell>
                        <TableCell align="center">
                          <Chip
                            icon={getStatusIcon(submission.processing_status)}
                            label={submission.processing_status}
                            color={getStatusColor(submission.processing_status)}
                            size="small"
                          />
                        </TableCell>
                        <TableCell>{submission.page_count || 'N/A'}</TableCell>
                        <TableCell>
                          {submission.file_size_mb
                            ? `${submission.file_size_mb.toFixed(2)} MB`
                            : 'N/A'}
                        </TableCell>
                        <TableCell>{formatDate(submission.submission_timestamp)}</TableCell>
                        <TableCell>{formatDate(submission.processed_at)}</TableCell>
                        <TableCell align="right">
                          <Button
                            size="small"
                            variant="outlined"
                            onClick={() =>
                              navigate(`/processing?submission_id=${submission.submission_id}`)
                            }
                          >
                            View
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            )}
          </>
        )}
      </Container>
    </Box>
  );
};

export default Submissions;

