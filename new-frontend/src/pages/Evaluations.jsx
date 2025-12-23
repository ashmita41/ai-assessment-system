/**
 * Evaluations Page
 * 
 * Teacher interface for reviewing and managing evaluations:
 * - View evaluations queue (prioritized)
 * - Override scores
 * - Bulk operations
 * - Filter by test, priority
 */

import { useEffect, useState } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import {
  Box,
  Container,
  Typography,
  Card,
  CardContent,
  TextField,
  MenuItem,
  Button,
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
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  IconButton,
  LinearProgress,
} from '@mui/material';
import {
  Edit as EditIcon,
  CheckCircle as ApprovedIcon,
  Cancel as RejectedIcon,
  PriorityHigh as HighPriorityIcon,
  Warning as MediumPriorityIcon,
  Info as LowPriorityIcon,
} from '@mui/icons-material';
import {
  fetchEvaluations,
  overrideScore,
  bulkOverrideScores,
  setFilters,
  clearFilters,
} from '../store/slices/evaluationsSlice';

const Evaluations = () => {
  const dispatch = useDispatch();
  const {
    evaluations,
    totalItems,
    highPriority,
    mediumPriority,
    lowPriority,
    evaluationsLoading,
    evaluationsError,
    filters,
    overrideLoading,
    overrideError,
  } = useSelector((state) => state.evaluations);

  const [testIdFilter, setTestIdFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [selectedEvaluation, setSelectedEvaluation] = useState(null);
  const [overrideDialogOpen, setOverrideDialogOpen] = useState(false);
  const [newScore, setNewScore] = useState('');
  const [teacherComment, setTeacherComment] = useState('');

  useEffect(() => {
    const params = {};
    if (filters.test_id) params.test_id = filters.test_id;
    if (filters.priority) params.priority = filters.priority;
    params.limit = filters.limit;
    params.offset = filters.offset;

    dispatch(fetchEvaluations(params));
  }, [dispatch, filters]);

  const handleTestIdChange = (e) => {
    const value = e.target.value;
    setTestIdFilter(value);
    dispatch(setFilters({ test_id: value || null }));
  };

  const handlePriorityChange = (e) => {
    const value = e.target.value;
    setPriorityFilter(value);
    dispatch(setFilters({ priority: value || null }));
  };

  const handleOverrideClick = (evaluation) => {
    setSelectedEvaluation(evaluation);
    setNewScore(evaluation.ai_score?.toString() || '');
    setTeacherComment('');
    setOverrideDialogOpen(true);
  };

  const handleOverrideSubmit = async () => {
    if (!selectedEvaluation || !newScore) {
      alert('Please enter a new score');
      return;
    }

    const overrideData = {
      evaluation_id: selectedEvaluation.evaluation_id,
      question_number: selectedEvaluation.question_number,
      new_score: parseFloat(newScore),
      teacher_comment: teacherComment || 'Score adjusted by teacher',
      teacher_id: 'teacher_001', // TODO: Get from auth
      override_reason: 'teacher_review',
    };

    await dispatch(overrideScore(overrideData));
    if (!overrideError) {
      setOverrideDialogOpen(false);
      // Refresh evaluations
      dispatch(fetchEvaluations(filters));
    }
  };

  const getPriorityIcon = (priority) => {
    switch (priority?.toLowerCase()) {
      case 'high':
        return <HighPriorityIcon color="error" />;
      case 'medium':
        return <MediumPriorityIcon color="warning" />;
      case 'low':
        return <LowPriorityIcon color="info" />;
      default:
        return null;
    }
  };

  const getPriorityColor = (priority) => {
    switch (priority?.toLowerCase()) {
      case 'high':
        return 'error';
      case 'medium':
        return 'warning';
      case 'low':
        return 'info';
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
            Evaluations Review
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Review and manage AI evaluations requiring teacher attention
          </Typography>
        </Box>

        {/* Statistics Cards */}
        <Grid container spacing={2} sx={{ mb: 3 }}>
          <Grid item xs={12} sm={6} md={3}>
            <Card>
              <CardContent>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  Total Items
                </Typography>
                <Typography variant="h4" fontWeight="bold">
                  {totalItems}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Card>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <HighPriorityIcon color="error" />
                  <Box>
                    <Typography variant="body2" color="text.secondary">
                      High Priority
                    </Typography>
                    <Typography variant="h4" fontWeight="bold" color="error.main">
                      {highPriority}
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Card>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <MediumPriorityIcon color="warning" />
                  <Box>
                    <Typography variant="body2" color="text.secondary">
                      Medium Priority
                    </Typography>
                    <Typography variant="h4" fontWeight="bold" color="warning.main">
                      {mediumPriority}
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Card>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <LowPriorityIcon color="info" />
                  <Box>
                    <Typography variant="body2" color="text.secondary">
                      Low Priority
                    </Typography>
                    <Typography variant="h4" fontWeight="bold" color="info.main">
                      {lowPriority}
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        </Grid>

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
                  label="Filter by Priority"
                  value={priorityFilter}
                  onChange={handlePriorityChange}
                >
                  <MenuItem value="">All Priorities</MenuItem>
                  <MenuItem value="high">High Priority</MenuItem>
                  <MenuItem value="medium">Medium Priority</MenuItem>
                  <MenuItem value="low">Low Priority</MenuItem>
                </TextField>
              </Grid>
            </Grid>
          </CardContent>
        </Card>

        {/* Evaluations Table */}
        {evaluationsLoading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
            <CircularProgress />
          </Box>
        ) : evaluationsError ? (
          <Alert severity="error">{evaluationsError}</Alert>
        ) : evaluations.length === 0 ? (
          <Alert severity="info">No evaluations found matching the filters.</Alert>
        ) : (
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Priority</TableCell>
                  <TableCell>Evaluation ID</TableCell>
                  <TableCell>Test ID</TableCell>
                  <TableCell>Student</TableCell>
                  <TableCell>Question</TableCell>
                  <TableCell>AI Score</TableCell>
                  <TableCell>Max Marks</TableCell>
                  <TableCell>Confidence</TableCell>
                  <TableCell>Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {evaluations.map((evaluation, idx) => (
                  <TableRow key={idx} hover>
                    <TableCell>
                      <Chip
                        icon={getPriorityIcon(evaluation.priority)}
                        label={evaluation.priority || 'N/A'}
                        color={getPriorityColor(evaluation.priority)}
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" fontWeight="medium">
                        {evaluation.evaluation_id?.substring(0, 20)}...
                      </Typography>
                    </TableCell>
                    <TableCell>{evaluation.test_id}</TableCell>
                    <TableCell>
                      {evaluation.student_name || evaluation.student_id || 'N/A'}
                    </TableCell>
                    <TableCell>Q{evaluation.question_number}</TableCell>
                    <TableCell>
                      <Typography variant="body2" fontWeight="bold">
                        {evaluation.ai_score?.toFixed(1) || 'N/A'}
                      </Typography>
                    </TableCell>
                    <TableCell>{evaluation.max_marks || 'N/A'}</TableCell>
                    <TableCell>
                      <Chip
                        label={evaluation.confidence_level || 'N/A'}
                        size="small"
                        color={
                          evaluation.confidence_level === 'high'
                            ? 'success'
                            : evaluation.confidence_level === 'medium'
                            ? 'warning'
                            : 'default'
                        }
                      />
                    </TableCell>
                    <TableCell>
                      <IconButton
                        size="small"
                        color="primary"
                        onClick={() => handleOverrideClick(evaluation)}
                      >
                        <EditIcon />
                      </IconButton>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}

        {/* Override Score Dialog */}
        <Dialog
          open={overrideDialogOpen}
          onClose={() => setOverrideDialogOpen(false)}
          maxWidth="sm"
          fullWidth
        >
          <DialogTitle>Override Score</DialogTitle>
          <DialogContent>
            {selectedEvaluation && (
              <Box>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  Evaluation ID: {selectedEvaluation.evaluation_id}
                </Typography>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  Question: {selectedEvaluation.question_number}
                </Typography>
                <Typography variant="body2" color="text.secondary" gutterBottom sx={{ mb: 2 }}>
                  Current AI Score: {selectedEvaluation.ai_score?.toFixed(1)} / {selectedEvaluation.max_marks}
                </Typography>

                <TextField
                  fullWidth
                  label="New Score"
                  type="number"
                  value={newScore}
                  onChange={(e) => setNewScore(e.target.value)}
                  inputProps={{ min: 0, max: selectedEvaluation.max_marks, step: 0.5 }}
                  sx={{ mb: 2 }}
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

            {overrideError && (
              <Alert severity="error" sx={{ mt: 2 }}>
                {overrideError}
              </Alert>
            )}
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setOverrideDialogOpen(false)}>Cancel</Button>
            <Button
              variant="contained"
              onClick={handleOverrideSubmit}
              disabled={overrideLoading || !newScore}
            >
              {overrideLoading ? 'Saving...' : 'Save Override'}
            </Button>
          </DialogActions>
        </Dialog>
      </Container>
    </Box>
  );
};

export default Evaluations;

