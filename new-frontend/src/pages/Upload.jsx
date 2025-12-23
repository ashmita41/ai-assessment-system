/**
 * Upload Page with Material UI
 * 
 * Comprehensive upload interface with tabs for:
 * - Question Paper
 * - Answer Key
 * - Student Submissions
 * 
 * Features:
 * - File drag & drop
 * - Progress tracking
 * - Validation before upload
 * - Success/error feedback
 * - Test ID selection
 */

import { useState, useCallback, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useSelector, useDispatch } from 'react-redux';
import {
  Box,
  Container,
  Typography,
  Tabs,
  Tab,
  Paper,
  TextField,
  Button,
  LinearProgress,
  Alert,
  Card,
  CardContent,
  IconButton,
  Chip,
  Divider,
} from '@mui/material';
import {
  Description as DescriptionIcon,
  Key as KeyIcon,
  Assignment as AssignmentIcon,
  CloudUpload as CloudUploadIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  Delete as DeleteIcon,
  Info as InfoIcon,
} from '@mui/icons-material';
import {
  uploadQuestionPaper,
  uploadAnswerKey,
  uploadStudentSubmission,
  setQuestionPaperFile,
  setQuestionPaperTestId,
  setAnswerKeyFile,
  setAnswerKeyTestId,
  setSubmissionFile,
  setSubmissionTestId,
  setSubmissionStudentCount,
  setSubmissionNotes,
  clearQuestionPaper,
  clearAnswerKey,
  clearSubmission,
} from '../store/slices/uploadSlice';
import TestUploadStatus from '../components/upload/TestUploadStatus';

