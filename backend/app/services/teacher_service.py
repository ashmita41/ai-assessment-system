"""
Teacher Service - Business Logic for Teacher Operations

This module implements all business logic for teacher-facing features:
- Review queue generation and prioritization
- Score override processing and validation
- Class performance analytics calculation
- Student performance history compilation

Why we need this:
- Separates business logic from API routes (clean architecture)
- Makes testing easier (can test logic without HTTP layer)
- Enables reusability across different interfaces
- Centralizes teacher-specific operations

Author: AI Assessment System
Date: December 22, 2025
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from bson import ObjectId

from app.database import get_collection
from app.schemas.db_schemas import (
    COLLECTION_EVALUATIONS,
    COLLECTION_SUBMISSIONS,
    COLLECTION_STUDENTS,
    COLLECTION_TESTS
)
from app.models.teacher import (
    ReviewQueueItem,
    ReviewPriority,
    QuestionStatistics,
    DifficultyLevel,
    TestResult
)


# ============================================================================
# Teacher Service Class
# ============================================================================

class TeacherService:
    """
    Service for teacher operations
    
    Provides methods for:
    - Generating review queues
    - Overriding scores
    - Calculating analytics
    - Managing teacher workflows
    """
    
    def __init__(self):
        """
        Initialize teacher service with database collections
        """
        self.evaluations_coll = get_collection(COLLECTION_EVALUATIONS)
        self.submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
        self.students_coll = get_collection(COLLECTION_STUDENTS)
        self.tests_coll = get_collection(COLLECTION_TESTS)
        
        print("✓ Teacher Service initialized")
    
    # ========================================================================
    # Review Queue Generation
    # ========================================================================
    
    async def get_review_queue(
        self,
        test_id: Optional[str] = None,
        priority: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Generate prioritized review queue for teacher
        
        Args:
            test_id: Filter by specific test
            priority: Filter by priority level (high/medium/low)
            limit: Number of items to return
            offset: Pagination offset
            
        Returns:
            Dict with total_items, priority counts, and review items
            
        How it works:
        1. Query evaluations with needs_review=True
        2. Extract individual flagged answers
        3. Sort by priority (high → medium → low)
        4. Enrich with student and question details
        5. Return paginated results
        """
        print(f"\n{'='*70}")
        print("📋 Generating Review Queue")
        print(f"{'='*70}")
        print(f"Test ID filter: {test_id or 'All tests'}")
        print(f"Priority filter: {priority or 'All priorities'}")
        
        # Build query
        query = {"needs_teacher_review": True}
        if test_id:
            query["test_id"] = test_id
        
        # Get evaluations needing review
        evaluations = list(self.evaluations_coll.find(query))
        print(f"Found {len(evaluations)} evaluations needing review")
        
        # Extract individual answers needing review
        review_items = []
        
        for evaluation in evaluations:
            # Get student details
            student = self.students_coll.find_one({"student_id": evaluation["student_id"]})
            if not student:
                continue
            
            # Check each answer
            for answer_eval in evaluation.get("answer_evaluations", []):
                if answer_eval.get("needs_review", False):
                    # Determine priority
                    item_priority = self._determine_priority(answer_eval)
                    
                    # Filter by priority if specified
                    if priority and item_priority.value != priority:
                        continue
                    
                    # Create review item
                    review_item = self._create_review_item(
                        evaluation,
                        answer_eval,
                        student,
                        item_priority
                    )
                    review_items.append(review_item)
        
        # Sort by priority and confidence
        review_items.sort(
            key=lambda x: (
                0 if x["priority"] == "high" else (1 if x["priority"] == "medium" else 2),
                x["ai_confidence"]
            )
        )
        
        # Count by priority
        high_priority = sum(1 for item in review_items if item["priority"] == "high")
        medium_priority = sum(1 for item in review_items if item["priority"] == "medium")
        low_priority = sum(1 for item in review_items if item["priority"] == "low")
        
        # Pagination
        total_items = len(review_items)
        paginated_items = review_items[offset:offset + limit]
        
        print(f"\nReview Queue Summary:")
        print(f"  Total items: {total_items}")
        print(f"  High priority: {high_priority}")
        print(f"  Medium priority: {medium_priority}")
        print(f"  Low priority: {low_priority}")
        print(f"  Returning: {len(paginated_items)} items")
        print(f"{'='*70}\n")
        
        return {
            "total_items": total_items,
            "high_priority": high_priority,
            "medium_priority": medium_priority,
            "low_priority": low_priority,
            "items": paginated_items,
            "pagination": {
                "limit": limit,
                "offset": offset,
                "has_more": (offset + limit) < total_items
            }
        }
    
    # ========================================================================
    # Score Override
    # ========================================================================
    
    async def override_answer_score(
        self,
        evaluation_id: str,
        question_number: int,
        new_score: float,
        teacher_comment: str,
        teacher_id: str,
        override_reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Override AI score for a single answer
        
        Args:
            evaluation_id: Evaluation to modify
            question_number: Which question to override
            new_score: Teacher's score
            teacher_comment: Justification
            teacher_id: Teacher making change
            override_reason: Category of override
            
        Returns:
            Dict with old/new scores and impact
            
        Process:
        1. Validate evaluation exists
        2. Find the specific answer
        3. Store old score
        4. Update with teacher score and comment
        5. Recalculate total score
        6. Update timestamps
        7. Create audit log
        """
        print(f"\n⚡ Overriding Score")
        print(f"Evaluation: {evaluation_id}")
        print(f"Question: {question_number}")
        print(f"New Score: {new_score}")
        
        # Get evaluation
        evaluation = self.evaluations_coll.find_one({"evaluation_id": evaluation_id})
        if not evaluation:
            raise ValueError(f"Evaluation not found: {evaluation_id}")
        
        # Find the answer
        answer_index = None
        old_score = None
        for i, answer in enumerate(evaluation.get("answer_evaluations", [])):
            if answer.get("question_number") == question_number:
                answer_index = i
                old_score = answer.get("ai_score", 0)
                break
        
        if answer_index is None:
            raise ValueError(f"Question {question_number} not found in evaluation")
        
        # Calculate score change
        score_change = new_score - old_score
        
        # Update the answer
        update_path = f"answer_evaluations.{answer_index}"
        self.evaluations_coll.update_one(
            {"evaluation_id": evaluation_id},
            {
                "$set": {
                    f"{update_path}.teacher_score": new_score,
                    f"{update_path}.teacher_comment": teacher_comment,
                    f"{update_path}.teacher_id": teacher_id,
                    f"{update_path}.teacher_reviewed_at": datetime.utcnow().isoformat(),
                    f"{update_path}.override_reason": override_reason,
                    f"{update_path}.final_score": new_score,
                    f"{update_path}.needs_review": False
                }
            }
        )
        
        # Recalculate totals
        total_before = evaluation.get("total_final_score", evaluation.get("total_ai_score", 0))
        total_after = total_before + score_change
        
        max_marks = evaluation.get("total_max_marks", 100)
        percentage_before = (total_before / max_marks * 100) if max_marks > 0 else 0
        percentage_after = (total_after / max_marks * 100) if max_marks > 0 else 0
        
        # Update evaluation totals
        self.evaluations_coll.update_one(
            {"evaluation_id": evaluation_id},
            {
                "$set": {
                    "total_final_score": total_after,
                    "percentage": percentage_after,
                    "reviewed_by": teacher_id,
                    "reviewed_at": datetime.utcnow().isoformat()
                },
                "$inc": {
                    "low_confidence_count": -1  # One less to review
                }
            }
        )
        
        # Update submission
        self.submissions_coll.update_one(
            {"evaluation_id": evaluation_id},
            {
                "$set": {
                    "final_score": total_after,
                    "percentage": percentage_after,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        print(f"  ✓ Score updated: {old_score} → {new_score}")
        print(f"  ✓ Total: {total_before:.1f} → {total_after:.1f}")
        print(f"  ✓ Percentage: {percentage_before:.1f}% → {percentage_after:.1f}%")
        
        return {
            "evaluation_id": evaluation_id,
            "question_number": question_number,
            "old_score": old_score,
            "new_score": new_score,
            "score_change": score_change,
            "total_score_before": total_before,
            "total_score_after": total_after,
            "percentage_before": percentage_before,
            "percentage_after": percentage_after,
            "updated_by": teacher_id,
            "updated_at": datetime.utcnow()
        }
    
    # ========================================================================
    # Bulk Override
    # ========================================================================
    
    async def bulk_override_scores(
        self,
        evaluation_id: str,
        teacher_id: str,
        overrides: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Override multiple scores at once
        
        Args:
            evaluation_id: Evaluation to modify
            teacher_id: Teacher making changes
            overrides: List of {question_number, new_score, comment}
            
        Returns:
            Dict with summary of changes
            
        More efficient than individual overrides for reviewing entire submissions.
        """
        print(f"\n⚡ Bulk Override")
        print(f"Evaluation: {evaluation_id}")
        print(f"Overrides: {len(overrides)}")
        
        successful = 0
        failed = 0
        details = []
        
        # Get current totals
        evaluation = self.evaluations_coll.find_one({"evaluation_id": evaluation_id})
        if not evaluation:
            raise ValueError(f"Evaluation not found: {evaluation_id}")
        
        total_before = evaluation.get("total_final_score", evaluation.get("total_ai_score", 0))
        
        # Process each override
        for override in overrides:
            try:
                result = await self.override_answer_score(
                    evaluation_id=evaluation_id,
                    question_number=override["question_number"],
                    new_score=override["new_score"],
                    teacher_comment=override.get("comment", ""),
                    teacher_id=teacher_id,
                    override_reason=override.get("reason")
                )
                successful += 1
                details.append({
                    "question_number": override["question_number"],
                    "status": "success",
                    "old_score": result["old_score"],
                    "new_score": result["new_score"]
                })
            except Exception as e:
                failed += 1
                details.append({
                    "question_number": override["question_number"],
                    "status": "failed",
                    "error": str(e)
                })
        
        # Get final totals
        evaluation_after = self.evaluations_coll.find_one({"evaluation_id": evaluation_id})
        total_after = evaluation_after.get("total_final_score", 0)
        percentage_after = evaluation_after.get("percentage", 0)
        
        max_marks = evaluation.get("total_max_marks", 100)
        percentage_before = (total_before / max_marks * 100) if max_marks > 0 else 0
        
        print(f"  ✓ Successful: {successful}")
        print(f"  ✗ Failed: {failed}")
        print(f"  ✓ Final Score: {total_after:.1f}/{max_marks}")
        
        return {
            "evaluation_id": evaluation_id,
            "successful": successful,
            "failed": failed,
            "total_score_before": total_before,
            "total_score_after": total_after,
            "percentage_before": percentage_before,
            "percentage_after": percentage_after,
            "details": details
        }
    
    # ========================================================================
    # Class Analytics
    # ========================================================================
    
    async def calculate_class_performance(
        self,
        test_id: str
    ) -> Dict[str, Any]:
        """
        Calculate class-wide performance statistics
        
        Args:
            test_id: Test to analyze
            
        Returns:
            Dict with class statistics and per-question analytics
            
        Analyzes:
        - Overall class performance
        - Score distribution
        - Pass/fail rates
        - Per-question difficulty
        - Common mistakes
        """
        print(f"\n{'='*70}")
        print(f"📊 Calculating Class Performance")
        print(f"Test ID: {test_id}")
        print(f"{'='*70}")
        
        # Get test details
        test = self.tests_coll.find_one({"test_id": test_id})
        if not test:
            raise ValueError(f"Test not found: {test_id}")
        
        # Get all evaluations for this test
        evaluations = list(self.evaluations_coll.find({"test_id": test_id}))
        print(f"Found {len(evaluations)} evaluations")
        
        if not evaluations:
            return self._empty_class_performance(test_id)
        
        # Calculate overall statistics
        total_students = len(evaluations)
        scores = [e.get("total_final_score", e.get("total_ai_score", 0)) for e in evaluations]
        max_marks = evaluations[0].get("total_max_marks", 100) if evaluations else 100
        
        average_score = sum(scores) / len(scores) if scores else 0
        average_percentage = (average_score / max_marks * 100) if max_marks > 0 else 0
        highest_score = max(scores) if scores else 0
        lowest_score = min(scores) if scores else 0
        median_score = sorted(scores)[len(scores) // 2] if scores else 0
        
        # Pass rate (assuming 50% is passing)
        pass_threshold = 50.0
        passed = sum(1 for s in scores if (s / max_marks * 100) >= pass_threshold)
        pass_rate = (passed / total_students * 100) if total_students > 0 else 0
        
        # Score distribution
        score_distribution = self._calculate_score_distribution(scores, max_marks)
        
        # Per-question statistics
        question_stats = self._calculate_question_statistics(evaluations, test)
        
        # Count flags
        needs_review_count = sum(1 for e in evaluations if e.get("needs_teacher_review", False))
        cheating_flags_count = sum(1 for e in evaluations if len(e.get("flagged_answers", [])) > 0)
        
        print(f"\nClass Performance Summary:")
        print(f"  Students: {total_students}")
        print(f"  Average: {average_percentage:.1f}%")
        print(f"  Pass Rate: {pass_rate:.1f}%")
        print(f"  Needs Review: {needs_review_count}")
        print(f"{'='*70}\n")
        
        return {
            "test_id": test_id,
            "test_name": test.get("subject", "Test"),
            "total_max_marks": max_marks,
            "total_students": total_students,
            "submitted": total_students,
            "pending": 0,  # We only count evaluated submissions
            "average_score": average_score,
            "average_percentage": average_percentage,
            "median_score": median_score,
            "highest_score": highest_score,
            "lowest_score": lowest_score,
            "pass_rate": pass_rate,
            "pass_threshold": pass_threshold,
            "score_distribution": score_distribution,
            "question_statistics": question_stats,
            "needs_review_count": needs_review_count,
            "cheating_flags_count": cheating_flags_count
        }
    
    # ========================================================================
    # Student Performance
    # ========================================================================
    
    async def get_student_performance(
        self,
        student_id: str,
        test_id: Optional[str] = None,
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        Get individual student's performance history
        
        Args:
            student_id: Student to analyze
            test_id: Filter by specific test
            limit: Number of recent tests
            
        Returns:
            Dict with student stats and test history
        """
        print(f"\n📈 Student Performance: {student_id}")
        
        # Get student details
        student = self.students_coll.find_one({"student_id": student_id})
        if not student:
            raise ValueError(f"Student not found: {student_id}")
        
        # Get evaluations
        query = {"student_id": student_id}
        if test_id:
            query["test_id"] = test_id
        
        evaluations = list(
            self.evaluations_coll.find(query)
            .sort("evaluated_at", -1)
            .limit(limit)
        )
        
        if not evaluations:
            return self._empty_student_performance(student)
        
        # Calculate stats
        percentages = [e.get("percentage", 0) for e in evaluations]
        average_percentage = sum(percentages) / len(percentages) if percentages else 0
        highest_percentage = max(percentages) if percentages else 0
        lowest_percentage = min(percentages) if percentages else 0
        
        # Determine trend (simple: compare recent to older)
        if len(percentages) >= 3:
            recent_avg = sum(percentages[:2]) / 2
            older_avg = sum(percentages[-2:]) / 2
            if recent_avg > older_avg + 5:
                trend = "improving"
            elif recent_avg < older_avg - 5:
                trend = "declining"
            else:
                trend = "stable"
        else:
            trend = "insufficient_data"
        
        # Format test results
        recent_tests = []
        for evaluation in evaluations:
            recent_tests.append({
                "test_id": evaluation.get("test_id"),
                "test_name": None,  # Could lookup from tests collection
                "score": evaluation.get("total_final_score", 0),
                "max_marks": evaluation.get("total_max_marks", 100),
                "percentage": evaluation.get("percentage", 0),
                "date": evaluation.get("evaluated_at"),
                "needs_review": evaluation.get("needs_teacher_review", False),
                "reviewed": evaluation.get("reviewed_by") is not None
            })
        
        print(f"  Tests Taken: {len(evaluations)}")
        print(f"  Average: {average_percentage:.1f}%")
        print(f"  Trend: {trend}")
        
        return {
            "student_id": student_id,
            "student_name": student.get("name", "Unknown"),
            "roll_number": student.get("roll_number", ""),
            "class_section": student.get("class_section", ""),
            "tests_taken": len(evaluations),
            "average_percentage": average_percentage,
            "highest_percentage": highest_percentage,
            "lowest_percentage": lowest_percentage,
            "trend": trend,
            "recent_tests": recent_tests,
            "strong_topics": [],  # TODO: Implement topic analysis
            "weak_topics": []
        }
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    def _determine_priority(self, answer_eval: Dict[str, Any]) -> ReviewPriority:
        """
        Determine review priority for an answer
        
        Priority Rules:
        - HIGH: Low confidence (<0.60) or cheating flags
        - MEDIUM: Empty answer or medium confidence
        - LOW: Optional review
        """
        confidence = answer_eval.get("ai_confidence", 0.5)
        cheating_flags = answer_eval.get("cheating_flags", [])
        student_answer = answer_eval.get("student_answer", "").strip()
        
        if confidence < 0.60 or len(cheating_flags) > 0:
            return ReviewPriority.HIGH
        elif len(student_answer) == 0 or confidence < 0.75:
            return ReviewPriority.MEDIUM
        else:
            return ReviewPriority.LOW
    
    def _create_review_item(
        self,
        evaluation: Dict[str, Any],
        answer_eval: Dict[str, Any],
        student: Dict[str, Any],
        priority: ReviewPriority
    ) -> Dict[str, Any]:
        """
        Create a review queue item from evaluation data
        """
        return {
            "submission_id": evaluation.get("submission_id", ""),
            "evaluation_id": evaluation.get("evaluation_id", ""),
            "question_number": answer_eval.get("question_number", 0),
            "student_id": student.get("student_id", ""),
            "student_name": student.get("name", "Unknown"),
            "roll_number": student.get("roll_number", ""),
            "class_section": student.get("class_section", ""),
            "question_text": answer_eval.get("question_text", ""),
            "model_answer": answer_eval.get("model_answer", ""),
            "max_marks": answer_eval.get("max_marks", 0),
            "student_answer": answer_eval.get("student_answer", ""),
            "ai_score": answer_eval.get("ai_score", 0),
            "ai_justification": answer_eval.get("ai_justification", ""),
            "key_points_matched": answer_eval.get("key_points_matched", []),
            "key_points_missed": answer_eval.get("key_points_missed", []),
            "ai_confidence": answer_eval.get("ai_confidence", 0),
            "confidence_level": answer_eval.get("confidence_level", "unknown"),
            "priority": priority.value,
            "review_reason": self._get_review_reason(answer_eval, priority),
            "cheating_flags": [flag for flag in answer_eval.get("cheating_flags", [])],
            "evaluated_at": answer_eval.get("evaluated_at", datetime.utcnow().isoformat()),
            "flagged_at": datetime.utcnow().isoformat()
        }
    
    def _get_review_reason(self, answer_eval: Dict[str, Any], priority: ReviewPriority) -> str:
        """
        Generate human-readable reason for review
        """
        if answer_eval.get("cheating_flags"):
            return f"Flagged for: {', '.join(answer_eval['cheating_flags'])}"
        elif answer_eval.get("ai_confidence", 0) < 0.60:
            return "Low AI confidence in evaluation"
        elif not answer_eval.get("student_answer", "").strip():
            return "Empty or incomplete answer"
        else:
            return "Optional review for quality assurance"
    
    def _calculate_score_distribution(self, scores: List[float], max_marks: float) -> Dict[str, int]:
        """
        Calculate distribution of scores across ranges
        """
        distribution = {
            "90-100": 0,
            "80-89": 0,
            "70-79": 0,
            "60-69": 0,
            "50-59": 0,
            "below_50": 0
        }
        
        for score in scores:
            percentage = (score / max_marks * 100) if max_marks > 0 else 0
            if percentage >= 90:
                distribution["90-100"] += 1
            elif percentage >= 80:
                distribution["80-89"] += 1
            elif percentage >= 70:
                distribution["70-79"] += 1
            elif percentage >= 60:
                distribution["60-69"] += 1
            elif percentage >= 50:
                distribution["50-59"] += 1
            else:
                distribution["below_50"] += 1
        
        return distribution
    
    def _calculate_question_statistics(
        self,
        evaluations: List[Dict[str, Any]],
        test: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Calculate per-question statistics across all students
        """
        question_scores = {}
        
        # Collect scores for each question
        for evaluation in evaluations:
            for answer in evaluation.get("answer_evaluations", []):
                q_num = answer.get("question_number")
                if q_num not in question_scores:
                    question_scores[q_num] = {
                        "scores": [],
                        "question_text": answer.get("question_text", ""),
                        "max_marks": answer.get("max_marks", 0)
                    }
                
                final_score = answer.get("final_score", answer.get("ai_score", 0))
                question_scores[q_num]["scores"].append(final_score)
        
        # Calculate statistics
        stats = []
        for q_num, data in sorted(question_scores.items()):
            scores = data["scores"]
            max_marks = data["max_marks"]
            
            if not scores:
                continue
            
            avg_score = sum(scores) / len(scores)
            avg_percentage = (avg_score / max_marks * 100) if max_marks > 0 else 0
            
            # Determine difficulty
            if avg_percentage >= 90:
                difficulty = "very_easy"
            elif avg_percentage >= 75:
                difficulty = "easy"
            elif avg_percentage >= 50:
                difficulty = "medium"
            elif avg_percentage >= 25:
                difficulty = "hard"
            else:
                difficulty = "very_hard"
            
            # Count correct/partial/incorrect
            fully_correct = sum(1 for s in scores if s == max_marks)
            incorrect = sum(1 for s in scores if s == 0)
            partially_correct = len(scores) - fully_correct - incorrect
            
            stats.append({
                "question_number": q_num,
                "question_text": data["question_text"],
                "max_marks": max_marks,
                "average_score": avg_score,
                "median_score": sorted(scores)[len(scores) // 2],
                "highest_score": max(scores),
                "lowest_score": min(scores),
                "fully_correct": fully_correct,
                "partially_correct": partially_correct,
                "incorrect": incorrect,
                "difficulty": difficulty,
                "average_percentage": avg_percentage
            })
        
        return stats
    
    def _empty_class_performance(self, test_id: str) -> Dict[str, Any]:
        """
        Return empty class performance data
        """
        return {
            "test_id": test_id,
            "total_students": 0,
            "submitted": 0,
            "pending": 0,
            "average_score": 0,
            "average_percentage": 0,
            "median_score": 0,
            "highest_score": 0,
            "lowest_score": 0,
            "pass_rate": 0,
            "score_distribution": {},
            "question_statistics": [],
            "needs_review_count": 0,
            "cheating_flags_count": 0
        }
    
    def _empty_student_performance(self, student: Dict[str, Any]) -> Dict[str, Any]:
        """
        Return empty student performance data
        """
        return {
            "student_id": student.get("student_id", ""),
            "student_name": student.get("name", "Unknown"),
            "roll_number": student.get("roll_number", ""),
            "class_section": student.get("class_section", ""),
            "tests_taken": 0,
            "average_percentage": 0,
            "highest_percentage": 0,
            "lowest_percentage": 0,
            "trend": "no_data",
            "recent_tests": [],
            "strong_topics": [],
            "weak_topics": []
        }


# ============================================================================
# Convenience Functions
# ============================================================================

async def get_review_queue(
    test_id: Optional[str] = None,
    priority: Optional[str] = None
) -> Dict[str, Any]:
    """
    Quick helper to get review queue
    """
    service = TeacherService()
    return await service.get_review_queue(test_id=test_id, priority=priority)


async def override_score(
    evaluation_id: str,
    question_number: int,
    new_score: float,
    teacher_comment: str,
    teacher_id: str
) -> Dict[str, Any]:
    """
    Quick helper to override a score
    """
    service = TeacherService()
    return await service.override_answer_score(
        evaluation_id=evaluation_id,
        question_number=question_number,
        new_score=new_score,
        teacher_comment=teacher_comment,
        teacher_id=teacher_id
    )

