"""Evaluation routes for Converso/DograH FastAPI application

Includes auto-assignment of VOIBIZ telephone number to newly created agents.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from typing import Optional, Dict, List, Any

# Import the evaluation module
from evaluation_module import (
    evaluate_agent, AgentEvaluation, AgentGrade, AgentStatus,
    KBQualityMetrics, PipelinePhase
)

# Import auto tel assignment module
from api.services.telephony.auto_assign_tel import auto_assign_tel_to_new_agent

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


@router.post("/agent/{agent_name}", response_model=Dict[str, Any])
async def evaluate_agent_endpoint(
    agent_name: str,
    website: str = "",
    phases_data: Optional[Dict[str, Dict]] = None,
    kb_data: Optional[Dict[str, Any]] = None,
    max_age_days: int = 30,
):
    """
    Evaluate a single agent - mirrors Converso's evaluate endpoint.
    
    Parameters:
    - agent_name: Name of the agent to evaluate
    - website: Associated website URL  
    - phases_data: Dict of phase statuses (crawl, extract, kb, agent, publish, complete)
    - kb_data: KB metrics (pages, chars, bytes, coverage_pct)
    - max_age_days: Freshness check threshold (default: 30 days)
    
    Returns dict with:
    - score: Composite score 0-100, one decimal (Converso-style 29.0 format)
    - grade: Letter grade A-F
    - status: Ready/Pending/Expired
    - phases: Phase completion status (⏳ pattern)
    - kb_metrics: KB quality metrics (pages, grade, coverage_pct)
    - recommendations: Auto-generated improvement guidance
    - is_expired: Whether evaluation is stale
    - created_at/evaluated_at timestamps
    """
    # Use default values if not provided
    if phases_data is None:
        phases_data = {
            "crawl": {"status": "not_started"},
            "extract": {"status": "not_started"},
            "kb": {"status": "not_started"},
            "agent": {"status": "not_started"},
            "publish": {"status": "not_started"},
            "complete": {"status": "not_started"}
        }
    
    if kb_data is None:
        kb_data = {
            "pages": 0,
            "total_chars": 0,
            "kb_size_bytes": 0,
            "coverage_pct": 0.0
        }
    
    # Run evaluation
    result = evaluate_agent(
        agent_name=agent_name,
        website=website,
        phases_data=phases_data,
        kb_data=kb_data,
        max_age_days=max_age_days
    )
    
    # Build response mirroring Converso dashboard exactly
    response = {
        "agent_name": result.agent_name,
        "website": result.website,
        "score": result.score,  # One decimal like Converso's 29.0
        "grade": result.grade.value,  # A-F letter grade
        "status": result.status.value,  # Ready/Pending/Expired
        "phases": {k: v.status for k, v in result.phases.items()},  # ⏳ pattern
        "kb_metrics": {
            "pages": result.kb_metrics.pages,
            "grade": result.kb_metrics.grade.value,
            "coverage_pct": result.kb_metrics.coverage_pct
        },
        "recommendations": result.recommendations,
        "created_at": result.created_at.isoformat(),
        "evaluated_at": result.evaluated_at.isoformat(),
        "is_expired": result.check_expiration(max_age_days)
    }
    
    # ⭐ AUTO-ASSIGN VOIBIZ TEL NO TO NEW AGENT
    # This runs after agent evaluation/creation to automatically
    # assign the VOIBIZ telephone number (+918****3786) to the new agent
    try:
        # Get organization_id from the result or context
        # In a full implementation, this would come from the API key/org context
        # For now, we'll use a default or skip if not available
        org_id = getattr(result, 'organization_id', None) or 1  # Default fallback
        
        # Auto-assign the VOIBIZ phone number
        tel_result = await auto_assign_tel_to_new_agent(
            agent_id=result.agent_id if hasattr(result, 'agent_id') else 1,
            organization_id=org_id
        )
        
        # Add tel assignment info to response
        response["tel_assignment"] = tel_result
    except Exception as e:
        # If auto-assignment fails, don't break the evaluation
        logger.warning(f"Auto tel assignment failed: {e}")
        response["tel_assignment_error"] = str(e)
    
    return response


@router.post("/bulk-evaluate", response_model=Dict[str, Any])
async def bulk_evaluate_agents(
    agents_data: List[Dict[str, Any]],
):
    """
    Evaluate multiple agents at once.
    
    Request body:
    - agents_data: List of agent info dicts with 'name', 'website', 'phases', 'kb_metrics'
    
    Returns dict with:
    - total_evaluated: Count of agents evaluated
    - results: List of evaluation results
    """
    results = []
    for agent_info in agents_data:
        result = evaluate_agent(
            agent_name=agent_info.get("name", "Unknown"),
            website=agent_info.get("website", ""),
            phases_data=agent_info.get("phases", {}),
            kb_data=agent_info.get("kb_metrics", {}),
            max_age_days=30
        )
        results.append({
            "agent_name": result.agent_name,
            "score": result.score,
            "grade": result.grade.value,
            "status": result.status.value,
            "recommendations": result.recommendations
        })
    
    return {
        "total_evaluated": len(results),
        "results": results
    }


@router.get("/health")
async def evaluation_health():
    """Health check for evaluation service"""
    return {
        "status": "healthy",
        "module": "evaluation_module",
        "version": "1.0.0",
        "features": [
            "6-phase pipeline tracking",
            "KB quality grading (A-F)",
            "Composite scoring (0-100, one decimal)",
            "Auto-generated recommendations",
            "30-day expiration detection",
            "Converso dashboard pattern integration",
            "Auto-VOIBIZ tel number assignment"
        ]
    }