const Upload = () => {
  const dispatch = useDispatch();
  const { questionPaper, answerKey, submission } = useSelector((state) => state.upload);
  const [activeTab, setActiveTab] = useState(0);
  const [dragActive, setDragActive] = useState(false);
  const [refreshStatus, setRefreshStatus] = useState(0);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  // Pre-fill test ID from URL query parameter
  useEffect(() => {
    const testIdFromUrl = searchParams.get('test_id');
    if (testIdFromUrl) {
      // Set test ID for all three upload types
      dispatch(setQuestionPaperTestId(testIdFromUrl));
      dispatch(setAnswerKeyTestId(testIdFromUrl));
      dispatch(setSubmissionTestId(testIdFromUrl));
    }
  }, [searchParams, dispatch]);

  // Handle file selection
  const handleFileSelect = useCallback((file, uploadType) => {
    if (!file) return;
    
    // Validate file type
    if (file.type !== 'application/pdf') {
      alert('Only PDF files are allowed');
      return;
    }

    // Set file based on upload type
    if (uploadType === 'questionPaper') {
      dispatch(setQuestionPaperFile(file));
    } else if (uploadType === 'answerKey') {
      dispatch(setAnswerKeyFile(file));
    } else if (uploadType === 'submission') {
      dispatch(setSubmissionFile(file));
    }
  }, [dispatch]);

  // Handle drag and drop
  const handleDrag = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e, uploadType) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelect(e.dataTransfer.files[0], uploadType);
    }
  }, [handleFileSelect]);

  // Handle upload with progress
  const handleUpload = async (uploadType) => {
    const uploadActions = {
      questionPaper: () => {
        if (!questionPaper.file || !questionPaper.testId) {
          alert('Please select a file and enter Test ID');
          return;
        }
        dispatch(uploadQuestionPaper({
          file: questionPaper.file,
          testId: questionPaper.testId,
        })).then(() => {
          setRefreshStatus((prev) => prev + 1);
        });
      },
      answerKey: () => {
        if (!answerKey.file || !answerKey.testId) {
          alert('Please select a file and enter Test ID');
          return;
        }
        dispatch(uploadAnswerKey({
          file: answerKey.file,
          testId: answerKey.testId,
        })).then(() => {
          setRefreshStatus((prev) => prev + 1);
        });
      },
      submission: () => {
        if (!submission.file || !submission.testId) {
          alert('Please select a file and enter Test ID');
          return;
        }
        dispatch(uploadStudentSubmission({
          file: submission.file,
          testId: submission.testId,
          studentCount: submission.studentCount,
          notes: submission.notes,
        }))
          .unwrap()
          .then((data) => {
            setRefreshStatus((prev) => prev + 1);
            const submissionId =
              (data && Array.isArray(data.submission_ids) && data.submission_ids[0]) ||
              data?.batch_id;
            const testId = submission.testId;
            
            if (submissionId) {
              // Redirect to evaluation results page with both submission_id and test_id
              navigate(`/evaluation-results?submission_id=${submissionId}&test_id=${testId}`);
            }
          })
          .catch(() => {
            // Error will already be reflected in state; no-op here
          });
      },
    };

    uploadActions[uploadType]?.();
  };

  // Format file size
  const formatFileSize = (bytes) => {
    if (!bytes) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  };

  // File Input Component
  const FileUploadArea = ({ uploadType, onFileSelect }) => {
    const currentFile = uploadType === 'questionPaper' ? questionPaper.file :
                       uploadType === 'answerKey' ? answerKey.file :
                       submission.file;

    return (
      <Box
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={(e) => handleDrop(e, uploadType)}
        sx={{
          border: '2px dashed',
          borderColor: dragActive ? 'primary.main' : 'grey.300',
          borderRadius: 2,
          p: 4,
          textAlign: 'center',
          bgcolor: dragActive ? 'action.hover' : 'background.paper',
          transition: 'all 0.3s',
          cursor: 'pointer',
          '&:hover': {
            borderColor: 'primary.main',
            bgcolor: 'action.hover',
          },
        }}
        onClick={() => document.getElementById(`file-input-${uploadType}`).click()}
      >
        <input
          id={`file-input-${uploadType}`}
          type="file"
          accept="application/pdf"
          style={{ display: 'none' }}
          onChange={(e) => {
            if (e.target.files && e.target.files[0]) {
              onFileSelect(e.target.files[0], uploadType);
            }
          }}
        />
        <CloudUploadIcon sx={{ fontSize: 48, color: 'primary.main', mb: 2 }} />
        <Typography variant="h6" gutterBottom>
          {currentFile ? currentFile.name : 'Drag & Drop PDF file here'}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          or click to browse
        </Typography>
        {currentFile && (
          <Box sx={{ mt: 2 }}>
            <Chip
              icon={<DescriptionIcon />}
              label={`${currentFile.name} (${formatFileSize(currentFile.size)})`}
              onDelete={() => {
                if (uploadType === 'questionPaper') dispatch(clearQuestionPaper());
                else if (uploadType === 'answerKey') dispatch(clearAnswerKey());
                else dispatch(clearSubmission());
              }}
              color="primary"
              variant="outlined"
            />
          </Box>
        )}
      </Box>
    );
  };

  // Upload Tab Content
  const UploadTabContent = ({ uploadType, title, icon, description }) => {
    const currentState = uploadType === 'questionPaper' ? questionPaper :
                        uploadType === 'answerKey' ? answerKey :
                        submission;
    const testId = uploadType === 'questionPaper' ? questionPaper.testId :
                   uploadType === 'answerKey' ? answerKey.testId :
                   submission.testId;

    return (
      <Box sx={{ mt: 3 }}>
        <Paper sx={{ p: 3 }}>
          {/* Header */}
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 3 }}>
            {icon}
            <Box>
              <Typography variant="h5" fontWeight="bold">
                {title}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                {description}
              </Typography>
            </Box>
          </Box>

          <Divider sx={{ mb: 3 }} />

          {/* Test ID Input */}
          <TextField
            fullWidth
            label="Test ID"
            value={testId}
            onChange={(e) => {
              if (uploadType === 'questionPaper') dispatch(setQuestionPaperTestId(e.target.value));
              else if (uploadType === 'answerKey') dispatch(setAnswerKeyTestId(e.target.value));
              else dispatch(setSubmissionTestId(e.target.value));
            }}
            placeholder="Enter test ID (e.g., Class_5_Science_Test)"
            sx={{ mb: 3 }}
            required
          />

          {/* File Upload Area */}
          <FileUploadArea
            uploadType={uploadType}
            onFileSelect={handleFileSelect}
          />

          {/* Additional Fields for Submission */}
          {uploadType === 'submission' && (
            <>
              <TextField
                fullWidth
                label="Expected Student Count (Optional)"
                type="number"
                value={submission.studentCount || ''}
                onChange={(e) => dispatch(setSubmissionStudentCount(e.target.value ? parseInt(e.target.value) : null))}
                placeholder="Number of students in combined PDF"
                sx={{ mt: 3 }}
                helperText="Leave empty if single student submission"
              />
              <TextField
                fullWidth
                label="Notes (Optional)"
                multiline
                rows={3}
                value={submission.notes}
                onChange={(e) => dispatch(setSubmissionNotes(e.target.value))}
                placeholder="Additional notes about this submission"
                sx={{ mt: 2 }}
              />
            </>
          )}

          {/* Upload Progress */}
          {currentState.uploading && (
            <Box sx={{ mt: 3 }}>
              <Typography variant="body2" color="text.secondary" gutterBottom>
                Uploading... {currentState.progress}%
              </Typography>
              <LinearProgress variant="determinate" value={currentState.progress} sx={{ mt: 1 }} />
            </Box>
          )}

          {/* Success Message */}
          {currentState.result && (
            <Alert severity="success" sx={{ mt: 3 }} icon={<CheckCircleIcon />}>
              <Typography variant="subtitle2" fontWeight="bold">
                Upload Successful!
              </Typography>
              <Typography variant="body2">
                {currentState.result.message || 'File uploaded successfully'}
              </Typography>
              {currentState.result.question_paper_s3_url && (
                <Typography variant="caption" display="block" sx={{ mt: 1 }}>
                  S3 URL: {currentState.result.question_paper_s3_url}
                </Typography>
              )}
              {currentState.result.answer_key_s3_url && (
                <Typography variant="caption" display="block" sx={{ mt: 1 }}>
                  S3 URL: {currentState.result.answer_key_s3_url}
                </Typography>
              )}
              {currentState.result.batch_id && (
                <Typography variant="caption" display="block" sx={{ mt: 1 }}>
                  Batch ID: {currentState.result.batch_id}
                </Typography>
              )}
            </Alert>
          )}

          {/* Error Message */}
          {currentState.error && (
            <Alert severity="error" sx={{ mt: 3 }} icon={<ErrorIcon />}>
              <Typography variant="subtitle2" fontWeight="bold">
                Upload Failed
              </Typography>
              <Typography variant="body2">
                {currentState.error}
              </Typography>
            </Alert>
          )}

          {/* Upload Button */}
          <Box sx={{ mt: 3, display: 'flex', gap: 2 }}>
            <Button
              variant="contained"
              size="large"
              startIcon={<CloudUploadIcon />}
              onClick={() => handleUpload(uploadType)}
              disabled={!currentState.file || !testId || currentState.uploading}
              fullWidth
            >
              {currentState.uploading ? 'Uploading...' : 'Upload File'}
            </Button>
            {(currentState.file || currentState.result) && (
              <Button
                variant="outlined"
                onClick={() => {
                  if (uploadType === 'questionPaper') dispatch(clearQuestionPaper());
                  else if (uploadType === 'answerKey') dispatch(clearAnswerKey());
                  else dispatch(clearSubmission());
                }}
              >
                Clear
              </Button>
            )}
          </Box>

          {/* Info Alert */}
          <Alert severity="info" icon={<InfoIcon />} sx={{ mt: 3 }}>
            <Typography variant="body2">
              <strong>Note:</strong> File processing happens in the background. 
              You can check the processing status using the submission ID or test ID.
            </Typography>
          </Alert>

          {/* Test Upload Status - Shown within each tab */}
          {testId && (
            <TestUploadStatus testId={testId} onRefresh={refreshStatus} />
          )}
        </Paper>
      </Box>
    );
  };

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
      <Container maxWidth="lg">
        {/* Header */}
        <Box sx={{ mb: 4 }}>
          <Typography variant="h4" fontWeight="bold" gutterBottom>
            Upload Materials
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Upload question papers, answer keys, and student submissions
          </Typography>
          {searchParams.get('test_id') && (
            <Alert severity="info" sx={{ mt: 2 }}>
              <Typography variant="body2">
                <strong>Working on:</strong> {searchParams.get('test_id')}
              </Typography>
            </Alert>
          )}
        </Box>

        {/* Tabs */}
        <Paper sx={{ mb: 3 }}>
          <Tabs
            value={activeTab}
            onChange={(e, newValue) => setActiveTab(newValue)}
            variant="fullWidth"
          >
            <Tab
              icon={<DescriptionIcon />}
              iconPosition="start"
              label="Question Paper"
            />
            <Tab
              icon={<KeyIcon />}
              iconPosition="start"
              label="Answer Key"
            />
            <Tab
              icon={<AssignmentIcon />}
              iconPosition="start"
              label="Student Submission"
            />
          </Tabs>
        </Paper>

        {/* Tab Content */}
        {activeTab === 0 && (
          <UploadTabContent
            uploadType="questionPaper"
            title="Upload Question Paper"
            icon={<DescriptionIcon sx={{ fontSize: 40, color: 'primary.main' }} />}
            description="Upload the question paper PDF for a test. The system will extract questions automatically."
          />
        )}

        {activeTab === 1 && (
          <UploadTabContent
            uploadType="answerKey"
            title="Upload Answer Key"
            icon={<KeyIcon sx={{ fontSize: 40, color: 'primary.main' }} />}
            description="Upload the answer key PDF with model answers. Required before accepting student submissions."
          />
        )}

        {activeTab === 2 && (
          <UploadTabContent
            uploadType="submission"
            title="Upload Student Submission"
            icon={<AssignmentIcon sx={{ fontSize: 40, color: 'primary.main' }} />}
            description="Upload student answer sheets (single or combined). The system will extract and evaluate answers."
          />
        )}
      </Container>
    </Box>
  );
};

export default Upload;

