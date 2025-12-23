/**
 * Tests Page - Workflow Hub
 * 
 * Complete test management workflow:
 * 1. Create new test
 * 2. Upload question paper & answer key
 * 3. Upload student submissions
 * 4. View class and student performance
 */

import { useEffect, useState } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Container,
  Typography,
  Card,
  CardContent,
  Grid,
  Chip,
  CircularProgress,
  Alert,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  TextField,
  MenuItem,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Tabs,
  Tab,
  Divider,
  IconButton,
  Collapse,
} from '@mui/material';
import {
  CheckCircle as CheckCircleIcon,
  Cancel as CancelIcon,
  Add as AddIcon,
  Visibility as VisibilityIcon,
  ExpandMore as ExpandMoreIcon,
  School as SchoolIcon,
  Person as PersonIcon,
  Upload as UploadIcon,
  Analytics as AnalyticsIcon,
  Description as DescriptionIcon,
  Key as KeyIcon,
  Assignment as AssignmentIcon,
} from '@mui/icons-material';
import { fetchTestsWithUploadStatus } from '../store/slices/uploadStatusSlice';
import { testsAPI } from '../api/endpoints';

const Tests = () => {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { tests, testsLoading, testsError } = useSelector((state) => state.uploadStatus);
  
  const [selectedTest, setSelectedTest] = useState(null);
  const [expandedTest, setExpandedTest] = useState(null);
  
  // Create test dialog
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState(null);
  const [form, setForm] = useState({
    teacher_id: 'teacher_001', // TODO: wire with auth
    subject: '',
    total_marks: 50,
    test_name: '',
    description: '',
  });

  // Analytics dialog
  const [analyticsDialogOpen, setAnalyticsDialogOpen] = useState(false);
  const [studentIdInput, setStudentIdInput] = useState('');

  useEffect(() => {
    dispatch(fetchTestsWithUploadStatus());
  }, [dispatch]);

  const handleCreateTest = async () => {
    setCreateError(null);
    if (!form.subject.trim()) {
      setCreateError('Subject is required');
      return;
    }

    try {
      setCreating(true);
      const response = await testsAPI.createTest({
        teacher_id: form.teacher_id.trim(),
        subject: form.subject.trim(),
        total_marks: Number(form.total_marks) || 0,
        test_name: form.test_name || undefined,
        description: form.description || undefined,
      });
      const created = response.data;
      
      // Refresh tests list
      await dispatch(fetchTestsWithUploadStatus());
      
      // Select the newly created test
      if (created?.test_id) {
        setSelectedTest(created.test_id);
        setExpandedTest(created.test_id);
      }
      
      // Clear form and close dialog
      setForm((prev) => ({
        ...prev,
        subject: '',
        test_name: '',
        description: '',
      }));
      setCreateDialogOpen(false);
      
      // Show success message
      alert(`Test "${created.test_id}" created successfully! Now upload question paper and answer key.`);
    } catch (err) {
      setCreateError(err.message || 'Failed to create test');
    } finally {
      setCreating(false);
    }
  };

  const handleUploadForTest = (testId) => {
    navigate(`/upload?test_id=${testId}`);
  };

  const handleViewClassPerformance = (testId) => {
    navigate(`/class-performance?test_id=${testId}`);
  };

  const handleViewStudentPerformance = () => {
    if (!studentIdInput.trim()) {
      alert('Please enter a student ID');
      return;
    }
    navigate(`/student-performance?student_id=${studentIdInput.trim()}`);
    setAnalyticsDialogOpen(false);
    setStudentIdInput('');
  };

  const getTestStatus = (test) => {
    if (!test.question_paper_uploaded || !test.answer_key_uploaded) {
      return { label: 'Setup Incomplete', color: 'warning' };
    }
    if (test.submission_count === 0) {
      return { label: 'Ready for Submissions', color: 'info' };
    }
    return { label: 'Active', color: 'success' };
  };

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
      <Container maxWidth="lg">
        {/* Header */}
        <Box sx={{ mb: 4, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Box>
            <Typography variant="h4" fontWeight="bold" gutterBottom>
              Test Management
            </Typography>
            <Typography variant="body1" color="text.secondary">
              Complete workflow for test creation, uploads, and analytics
            </Typography>
          </Box>
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => setCreateDialogOpen(true)}
            size="large"
          >
            Create New Test
          </Button>
        </Box>

        {/* Quick Actions */}
        <Grid container spacing={2} sx={{ mb: 4 }}>
          <Grid item xs={12} md={4}>
            <Card sx={{ cursor: 'pointer', '&:hover': { boxShadow: 4 } }} onClick={() => setCreateDialogOpen(true)}>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <AddIcon sx={{ fontSize: 40, color: 'primary.main' }} />
                  <Box>
                    <Typography variant="h6" fontWeight="bold">
                      Create Test
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Start a new test setup
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={4}>
            <Card sx={{ cursor: 'pointer', '&:hover': { boxShadow: 4 } }} onClick={() => navigate('/upload')}>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <UploadIcon sx={{ fontSize: 40, color: 'success.main' }} />
                  <Box>
                    <Typography variant="h6" fontWeight="bold">
                      Upload Materials
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      QP, AK, or submissions
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={4}>
            <Card sx={{ cursor: 'pointer', '&:hover': { boxShadow: 4 } }} onClick={() => setAnalyticsDialogOpen(true)}>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <AnalyticsIcon sx={{ fontSize: 40, color: 'info.main' }} />
                  <Box>
                    <Typography variant="h6" fontWeight="bold">
                      View Analytics
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Class or student performance
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        </Grid>

        {/* Tests Table */}
        {testsLoading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
            <CircularProgress />
          </Box>
        ) : testsError ? (
          <Alert severity="error">{testsError}</Alert>
        ) : tests.length === 0 ? (
          <Alert severity="info">
            No tests found. Create your first test to get started!
          </Alert>
        ) : (
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Test ID</TableCell>
                  <TableCell>Subject</TableCell>
                  <TableCell align="center">QP</TableCell>
                  <TableCell align="center">AK</TableCell>
                  <TableCell align="center">Submissions</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell align="center">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {tests.map((test) => {
                  const status = getTestStatus(test);
                  const isExpanded = expandedTest === test.test_id;
                  
                  return (
                    <>
                      <TableRow key={test.test_id} hover>
                        <TableCell>
                          <Typography variant="body2" fontWeight="medium">
                            {test.test_id}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Chip label={test.subject} size="small" variant="outlined" />
                        </TableCell>
                        <TableCell align="center">
                          {test.question_paper_uploaded ? (
                            <CheckCircleIcon color="success" />
                          ) : (
                            <CancelIcon color="disabled" />
                          )}
                        </TableCell>
                        <TableCell align="center">
                          {test.answer_key_uploaded ? (
                            <CheckCircleIcon color="success" />
                          ) : (
                            <CancelIcon color="disabled" />
                          )}
                        </TableCell>
                        <TableCell align="center">
                          <Chip
                            label={test.submission_count || 0}
                            size="small"
                            color={test.submission_count > 0 ? 'primary' : 'default'}
                          />
                        </TableCell>
                        <TableCell>
                          <Chip label={status.label} color={status.color} size="small" />
                        </TableCell>
                        <TableCell align="center">
                          <IconButton
                            size="small"
                            onClick={() => setExpandedTest(isExpanded ? null : test.test_id)}
                          >
                            <ExpandMoreIcon
                              sx={{
                                transform: isExpanded ? 'rotate(180deg)' : 'rotate(0deg)',
                                transition: '0.3s',
                              }}
                            />
                          </IconButton>
                        </TableCell>
                      </TableRow>
                      
                      {/* Expanded Row */}
                      <TableRow>
                        <TableCell colSpan={7} sx={{ py: 0, borderBottom: isExpanded ? undefined : 'none' }}>
                          <Collapse in={isExpanded} timeout="auto" unmountOnExit>
                            <Box sx={{ py: 3, px: 2 }}>
                              <Grid container spacing={2}>
                                {/* Test Details */}
                                <Grid item xs={12} md={6}>
                                  <Typography variant="subtitle2" fontWeight="bold" gutterBottom>
                                    Test Details
                                  </Typography>
                                  <Typography variant="body2" color="text.secondary">
                                    Name: {test.test_name || 'N/A'}
                                  </Typography>
                                  <Typography variant="body2" color="text.secondary">
                                    Total Marks: {test.total_marks || 'N/A'}
                                  </Typography>
                                  <Typography variant="body2" color="text.secondary">
                                    Submissions: {test.submission_count || 0}
                                  </Typography>
                                </Grid>

                                {/* Actions */}
                                <Grid item xs={12} md={6}>
                                  <Typography variant="subtitle2" fontWeight="bold" gutterBottom>
                                    Quick Actions
                                  </Typography>
                                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                                    <Button
                                      size="small"
                                      variant="outlined"
                                      startIcon={<UploadIcon />}
                                      onClick={() => handleUploadForTest(test.test_id)}
                                      fullWidth
                                    >
                                      Upload Materials
                                    </Button>
                                    <Button
                                      size="small"
                                      variant="outlined"
                                      startIcon={<SchoolIcon />}
                                      onClick={() => handleViewClassPerformance(test.test_id)}
                                      disabled={test.submission_count === 0}
                                      fullWidth
                                    >
                                      View Class Performance
                                    </Button>
                                  </Box>
                                </Grid>
                              </Grid>
                            </Box>
                          </Collapse>
                        </TableCell>
                      </TableRow>
                    </>
                  );
                })}
              </TableBody>
            </Table>
          </TableContainer>
        )}

        {/* Create Test Dialog */}
        <Dialog open={createDialogOpen} onClose={() => setCreateDialogOpen(false)} maxWidth="sm" fullWidth>
          <DialogTitle>Create New Test</DialogTitle>
          <DialogContent>
            <TextField
              fullWidth
              label="Subject *"
              value={form.subject}
              onChange={(e) => setForm({ ...form, subject: e.target.value })}
              placeholder="e.g., Science, Math, English"
              sx={{ mt: 2, mb: 2 }}
              required
            />
            <TextField
              fullWidth
              label="Test Name (optional)"
              value={form.test_name}
              onChange={(e) => setForm({ ...form, test_name: e.target.value })}
              placeholder="e.g., Class 5 - Unit Test 1"
              sx={{ mb: 2 }}
            />
            <TextField
              fullWidth
              type="number"
              label="Total Marks"
              value={form.total_marks}
              onChange={(e) => setForm({ ...form, total_marks: e.target.value })}
              sx={{ mb: 2 }}
            />
            <TextField
              fullWidth
              label="Description (optional)"
              multiline
              rows={3}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Additional notes about this test"
            />
            {createError && (
              <Alert severity="error" sx={{ mt: 2 }}>
                {createError}
              </Alert>
            )}
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setCreateDialogOpen(false)}>Cancel</Button>
            <Button
              variant="contained"
              onClick={handleCreateTest}
              disabled={creating || !form.subject.trim()}
            >
              {creating ? 'Creating...' : 'Create Test'}
            </Button>
          </DialogActions>
        </Dialog>

        {/* Analytics Dialog */}
        <Dialog open={analyticsDialogOpen} onClose={() => setAnalyticsDialogOpen(false)} maxWidth="sm" fullWidth>
          <DialogTitle>View Performance Analytics</DialogTitle>
          <DialogContent>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
              Choose what you want to view:
            </Typography>

            {/* Class Performance */}
            <Card sx={{ mb: 2 }}>
              <CardContent>
                <Typography variant="subtitle1" fontWeight="bold" gutterBottom>
                  Class Performance
                </Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                  View overall class performance for a specific test
                </Typography>
                <TextField
                  select
                  fullWidth
                  label="Select Test"
                  value={selectedTest || ''}
                  onChange={(e) => setSelectedTest(e.target.value)}
                  size="small"
                >
                  {tests.map((test) => (
                    <MenuItem key={test.test_id} value={test.test_id}>
                      {test.test_id} - {test.subject}
                    </MenuItem>
                  ))}
                </TextField>
                <Button
                  variant="contained"
                  fullWidth
                  startIcon={<SchoolIcon />}
                  onClick={() => {
                    if (selectedTest) {
                      handleViewClassPerformance(selectedTest);
                      setAnalyticsDialogOpen(false);
                    } else {
                      alert('Please select a test');
                    }
                  }}
                  sx={{ mt: 2 }}
                  disabled={!selectedTest}
                >
                  View Class Performance
                </Button>
              </CardContent>
            </Card>

            {/* Student Performance */}
            <Card>
              <CardContent>
                <Typography variant="subtitle1" fontWeight="bold" gutterBottom>
                  Student Performance
                </Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                  View individual student's performance across all tests
                </Typography>
                <TextField
                  fullWidth
                  label="Student ID"
                  value={studentIdInput}
                  onChange={(e) => setStudentIdInput(e.target.value)}
                  placeholder="e.g., bd25bd4e-f7fb-47"
                  size="small"
                />
                <Button
                  variant="contained"
                  fullWidth
                  startIcon={<PersonIcon />}
                  onClick={handleViewStudentPerformance}
                  sx={{ mt: 2 }}
                  disabled={!studentIdInput.trim()}
                >
                  View Student Performance
                </Button>
              </CardContent>
            </Card>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setAnalyticsDialogOpen(false)}>Close</Button>
          </DialogActions>
        </Dialog>
      </Container>
    </Box>
  );
};

export default Tests;
