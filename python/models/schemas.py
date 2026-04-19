from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class UserSegment(str, Enum):
    NEW_USER = "new_user"
    ACTIVE = "active"
    HIGH_VALUE = "high_value"
    PRICE_SENSITIVE = "price_sensitive"
    CHURN_RISK = "churn_risk"


class UserProfile(BaseModel):
    user_id: str
    age: Optional[int] = None
    gender: Optional[str] = None
    city: Optional[str] = None
    segments: list[UserSegment] = Field(default_factory=list)
    preferred_categories: list[str] = Field(default_factory=list)
    price_range: tuple[float, float] = (0.0, 10000.0)
    recent_views: list[str] = Field(default_factory=list)
    recent_purchases: list[str] = Field(default_factory=list)
    rfm_score: dict[str, float] = Field(default_factory=dict)
    real_time_tags: dict[str, Any] = Field(default_factory=dict)


class Product(BaseModel):
    product_id: str
    name: str
    category: str
    price: float
    description: str = ""
    brand: str = ""
    seller_id: str = ""
    stock: int = 0
    tags: list[str] = Field(default_factory=list)
    score: float = 0.0
    image_url: str = ""
    sku: Optional[int] = None
    activity_id: Optional[int] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class RecommendationRequest(BaseModel):
    user_id: str
    scene: str = "homepage"
    num_items: int = 10
    channel: Optional[str] = None
    source: Optional[str] = None
    activity_id: Optional[int] = None
    context: dict[str, Any] = Field(default_factory=dict)


class AgentResult(BaseModel):
    agent_name: str
    success: bool = True
    latency_ms: float = 0.0
    error: Optional[str] = None
    data: dict[str, Any] = Field(default_factory=dict)
    confidence: float = 1.0


class UserProfileResult(AgentResult):
    agent_name: str = "user_profile"
    profile: Optional[UserProfile] = None


class ProductRecResult(AgentResult):
    agent_name: str = "product_rec"
    products: list[Product] = Field(default_factory=list)
    recall_strategy: str = ""


class MarketingCopyResult(AgentResult):
    agent_name: str = "marketing_copy"
    copies: list[dict[str, str]] = Field(default_factory=list)
    prompt_template_used: str = ""


class InventoryResult(AgentResult):
    agent_name: str = "inventory"
    available_products: list[str] = Field(default_factory=list)
    low_stock_alerts: list[dict[str, Any]] = Field(default_factory=list)
    purchase_limits: dict[str, int] = Field(default_factory=dict)


class RecommendationResponse(BaseModel):
    request_id: str
    user_id: str
    products: list[Product] = Field(default_factory=list)
    marketing_copies: list[dict[str, str]] = Field(default_factory=list)
    experiment_group: str = "control"
    agent_results: dict[str, AgentResult] = Field(default_factory=dict)
    business_context: dict[str, Any] = Field(default_factory=dict)
    growth_decision: dict[str, Any] = Field(default_factory=dict)
    total_latency_ms: float = 0.0
    timestamp: datetime = Field(default_factory=datetime.now)


class FeedbackEventType(str, Enum):
    EXPOSED = "exposed"
    EXPOSURE = "exposure"
    VIEW = "view"
    CLICK = "click"
    CLICKED = "clicked"
    PURCHASE = "purchase"
    EXCHANGE = "exchange"
    CONVERTED = "converted"
    DRAW = "draw"
    PARTICIPATE = "participate"


class RecommendationFeedbackEvent(BaseModel):
    user_id: str
    request_id: Optional[str] = None
    product_id: Optional[str] = None
    activity_id: Optional[int] = None
    sku: Optional[int] = None
    event_type: FeedbackEventType
    experiment_group: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ActivityParticipateRequest(BaseModel):
    user_id: str
    activity_id: int
    sku: Optional[int] = None
    product_id: Optional[str] = None
    request_id: Optional[str] = None
    experiment_group: Optional[str] = None
    auto_draw: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)


class ActivityParticipateResponse(BaseModel):
    success: bool
    user_id: str
    activity_id: int
    sku: Optional[int] = None
    exchange_success: bool = False
    draw_success: bool = False
    award: Optional[dict[str, Any]] = None
    request_id: Optional[str] = None
    experiment_group: Optional[str] = None
    message: str = ""
    business_context: dict[str, Any] = Field(default_factory=dict)
