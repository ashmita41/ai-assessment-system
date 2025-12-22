"""
Confidence-Based Routing Service

This module routes evaluation results based on their confidence levels,
determining which evaluations can be auto-approved and which need teacher review.

Key Features:
- Confidence-based routing logic
- Auto-approval for high-confidence scores
- Teacher review queue management
- Statistical analysis of confidence distribution

Author: AI Assessment System
Date: December 22, 2025
"""

from typing import List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

from app.services.evaluator import EvaluationResult, EvaluationConfidence


# ============================================================================
# Pydantic Models
# ============================================================================

class RoutingDecision(BaseModel):
    """
    Routing decision for a single evaluation
    """
    question_number: int
    confidence_level: EvaluationConfidence
    ai_confidence: float
    auto_approved: bool
    needs_review: bool
    review_priority: str  # "high", "medium", "low", "none"
    reason: str


class BatchRoutingResult(BaseModel):
    """
    Routing decisions for a batch of evaluations
    """
    routing_decisions: List[RoutingDecision]
    total_questions: int
    auto_approved_count: int
    needs_review_count: int
    high_priority_review_count: int
    
    # Statistics
    average_confidence: float
    confidence_distribution: Dict[str, int]  # {high: X, medium: Y, low: Z}
    
    # Overall decision
    submission_approved: bool  # True if all auto-approved or only optional reviews
    requires_teacher_action: bool  # True if any mandatory reviews
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Core Confidence Router
# ============================================================================

