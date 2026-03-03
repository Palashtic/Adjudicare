"""
Time series forecasting for claims volume, cost, and IBNR estimation.
Uses linear regression and chain ladder for incurred-but-not-reported claims.
"""

import logging
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.claim import Claim
from src.models.member import Member

logger = logging.getLogger(__name__)

# Minimum data points required for forecasting
MIN_POINTS_VOLUME = 6
MIN_POINTS_COST = 6
MIN_POINTS_IBNR = 3


@dataclass
class ForecastResult:
    """Result of claim volume or cost forecast."""

    forecast_period: str
    predicted_volume: float
    predicted_cost: float
    confidence_interval_low: float
    confidence_interval_high: float
    trend_direction: str  # up, down, stable
    seasonal_factors: dict[str, float] = field(default_factory=dict)
    model_accuracy_r2: float = 0.0


@dataclass
class IBNREstimate:
    """Incurred But Not Reported claims estimate using chain ladder."""

    total_ibnr: float
    by_service_month: list[dict] = field(default_factory=list)
    development_factors: list[float] = field(default_factory=list)


class ClaimForecaster:
    """Time series forecasting for claims volume and cost."""

    def __init__(self, db: Session):
        self.db = db

    def _get_monthly_aggregates(self, months_back: int = 24) -> pd.DataFrame:
        """Fetch monthly claim count and paid amount for historical analysis."""
        end_date = date.today()
        start_date = end_date - timedelta(days=months_back * 31)

        rows = (
            self.db.query(
                func.strftime("%Y-%m", Claim.service_date).label("month"),
                func.count(Claim.id).label("volume"),
                func.coalesce(func.sum(Claim.paid_amount), 0).label("cost"),
            )
            .filter(
                Claim.service_date >= start_date,
                Claim.service_date <= end_date,
            )
            .group_by(func.strftime("%Y-%m", Claim.service_date))
            .order_by(func.strftime("%Y-%m", Claim.service_date))
            .all()
        )

        if not rows:
            return pd.DataFrame(columns=["month", "volume", "cost", "month_num"])

        df = pd.DataFrame(
            [(r.month, r.volume, float(r.cost or 0)) for r in rows],
            columns=["month", "volume", "cost"],
        )
        df["month_num"] = np.arange(len(df))
        return df

    def forecast_claim_volume(self, months_ahead: int = 3) -> ForecastResult:
        """Forecast claim volume for the next N months using linear regression."""
        logger.info("Forecasting claim volume, months_ahead=%s", months_ahead)

        df = self._get_monthly_aggregates(months_back=24)
        if len(df) < MIN_POINTS_VOLUME:
            logger.warning(
                "Insufficient data for volume forecast: %s points (need %s)",
                len(df),
                MIN_POINTS_VOLUME,
            )
            return ForecastResult(
                forecast_period=f"next_{months_ahead}_months",
                predicted_volume=0.0,
                predicted_cost=0.0,
                confidence_interval_low=0.0,
                confidence_interval_high=0.0,
                trend_direction="stable",
                model_accuracy_r2=0.0,
            )

        X = df[["month_num"]].values
        y = df["volume"].values

        scaler = StandardScaler()
        x_scaled = scaler.fit_transform(X)

        model = LinearRegression()
        model.fit(x_scaled, y)
        r2 = model.score(x_scaled, y)

        last_month_num = df["month_num"].max()
        future_months = np.array(
            [[last_month_num + i + 1] for i in range(months_ahead)]
        )
        future_scaled = scaler.transform(future_months)
        predictions = model.predict(future_scaled)
        predicted_volume = float(np.mean(predictions))

        # Simple confidence interval using residual std
        residuals = y - model.predict(x_scaled)
        std_err = np.std(residuals) if len(residuals) > 1 else 0.0
        ci_half = 1.96 * std_err
        confidence_interval_low = max(0, predicted_volume - ci_half)
        confidence_interval_high = predicted_volume + ci_half

        # Trend direction from slope
        slope = model.coef_[0] if hasattr(model.coef_, "__len__") else model.coef_
        if slope > 0.5:
            trend_direction = "up"
        elif slope < -0.5:
            trend_direction = "down"
        else:
            trend_direction = "stable"

        return ForecastResult(
            forecast_period=f"next_{months_ahead}_months",
            predicted_volume=predicted_volume,
            predicted_cost=0.0,
            confidence_interval_low=confidence_interval_low,
            confidence_interval_high=confidence_interval_high,
            trend_direction=trend_direction,
            seasonal_factors={},
            model_accuracy_r2=float(r2),
        )

    def forecast_claim_cost(self, months_ahead: int = 3) -> ForecastResult:
        """Forecast claim cost (paid amount) for the next N months."""
        logger.info("Forecasting claim cost, months_ahead=%s", months_ahead)

        df = self._get_monthly_aggregates(months_back=24)
        if len(df) < MIN_POINTS_COST:
            logger.warning(
                "Insufficient data for cost forecast: %s points (need %s)",
                len(df),
                MIN_POINTS_COST,
            )
            return ForecastResult(
                forecast_period=f"next_{months_ahead}_months",
                predicted_volume=0.0,
                predicted_cost=0.0,
                confidence_interval_low=0.0,
                confidence_interval_high=0.0,
                trend_direction="stable",
                model_accuracy_r2=0.0,
            )

        X = df[["month_num"]].values
        y = df["cost"].values

        scaler = StandardScaler()
        x_scaled = scaler.fit_transform(X)

        model = LinearRegression()
        model.fit(x_scaled, y)
        r2 = model.score(x_scaled, y)

        last_month_num = df["month_num"].max()
        future_months = np.array(
            [[last_month_num + i + 1] for i in range(months_ahead)]
        )
        future_scaled = scaler.transform(future_months)
        predictions = model.predict(future_scaled)
        predicted_cost = float(np.mean(predictions))

        residuals = y - model.predict(x_scaled)
        std_err = np.std(residuals) if len(residuals) > 1 else 0.0
        ci_half = 1.96 * std_err
        confidence_interval_low = max(0.0, predicted_cost - ci_half)
        confidence_interval_high = predicted_cost + ci_half

        slope = model.coef_[0] if hasattr(model.coef_, "__len__") else model.coef_
        if slope > 100:
            trend_direction = "up"
        elif slope < -100:
            trend_direction = "down"
        else:
            trend_direction = "stable"

        seasonal = self.detect_seasonal_patterns()

        return ForecastResult(
            forecast_period=f"next_{months_ahead}_months",
            predicted_volume=0.0,
            predicted_cost=predicted_cost,
            confidence_interval_low=confidence_interval_low,
            confidence_interval_high=confidence_interval_high,
            trend_direction=trend_direction,
            seasonal_factors=seasonal,
            model_accuracy_r2=float(r2),
        )

    def detect_seasonal_patterns(self) -> dict[str, float]:
        """Detect seasonal factors (month-over-month) from historical data."""
        logger.info("Detecting seasonal patterns")

        df = self._get_monthly_aggregates(months_back=24)
        if len(df) < 12:
            logger.warning("Insufficient data for seasonal analysis (need 12+ months)")
            return {}

        # Compute average cost per month of year
        df["month_of_year"] = pd.to_datetime(df["month"] + "-01").dt.month
        monthly_avg = df.groupby("month_of_year")["cost"].mean()
        overall_avg = df["cost"].mean()
        if overall_avg == 0:
            return {}

        factors = {
            str(int(k)): float(v / overall_avg)
            for k, v in monthly_avg.items()
        }
        logger.debug("Seasonal factors: %s", factors)
        return factors

    def _compute_development_factors(self, df: pd.DataFrame) -> list[float]:
        """Compute chain ladder development factors from lag structure."""
        df["service_dt"] = pd.to_datetime(df["service_month"] + "-01")
        df["submission_dt"] = pd.to_datetime(df["submission_month"] + "-01")
        df["lag_months"] = (
            (df["submission_dt"].dt.year - df["service_dt"].dt.year) * 12
            + (df["submission_dt"].dt.month - df["service_dt"].dt.month)
        )
        factors: list[float] = []
        max_lag = int(df["lag_months"].max()) if len(df) > 0 else 0
        for lag in range(1, max_lag + 1):
            at_lag = df[df["lag_months"] <= lag].groupby("service_month")["paid"].sum()
            at_lag_prev = df[df["lag_months"] <= lag - 1].groupby("service_month")["paid"].sum()
            if len(at_lag_prev) == 0:
                continue
            common = at_lag.index.intersection(at_lag_prev.index)
            if len(common) > 0:
                denom = at_lag_prev.loc[common].sum()
                factors.append(float(at_lag.loc[common].sum() / denom) if denom > 0 else 1.0)
        factors.append(1.05)  # Tail factor for unreported
        return factors

    def calculate_ibnr_estimate(self) -> IBNREstimate:
        """
        Estimate Incurred But Not Reported claims using chain ladder method.
        Builds development triangle by service month and lag, then applies
        development factors to estimate remaining incurred amount.
        """
        logger.info("Calculating IBNR estimate using chain ladder")

        rows = (
            self.db.query(
                func.strftime("%Y-%m", Claim.service_date).label("service_month"),
                func.strftime("%Y-%m", Claim.submission_date).label("submission_month"),
                func.count(Claim.id).label("claim_count"),
                func.coalesce(func.sum(Claim.paid_amount), 0).label("paid"),
                func.coalesce(func.sum(Claim.allowed_amount), 0).label("allowed"),
            )
            .filter(
                Claim.service_date.isnot(None),
                Claim.submission_date.isnot(None),
            )
            .group_by(
                func.strftime("%Y-%m", Claim.service_date),
                func.strftime("%Y-%m", Claim.submission_date),
            )
            .all()
        )

        if not rows:
            return IBNREstimate(total_ibnr=0.0, by_service_month=[], development_factors=[])

        df = pd.DataFrame(
            [
                (r.service_month, r.submission_month, r.claim_count, float(r.paid or 0), float(r.allowed or 0))
                for r in rows
            ],
            columns=["service_month", "submission_month", "claim_count", "paid", "allowed"],
        )
        df["incurred"] = df["paid"]

        if len(df["service_month"].unique()) < MIN_POINTS_IBNR:
            logger.warning(
                "Insufficient service months for IBNR (need %s)", MIN_POINTS_IBNR
            )
            return IBNREstimate(total_ibnr=0.0, by_service_month=[], development_factors=[])

        agg = df.groupby("service_month").agg(
            incurred=("paid", "sum"),
            paid=("paid", "sum"),
        ).reset_index()
        total_paid = agg["paid"].sum()

        development_factors = self._compute_development_factors(df)
        product_of_factors = np.prod(development_factors) if development_factors else 1.0
        total_ibnr = max(0.0, float(total_paid * product_of_factors - total_paid))

        by_service_month = [
            {
                "month": row["service_month"],
                "incurred": float(row["incurred"]),
                "paid": float(row["paid"]),
                "estimated_remaining": max(0.0, (row["paid"] * (product_of_factors - 1)) / len(agg)) if len(agg) > 0 else 0.0,
            }
            for _, row in agg.iterrows()
        ]

        return IBNREstimate(
            total_ibnr=total_ibnr,
            by_service_month=by_service_month,
            development_factors=development_factors,
        )
