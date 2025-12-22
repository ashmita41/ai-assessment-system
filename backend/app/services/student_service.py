"""
Student Service - Business Logic for Student Operations

This module implements all business logic for student-facing features:
- Test result retrieval with detailed feedback
- Answer-level detail viewing
- Performance history tracking
- Anonymous peer comparison
- Personalized improvement suggestions
- Available tests listing

Why we need this:
- Separates business logic from API routes
- Centralizes student data access patterns
- Filters data appropriately for student view (hides teacher-only info)
- Enables reusability and testing

Author: AI Assessment System
Date: December 22, 2025
"""

from typing import List, Dict, Any, Optional
from datetime import datetime

from app.database import get_collection
from app.schemas.db_schemas import (
    COLLECTION_EVALUATIONS,
    COLLECTION_SUBMISSIONS,
    COLLECTION_STUDENTS,
    COLLECTION_TESTS
)
from app.models.student import (
    StudentTestResult,
    AnswerFeedback,
    PerformanceHistory,
    TestSummary,
    PeerComparison,
    ImprovementSuggestions,
    ImprovementTip,
    AvailableTestsList,
    AvailableTest,
    TestStatus,
    PerformanceLevel,
    TrendDirection
)


# ============================================================================
# Student Service Class
# ============================================================================