class ConfidenceRouter:
    """
    Routes evaluations based on confidence levels
    
    Why we need this:
    - Reduces teacher workload (only review uncertain cases)
    - Maintains accuracy through human oversight
    - Scalable for large classes
    - Builds trust in AI system
    
    Routing Rules:
    1. HIGH confidence (≥ 0.85) → Auto-approve
    2. MEDIUM confidence (0.60-0.84) → Optional review
    3. LOW confidence (< 0.60) → Mandatory review
    """
    
    def __init__(self):
        """
        Initialize the confidence router
        """
        print("✓ Confidence Router initialized")
    
    # ========================================================================
    # Single Evaluation Routing
    # ========================================================================
    
    def route_evaluation(
        self,
        evaluation: EvaluationResult
    ) -> RoutingDecision:
        """
        Make routing decision for a single evaluation
        
        Args:
            evaluation: The evaluation result to route
            
        Returns:
            RoutingDecision with routing details
            
        Logic:
        - HIGH confidence → Auto-approve, no review needed
        - MEDIUM confidence → Auto-approve, optional review
        - LOW confidence → Require mandatory teacher review
        """
        confidence_level = evaluation.confidence_level
        ai_confidence = evaluation.ai_confidence
        
        # Routing logic based on confidence level
        if confidence_level == EvaluationConfidence.HIGH:
            auto_approved = True
            needs_review = False
            review_priority = "none"
            reason = "High confidence score - auto-approved"
            
        elif confidence_level == EvaluationConfidence.MEDIUM:
            auto_approved = True
            needs_review = False  # Optional review
            review_priority = "low"
            reason = "Medium confidence score - auto-approved with optional review"
            
        else:  # LOW confidence
            auto_approved = False
            needs_review = True  # Mandatory review
            review_priority = "high"
            reason = "Low confidence score - requires teacher review"
        
        # Additional checks for edge cases
        # If score is 0 or full marks, might warrant review even with high confidence
        if evaluation.ai_score == 0 and confidence_level == EvaluationConfidence.HIGH:
            review_priority = "medium"
            reason += " (Zero score - consider review)"
        
        if evaluation.ai_score == evaluation.max_marks and confidence_level == EvaluationConfidence.HIGH:
            # Perfect score with high confidence is fine
            pass
        
        return RoutingDecision(
            question_number=evaluation.question_number,
            confidence_level=confidence_level,
            ai_confidence=ai_confidence,
            auto_approved=auto_approved,
            needs_review=needs_review,
            review_priority=review_priority,
            reason=reason
        )
    
    # ========================================================================
    # Batch Routing
    # ========================================================================
    
    def route_batch(
        self,
        evaluations: List[EvaluationResult]
    ) -> BatchRoutingResult:
        """
        Route a batch of evaluations and provide summary statistics
        
        Args:
            evaluations: List of evaluation results to route
            
        Returns:
            BatchRoutingResult with all routing decisions and statistics
            
        Determines:
        - Which questions can be auto-approved
        - Which questions need teacher review
        - Overall submission status
        - Priority of review items
        """
        print(f"\n{'='*70}")
        print(f"🎯 Routing Evaluations by Confidence")
        print(f"{'='*70}")
        print(f"Total questions: {len(evaluations)}")
        
        routing_decisions = []
        auto_approved_count = 0
        needs_review_count = 0
        high_priority_review_count = 0
        total_confidence = 0
        
        confidence_distribution = {
            "high": 0,
            "medium": 0,
            "low": 0
        }
        
        # Route each evaluation
        for evaluation in evaluations:
            decision = self.route_evaluation(evaluation)
            routing_decisions.append(decision)
            
            total_confidence += evaluation.ai_confidence
            confidence_distribution[evaluation.confidence_level.value] += 1
            
            if decision.auto_approved:
                auto_approved_count += 1
            
            if decision.needs_review:
                needs_review_count += 1
                
                if decision.review_priority == "high":
                    high_priority_review_count += 1
        
        # Calculate statistics
        average_confidence = total_confidence / len(evaluations) if evaluations else 0
        
        # Overall decision
        # Submission is approved if no mandatory reviews are needed
        submission_approved = needs_review_count == 0
        
        # Teacher action required if any mandatory reviews exist
        requires_teacher_action = needs_review_count > 0
        
        print(f"\n📊 Routing Summary:")
        print(f"  Auto-approved: {auto_approved_count}")
        print(f"  Needs review: {needs_review_count}")
        print(f"  High priority reviews: {high_priority_review_count}")
        print(f"  Average confidence: {average_confidence:.2f}")
        print(f"\n📈 Confidence Distribution:")
        print(f"  HIGH: {confidence_distribution['high']}")
        print(f"  MEDIUM: {confidence_distribution['medium']}")
        print(f"  LOW: {confidence_distribution['low']}")
        print(f"\n✅ Submission approved: {submission_approved}")
        print(f"⚠️  Teacher action required: {requires_teacher_action}")
        print(f"{'='*70}\n")
        
        return BatchRoutingResult(
            routing_decisions=routing_decisions,
            total_questions=len(evaluations),
            auto_approved_count=auto_approved_count,
            needs_review_count=needs_review_count,
            high_priority_review_count=high_priority_review_count,
            average_confidence=average_confidence,
            confidence_distribution=confidence_distribution,
            submission_approved=submission_approved,
            requires_teacher_action=requires_teacher_action
        )
    
    # ========================================================================
    # Review Queue Generation
    # ========================================================================
    
    def generate_review_queue(
        self,
        evaluations: List[EvaluationResult],
        routing_result: BatchRoutingResult
    ) -> List[Dict[str, Any]]:
        """
        Generate a prioritized review queue for teachers
        
        Args:
            evaluations: Original evaluation results
            routing_result: Routing decisions
            
        Returns:
            List of questions needing review, sorted by priority
            
        Why prioritize:
        - Teachers can focus on most critical reviews first
        - Low-confidence scores reviewed before medium
        - Efficient use of teacher time
        """
        review_queue = []
        
        for evaluation, decision in zip(evaluations, routing_result.routing_decisions):
            if decision.needs_review:
                review_queue.append({
                    "question_number": evaluation.question_number,
                    "question_text": evaluation.question_text,
                    "student_answer": evaluation.student_answer,
                    "model_answer": evaluation.model_answer,
                    "ai_score": evaluation.ai_score,
                    "max_marks": evaluation.max_marks,
                    "ai_justification": evaluation.ai_justification,
                    "confidence_level": evaluation.confidence_level.value,
                    "ai_confidence": evaluation.ai_confidence,
                    "review_priority": decision.review_priority,
                    "reason": decision.reason
                })
        
        # Sort by priority (high → medium → low)
        priority_order = {"high": 0, "medium": 1, "low": 2, "none": 3}
        review_queue.sort(key=lambda x: priority_order.get(x["review_priority"], 99))
        
        return review_queue


# ============================================================================
# Utility Functions
# ============================================================================

def route_evaluations(
    evaluations: List[EvaluationResult]
) -> BatchRoutingResult:
    """
    Convenience function to route a batch of evaluations
    
    Usage:
        routing_result = route_evaluations(evaluations)
        
        if routing_result.requires_teacher_action:
            print(f"Need to review {routing_result.needs_review_count} questions")
        else:
            print("All questions auto-approved!")
    """
    router = ConfidenceRouter()
    return router.route_batch(evaluations)


def get_review_queue(
    evaluations: List[EvaluationResult]
) -> List[Dict[str, Any]]:
    """
    Get prioritized review queue for teacher
    
    Usage:
        queue = get_review_queue(evaluations)
        
        for item in queue:
            print(f"Q{item['question_number']}: {item['review_priority']} priority")
    """
    router = ConfidenceRouter()
    routing_result = router.route_batch(evaluations)
    return router.generate_review_queue(evaluations, routing_result)

