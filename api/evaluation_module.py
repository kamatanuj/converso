"""Evaluation module for Converso-like agent evaluation."""

from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any


class AgentGrade(Enum):
    A = "A"
    B = "B" 
    C = "C"
    D = "D"
    F = "F"


class AgentStatus(Enum):
    READY = "Ready"
    EXPIRED = "Expired"
    PENDING = "Pending"


@dataclass
class KBQualityMetrics:
    """KB quality metrics mirroring Converso's dashboard"""
    pages: int = 0
    total_chars: int = 0
    kb_size_bytes: int = 0
    coverage_pct: float = 0.0
    grade: AgentGrade = AgentGrade.F
    
    def update(self, pages: int, chars: int, bytes_size: int):
        self.pages = pages
        self.total_chars = chars
        self.kb_size_bytes = bytes_size
        self._calculate_grade()
    
    def _calculate_grade(self):
        """Converso-inspired grade calculation"""
        if self.coverage_pct >= 80 and self.pages >= 50:
            self.grade = AgentGrade.A
        elif self.coverage_pct >= 60 and self.pages >= 20:
            self.grade = AgentGrade.B
        elif self.coverage_pct >= 40 and self.pages >= 10:
            self.grade = AgentGrade.C
        elif self.coverage_pct >= 20:
            self.grade = AgentGrade.D
        else:
            self.grade = AgentGrade.F
    
    def score_contribution(self) -> float:
        """Convert grade to 0-100 score component"""
        return {AgentGrade.A: 100, AgentGrade.B: 85, AgentGrade.C: 70,
                AgentGrade.D: 55, AgentGrade.F: 30}[self.grade]


@dataclass  
class PipelinePhase:
    """Single pipeline phase like Converso's crawl/extract/kb/agent/publish/complete"""
    name: str
    status: str = "not_started"  # ⏳ pattern
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    
    @property
    def is_complete(self) -> bool:
        return self.status == "completed"
    
    @property
    def is_started(self) -> bool:
        return self.status in ["in_progress", "completed"]


@dataclass
class AgentEvaluation:
    """Complete evaluation mirroring Converso dashboard structure"""
    agent_name: str
    website: str
    score: float = 0.0  # 0-100, one decimal like Converso's 29.0
    grade: AgentGrade = AgentGrade.F
    status: AgentStatus = AgentStatus.PENDING
    total_time: Optional[timedelta] = None
    phases: Dict[str, PipelinePhase] = field(default_factory=dict)
    kb_metrics: KBQualityMetrics = field(default_factory=KBQualityMetrics)
    recommendations: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now())
    evaluated_at: datetime = field(default_factory=lambda: datetime.now())
    
    def check_expiration(self, max_age_days: int = 30) -> bool:
        """Check if agent evaluation is expired"""
        age = datetime.now() - self.created_at
        return age > timedelta(days=max_age_days)
    
    def compute_score(self) -> float:
        """Composite score like Converso's formula"""
        weights = {
            "pipeline_completion": 0.35,
            "kb_quality": 0.30, 
            "timing_efficiency": 0.20,
            "freshness": 0.15
        }
        
        if self.phases:
            completed = sum(1 for p in self.phases.values() if p.is_complete)
            pipeline_score = (completed / len(self.phases)) * 100
        else:
            pipeline_score = 0
        
        kb_score = self.kb_metrics.score_contribution()
        timing_score = 100.0
        is_expired = self.check_expiration()
        freshness_score = 50.0 if is_expired else 75.0
        
        total = (
            pipeline_score * weights["pipeline_completion"] +
            kb_score * weights["kb_quality"] +
            timing_score * weights["timing_efficiency"] +
            freshness_score * weights["freshness"]
        )
        return round(total, 1)  # One decimal like Converso


def evaluate_agent(
    agent_name: str,
    website: str,
    phases_data: Dict[str, Dict],
    kb_data: Dict[str, Any],
    max_age_days: int = 30
) -> AgentEvaluation:
    """Main evaluation function - mirrors Converso's evaluate endpoint"""
    
    # 1. Initialize pipeline phases
    phases = {}
    phase_names = ["crawl", "extract", "kb", "agent", "publish", "complete"]
    
    for i, phase_name in enumerate(phase_names):
        phase_info = phases_data.get(phase_name, {"status": "not_started"})
        phases[phase_name] = PipelinePhase(
            name=phase_name,
            status=phase_info.get("status", "not_started"),
        )
    
    # 2. Initialize KB metrics
    kb_pages = kb_data.get("pages", 0)
    kb_chars = kb_data.get("total_chars", 0)
    kb_bytes = kb_data.get("kb_size_bytes", 0)
    kb_coverage = kb_data.get("coverage_pct", 0.0)
    
    kb_metrics = KBQualityMetrics()
    kb_metrics.update(pages=kb_pages, chars=kb_chars, bytes_size=kb_bytes)
    if kb_coverage > 0:
        kb_metrics.coverage_pct = kb_coverage
    
    # 3. Create evaluation object
    evaluation = AgentEvaluation(
        agent_name=agent_name,
        website=website,
        grade=kb_metrics.grade,
        kb_metrics=kb_metrics,
    )
    
    # 4. Set phases
    evaluation.phases = phases
    
    # 5. Compute score
    evaluation.score = evaluation.compute_score()
    
    # 6. Generate recommendations
    _generate_recommendations(evaluation)
    
    # 7. Determine final status
    completed_phases = sum(1 for p in evaluation.phases.values() if p.is_complete)
    total_phases = len(evaluation.phases)
    
    if completed_phases == total_phases:
        evaluation.status = AgentStatus.READY
    elif evaluation.check_expiration(max_age_days):
        evaluation.status = AgentStatus.EXPIRED
    else:
        evaluation.status = AgentStatus.PENDING
    
    # Recompute score
    evaluation.score = evaluation.compute_score()
    
    return evaluation


def _generate_recommendations(evaluation: AgentEvaluation):
    """Generate Converso-style recommendations"""
    recs = []
    phases = evaluation.phases or {}
    kb = evaluation.kb_metrics
    
    incomplete = [p for p in phases.values() if not p.is_complete]
    if incomplete:
        missing = [p.name for p in incomplete]
        recs.append(f"⚠️ Pipeline incomplete - run: {', '.join(missing)}")
    
    if kb.grade in [AgentGrade.F, AgentGrade.D]:
        recs.append(f"📚 KB grade {kb.grade.value} - expand content coverage")
    if kb.pages < 10:
        recs.append(f"📄 Only {kb.pages} pages - aim for 50+ for better grading")
    if kb.coverage_pct < 50:
        recs.append(f"📊 Coverage {kb.coverage_pct:.0f}% - increase to 80%+")
    
    if evaluation.check_expiration():
        recs.append("⏰ Evaluation expired - create new agent for fresh metrics")
    
    if not recs:
        recs.append("✅ Agent evaluation complete - consider optimizing next generation")
    
    evaluation.recommendations = recs