class StudentService:
    """
    Service for student operations
    
    Provides methods for students to:
    - View their test results
    - Get detailed answer feedback
    - Track performance over time
    - Compare with peers anonymously
    - Receive improvement suggestions
    """
    
    def __init__(self):
        """
        Initialize student service with database collections
        """
        self.evaluations_coll = get_collection(COLLECTION_EVALUATIONS)
        self.submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
        self.students_coll = get_collection(COLLECTION_STUDENTS)
        self.tests_coll = get_collection(COLLECTION_TESTS)
        
        print("✓ Student Service initialized")
    
    # ========================================================================
    # Test Result Retrieval
    # ========================================================================
    
    async def get_student_result(
        self,
        student_id: str,
        test_id: str
    ) -> Dict[str, Any]:
        """
        Get complete test result for a student
        
        Args:
            student_id: Student identifier
            test_id: Test identifier
            
        Returns:
            Dict with StudentTestResult data
            
        Process:
        1. Validate student exists
        2. Find evaluation for this student and test
        3. Get test details (questions, max marks)
        4. Get submission metadata
        5. Format answer feedback (hide teacher review process)
        6. Return complete result with all answers
        """
        print(f"\n{'='*70}")
        print(f"📊 Getting Result: Student {student_id}, Test {test_id}")
        print(f"{'='*70}")
        
        # Validate student
        student = self.students_coll.find_one({"student_id": student_id})
        if not student:
            raise ValueError(f"Student not found: {student_id}")
        
        # Find submission (contains evaluation data)
        submission = self.submissions_coll.find_one({
            "student_id": student_id,
            "test_id": test_id
        })
        
        if not submission:
            raise ValueError(f"No result found for student {student_id} in test {test_id}")
        
        # Try to get detailed evaluation from evaluations collection if it exists
        evaluation = None
        evaluation_id = submission.get("evaluation_id")
        if evaluation_id:
            evaluation = self.evaluations_coll.find_one({"evaluation_id": evaluation_id})
        
        # Get test details
        test = self.tests_coll.find_one({"test_id": test_id})
        test_name = test.get("subject", "Test") if test else test_id
        subject = test.get("subject") if test else None
        class_section = test.get("class_section") if test else None
        
        # Format answers with feedback
        answers = []
        
        # Check if we have detailed evaluation or just submission data
        if evaluation and evaluation.get("answer_evaluations"):
            # Use detailed evaluation data
            for answer_eval in evaluation.get("answer_evaluations", []):
                # Determine final score (teacher override if exists, else AI)
                if answer_eval.get("teacher_score") is not None:
                    final_score = answer_eval.get("teacher_score")
                    feedback = answer_eval.get("teacher_comment", "")
                else:
                    final_score = answer_eval.get("ai_score", 0)
                    feedback = answer_eval.get("ai_justification", "")
                
                # Get model answer if available
                model_answer = answer_eval.get("model_answer")
                
                # Create answer feedback
                answer_feedback = {
                    "question_number": answer_eval.get("question_number"),
                    "question_text": answer_eval.get("question_text", ""),
                    "max_marks": answer_eval.get("max_marks", 0),
                    "student_answer": answer_eval.get("student_answer", ""),
                    "score": final_score,
                    "feedback": feedback,
                    "key_points_matched": answer_eval.get("key_points_matched", []),
                    "key_points_missed": answer_eval.get("key_points_missed", []),
                    "model_answer": model_answer,
                    "confidence": answer_eval.get("confidence_level", "medium")
                }
                answers.append(answer_feedback)
        else:
            # Use submission data (extracted answers only, no detailed evaluation yet)
            for extracted_answer in submission.get("extracted_answers", []):
                answer_feedback = {
                    "question_number": extracted_answer.get("question_number"),
                    "question_text": f"Question {extracted_answer.get('question_number')}",
                    "max_marks": submission.get("max_marks", 50) / len(submission.get("extracted_answers", [])),
                    "student_answer": extracted_answer.get("answer_text", ""),
                    "score": 0,  # No score yet if no evaluation
                    "feedback": "Evaluation pending",
                    "key_points_matched": [],
                    "key_points_missed": [],
                    "model_answer": None,
                    "confidence": "pending"
                }
                answers.append(answer_feedback)
        
        # Get scores - prefer evaluation data, fallback to submission data
        if evaluation:
            total_score = evaluation.get("total_final_score", submission.get("ai_score", 0))
            max_marks = evaluation.get("total_max_marks", submission.get("max_marks", 50))
            percentage = evaluation.get("percentage", submission.get("percentage", 0))
            evaluation_date = evaluation.get("evaluated_at")
            teacher_comment = evaluation.get("teacher_overall_comment")
        else:
            total_score = submission.get("ai_score", 0)
            max_marks = submission.get("max_marks", 50)
            percentage = submission.get("percentage", 0)
            evaluation_date = submission.get("processed_at")
            teacher_comment = None
        
        # Determine status
        status = TestStatus.PASS if percentage >= 50 else TestStatus.FAIL
        
        print(f"  ✓ Found result: {percentage:.1f}% ({status.value})")
        print(f"  ✓ Answers: {len(answers)}")
        print(f"{'='*70}\n")
        
        return {
            "test_id": test_id,
            "test_name": test_name,
            "subject": subject,
            "class_section": class_section,
            "student_id": student_id,
            "student_name": student.get("name", ""),
            "roll_number": student.get("roll_number", ""),
            "submission_id": submission.get("submission_id", ""),
            "submission_date": submission.get("submission_timestamp") or submission.get("uploaded_at"),
            "evaluation_date": evaluation_date,
            "total_score": total_score,
            "max_marks": max_marks,
            "percentage": percentage,
            "status": status.value,
            "answers": answers,
            "teacher_comment": teacher_comment
        }
    
    # ========================================================================
    # Answer Detail
    # ========================================================================
    
    async def get_answer_detail(
        self,
        student_id: str,
        evaluation_id: str,
        question_number: int
    ) -> Dict[str, Any]:
        """
        Get detailed feedback for a specific answer
        
        Args:
            student_id: Student identifier
            evaluation_id: Evaluation identifier
            question_number: Question to view
            
        Returns:
            Dict with AnswerFeedback data
            
        Provides deeper insight into one answer for learning purposes.
        """
        print(f"\n📝 Getting Answer Detail: Q{question_number}")
        
        # Get evaluation
        evaluation = self.evaluations_coll.find_one({
            "evaluation_id": evaluation_id,
            "student_id": student_id  # Security: ensure student can only access their own
        })
        
        if not evaluation:
            raise ValueError(f"Evaluation not found or access denied")
        
        # Find the specific answer
        answer_eval = None
        for answer in evaluation.get("answer_evaluations", []):
            if answer.get("question_number") == question_number:
                answer_eval = answer
                break
        
        if not answer_eval:
            raise ValueError(f"Question {question_number} not found in evaluation")
        
        # Format detailed feedback
        if answer_eval.get("teacher_score") is not None:
            final_score = answer_eval.get("teacher_score")
            feedback = answer_eval.get("teacher_comment", "")
        else:
            final_score = answer_eval.get("ai_score", 0)
            feedback = answer_eval.get("ai_justification", "")
        
        print(f"  ✓ Score: {final_score}/{answer_eval.get('max_marks', 0)}")
        
        return {
            "question_number": question_number,
            "question_text": answer_eval.get("question_text", ""),
            "max_marks": answer_eval.get("max_marks", 0),
            "student_answer": answer_eval.get("student_answer", ""),
            "score": final_score,
            "feedback": feedback,
            "key_points_matched": answer_eval.get("key_points_matched", []),
            "key_points_missed": answer_eval.get("key_points_missed", []),
            "model_answer": answer_eval.get("model_answer"),
            "confidence": answer_eval.get("confidence_level", "medium")
        }
    
    # ========================================================================
    # Performance History
    # ========================================================================
    
    async def get_performance_history(
        self,
        student_id: str,
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        Get student's performance history across tests
        
        Args:
            student_id: Student identifier
            limit: Number of recent tests to return
            
        Returns:
            Dict with PerformanceHistory data
            
        Shows:
        - All tests taken
        - Overall statistics
        - Trend analysis
        - Performance level
        """
        print(f"\n{'='*70}")
        print(f"📈 Performance History: Student {student_id}")
        print(f"{'='*70}")
        
        # Get student
        student = self.students_coll.find_one({"student_id": student_id})
        if not student:
            raise ValueError(f"Student not found: {student_id}")
        
        # Get all submissions for this student (they contain evaluation data)
        submissions = list(
            self.submissions_coll.find({"student_id": student_id})
            .sort("processed_at", -1)
        )
        
        if not submissions:
            print(f"  ⚠ No tests found for student")
            return self._empty_performance_history(student)
        
        # Calculate overall statistics
        percentages = [s.get("percentage", 0) for s in submissions if s.get("percentage")]
        average_percentage = sum(percentages) / len(percentages) if percentages else 0
        highest_percentage = max(percentages) if percentages else 0
        lowest_percentage = min(percentages) if percentages else 0
        
        # Determine trend
        trend = self._calculate_trend(percentages)
        
        # Determine performance level
        performance_level = self._calculate_performance_level(average_percentage)
        
        # Format recent tests
        recent_tests = []
        for i, sub in enumerate(submissions[:limit]):
            # Get test details
            test = self.tests_coll.find_one({"test_id": sub.get("test_id")})
            test_name = test.get("subject", "Test") if test else sub.get("test_id", "Test")
            subject = test.get("subject") if test else None
            
            # Determine status
            percentage = sub.get("percentage", 0)
            status = TestStatus.PASS if percentage >= 50 else TestStatus.FAIL
            
            # Get date - try multiple field names
            date_str = sub.get("processed_at") or sub.get("submission_timestamp") or ""
            if isinstance(date_str, dict) and "$date" in date_str:
                date_str = date_str["$date"]
            date_only = str(date_str)[:10] if date_str else ""
            
            recent_tests.append({
                "test_id": sub.get("test_id"),
                "test_name": test_name,
                "subject": subject,
                "date": date_only,
                "score": sub.get("ai_score", 0),
                "max_marks": sub.get("max_marks", 50),
                "percentage": percentage,
                "status": status.value,
                "rank": None  # TODO: Calculate class rank
            })
        
        print(f"  Tests Taken: {len(submissions)}")
        print(f"  Average: {average_percentage:.1f}%")
        print(f"  Trend: {trend.value}")
        print(f"  Level: {performance_level.value}")
        print(f"{'='*70}\n")
        
        return {
            "student_id": student_id,
            "student_name": student.get("name", ""),
            "roll_number": student.get("roll_number", ""),
            "class_section": student.get("class_section", ""),
            "tests_taken": len(submissions),
            "average_percentage": average_percentage,
            "highest_percentage": highest_percentage,
            "lowest_percentage": lowest_percentage,
            "trend": trend.value,
            "recent_tests": recent_tests,
            "performance_level": performance_level.value
        }
    
    # ========================================================================
    # Peer Comparison
    # ========================================================================
    
    async def get_peer_comparison(
        self,
        student_id: str,
        test_id: str
    ) -> Dict[str, Any]:
        """
        Compare student's performance with class (anonymous)
        
        Args:
            student_id: Student identifier
            test_id: Test to compare
            
        Returns:
            Dict with PeerComparison data
            
        Shows:
        - Student's score
        - Class statistics (no names)
        - Percentile ranking
        - Score distribution
        """
        print(f"\n{'='*70}")
        print(f"📊 Peer Comparison: Student {student_id}, Test {test_id}")
        print(f"{'='*70}")
        
        # Get student's submission (contains evaluation data)
        student_sub = self.submissions_coll.find_one({
            "student_id": student_id,
            "test_id": test_id
        })
        
        if not student_sub:
            raise ValueError(f"No result found for student in this test")
        
        student_score = student_sub.get("ai_score", 0)
        student_percentage = student_sub.get("percentage", 0)
        max_marks = student_sub.get("max_marks", 50)
        
        # Get all submissions for this test (class)
        class_subs = list(self.submissions_coll.find({"test_id": test_id}))
        
        if len(class_subs) < 2:
            print(f"  ⚠ Not enough data for comparison")
            raise ValueError("Not enough students have completed this test for comparison")
        
        # Calculate class statistics
        scores = [s.get("ai_score", 0) for s in class_subs]
        percentages = [s.get("percentage", 0) for s in class_subs]
        
        class_average = sum(scores) / len(scores)
        class_median = sorted(scores)[len(scores) // 2]
        class_highest = max(scores)
        class_lowest = min(scores)
        
        # Calculate percentile (what % of students did this student beat)
        students_below = sum(1 for s in scores if s < student_score)
        percentile = int((students_below / len(scores)) * 100)
        
        # Determine performance vs class
        if student_percentage >= 90:
            performance_vs_class = PerformanceLevel.EXCELLENT
        elif student_percentage >= class_average + 10:
            performance_vs_class = PerformanceLevel.ABOVE_AVERAGE
        elif student_percentage >= class_average - 10:
            performance_vs_class = PerformanceLevel.AVERAGE
        elif student_percentage >= 35:
            performance_vs_class = PerformanceLevel.BELOW_AVERAGE
        else:
            performance_vs_class = PerformanceLevel.NEEDS_IMPROVEMENT
        
        # Calculate score distribution
        score_distribution = {
            "90-100": sum(1 for p in percentages if p >= 90),
            "80-89": sum(1 for p in percentages if 80 <= p < 90),
            "70-79": sum(1 for p in percentages if 70 <= p < 80),
            "60-69": sum(1 for p in percentages if 60 <= p < 70),
            "below_60": sum(1 for p in percentages if p < 60)
        }
        
        print(f"  Student: {student_percentage:.1f}%")
        print(f"  Class Avg: {class_average/max_marks*100:.1f}%")
        print(f"  Percentile: {percentile}")
        print(f"  Performance: {performance_vs_class.value}")
        print(f"{'='*70}\n")
        
        return {
            "student_score": student_score,
            "student_percentage": student_percentage,
            "class_average": class_average,
            "class_median": class_median,
            "class_highest": class_highest,
            "class_lowest": class_lowest,
            "percentile": percentile,
            "performance_vs_class": performance_vs_class.value,
            "score_distribution": score_distribution,
            "total_students": len(class_evals)
        }
    
    # ========================================================================
    # Improvement Suggestions
    # ========================================================================
    
    async def generate_improvement_suggestions(
        self,
        student_id: str,
        test_id: str
    ) -> Dict[str, Any]:
        """
        Generate personalized improvement suggestions
        
        Args:
            student_id: Student identifier
            test_id: Test to analyze
            
        Returns:
            Dict with ImprovementSuggestions data
            
        Analyzes:
        - Questions with low scores
        - Key points missed
        - Common patterns
        - Generates actionable suggestions
        """
        print(f"\n{'='*70}")
        print(f"💡 Generating Suggestions: Student {student_id}")
        print(f"{'='*70}")
        
        # Get submission (contains evaluation data)
        submission = self.submissions_coll.find_one({
            "student_id": student_id,
            "test_id": test_id
        })
        
        if not submission:
            raise ValueError(f"No result found for analysis")
        
        # Calculate overall performance
        percentage = submission.get("percentage", 0)
        performance_level = self._calculate_performance_level(percentage)
        
        # Try to get detailed evaluation
        evaluation = None
        evaluation_id = submission.get("evaluation_id")
        if evaluation_id:
            evaluation = self.evaluations_coll.find_one({"evaluation_id": evaluation_id})
        
        # Analyze answers
        suggestions = []
        strengths = []
        weak_areas = []
        
        # Use evaluation data if available, otherwise use submission data
        answers_to_analyze = []
        if evaluation and evaluation.get("answer_evaluations"):
            answers_to_analyze = evaluation.get("answer_evaluations", [])
        elif submission.get("extracted_answers"):
            # Convert extracted answers to analysis format
            for ans in submission.get("extracted_answers", []):
                answers_to_analyze.append({
                    "question_number": ans.get("question_number"),
                    "final_score": 0,  # Not evaluated yet
                    "ai_score": 0,
                    "max_marks": submission.get("max_marks", 50) / len(submission.get("extracted_answers", [])),
                    "key_points_missed": []
                })
        
        for answer in answers_to_analyze:
            q_num = answer.get("question_number")
            score = answer.get("final_score", answer.get("ai_score", 0))
            max_marks = answer.get("max_marks", 1)
            percentage_on_q = (score / max_marks * 100) if max_marks > 0 else 0
            
            # Identify strengths (>80%)
            if percentage_on_q >= 80:
                strengths.append(f"Question {q_num}: Strong understanding")
            
            # Identify weak areas (<60%)
            elif percentage_on_q < 60:
                weak_areas.append(f"Question {q_num}: Needs improvement")
                
                # Generate specific suggestion
                missed_points = answer.get("key_points_missed", [])
                if missed_points:
                    suggestions.append({
                        "category": "concept_review",
                        "title": f"Review concepts for Question {q_num}",
                        "description": f"Focus on: {', '.join(missed_points[:3])}",
                        "priority": "high" if percentage_on_q < 40 else "medium",
                        "questions_affected": [q_num],
                        "topics": missed_points[:3]
                    })
        
        # Add general suggestion based on overall performance
        if percentage < 50:
            suggestions.insert(0, {
                "category": "concept_review",
                "title": "Review fundamental concepts",
                "description": "Focus on understanding basic concepts before moving to advanced topics",
                "priority": "high",
                "questions_affected": [],
                "topics": ["fundamentals"]
            })
        elif percentage < 75:
            suggestions.append({
                "category": "practice_needed",
                "title": "Practice detailed explanations",
                "description": "Work on providing complete answers with all key points",
                "priority": "medium",
                "questions_affected": [],
                "topics": ["explanation skills"]
            })
        
        # Generate summary
        if performance_level == PerformanceLevel.EXCELLENT:
            summary = "Excellent performance! Keep up the great work and challenge yourself with harder problems."
        elif performance_level == PerformanceLevel.ABOVE_AVERAGE:
            summary = "Good performance overall. Focus on covering all key points in your answers."
        elif performance_level == PerformanceLevel.AVERAGE:
            summary = "Satisfactory performance. Review the concepts you missed and practice more."
        else:
            summary = "There's room for improvement. Focus on understanding fundamental concepts first."
        
        print(f"  Performance: {performance_level.value}")
        print(f"  Suggestions: {len(suggestions)}")
        print(f"  Strengths: {len(strengths)}")
        print(f"  Weak Areas: {len(weak_areas)}")
        print(f"{'='*70}\n")
        
        return {
            "student_id": student_id,
            "test_id": test_id,
            "overall_performance": performance_level.value,
            "summary": summary,
            "suggestions": suggestions,
            "strengths": strengths,
            "weak_areas": weak_areas
        }
    
    # ========================================================================
    # Available Tests
    # ========================================================================
    
    async def get_available_tests(
        self,
        student_id: str
    ) -> Dict[str, Any]:
        """
        Get list of tests available to student
        
        Args:
            student_id: Student identifier
            
        Returns:
            Dict with AvailableTestsList data
            
        Shows:
        - Completed tests with scores
        - Pending tests
        """
        print(f"\n{'='*70}")
        print(f"📚 Available Tests: Student {student_id}")
        print(f"{'='*70}")
        
        # Get student
        student = self.students_coll.find_one({"student_id": student_id})
        if not student:
            raise ValueError(f"Student not found: {student_id}")
        
        class_section = student.get("class_section", "")
        
        # Get all tests for this class (or all tests if class_section not set)
        if class_section:
            all_tests = list(self.tests_coll.find({"class_section": class_section}))
        else:
            all_tests = list(self.tests_coll.find())
        
        # Get student's submissions
        submissions = {s["test_id"]: s for s in self.submissions_coll.find({"student_id": student_id})}
        
        completed_tests = []
        pending_tests = []
        
        for test in all_tests:
            test_id = test.get("test_id")
            
            # Check if student completed this test
            if test_id in submissions:
                submission = submissions[test_id]
                # Get date
                date_str = submission.get("processed_at") or submission.get("submission_timestamp") or ""
                if isinstance(date_str, dict) and "$date" in date_str:
                    date_str = date_str["$date"]
                date_only = str(date_str)[:10] if date_str else ""
                
                completed_tests.append({
                    "test_id": test_id,
                    "test_name": test.get("subject", test_id),
                    "subject": test.get("subject"),
                    "class_section": test.get("class_section"),
                    "is_completed": True,
                    "submission_date": date_only,
                    "score": submission.get("ai_score", 0),
                    "percentage": submission.get("percentage", 0),
                    "total_marks": submission.get("max_marks", 50),
                    "number_of_questions": len(submission.get("extracted_answers", []))
                })
            else:
                # Pending test
                questions = test.get("question_structure", {}).get("questions", [])
                pending_tests.append({
                    "test_id": test_id,
                    "test_name": test.get("subject", test_id),
                    "subject": test.get("subject"),
                    "class_section": test.get("class_section"),
                    "is_completed": False,
                    "submission_date": None,
                    "score": None,
                    "percentage": None,
                    "total_marks": sum(q.get("max_marks", 0) for q in questions) if questions else 50,
                    "number_of_questions": len(questions)
                })
        
        print(f"  Completed: {len(completed_tests)}")
        print(f"  Pending: {len(pending_tests)}")
        print(f"{'='*70}\n")
        
        return {
            "student_id": student_id,
            "completed_tests": completed_tests,
            "pending_tests": pending_tests,
            "total_tests": len(all_tests)
        }
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    def _calculate_trend(self, percentages: List[float]) -> TrendDirection:
        """
        Calculate performance trend from percentage history
        
        Compares recent performance to older performance
        """
        if len(percentages) < 3:
            return TrendDirection.INSUFFICIENT_DATA
        
        # Compare recent (first 2) to older (last 2)
        recent_avg = sum(percentages[:2]) / 2
        older_avg = sum(percentages[-2:]) / 2
        
        if recent_avg > older_avg + 5:
            return TrendDirection.IMPROVING
        elif recent_avg < older_avg - 5:
            return TrendDirection.DECLINING
        else:
            return TrendDirection.STABLE
    
    def _calculate_performance_level(self, percentage: float) -> PerformanceLevel:
        """
        Determine performance level from percentage
        """
        if percentage >= 90:
            return PerformanceLevel.EXCELLENT
        elif percentage >= 75:
            return PerformanceLevel.ABOVE_AVERAGE
        elif percentage >= 50:
            return PerformanceLevel.AVERAGE
        elif percentage >= 35:
            return PerformanceLevel.BELOW_AVERAGE
        else:
            return PerformanceLevel.NEEDS_IMPROVEMENT
    
    def _empty_performance_history(self, student: Dict[str, Any]) -> Dict[str, Any]:
        """
        Return empty performance history when no tests found
        """
        return {
            "student_id": student.get("student_id", ""),
            "student_name": student.get("name", ""),
            "roll_number": student.get("roll_number", ""),
            "class_section": student.get("class_section", ""),
            "tests_taken": 0,
            "average_percentage": 0,
            "highest_percentage": 0,
            "lowest_percentage": 0,
            "trend": TrendDirection.INSUFFICIENT_DATA.value,
            "recent_tests": [],
            "performance_level": PerformanceLevel.AVERAGE.value
        }

