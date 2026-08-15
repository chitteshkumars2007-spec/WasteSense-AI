"""
WasteSense AI Flask Backend API

This Flask application provides a REST API for the WasteSense AI machine learning model.
It loads a pre-trained Logistic Regression classifier that predicts food waste levels
based on meal type, canteen section, food category, date features, and unit price.

Endpoints:
  - GET  /api/health     : Health check
  - POST /api/predict    : Predict waste level for new records
"""

import os
import json
import joblib
import pandas as pd
import numpy as np
import uuid
import tempfile
from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS
from werkzeug.utils import secure_filename

# ============================================================================
# INITIALIZE FLASK APPLICATION
# ============================================================================

app = Flask(__name__)
CORS(app)  # Enable CORS for cross-origin requests from frontend

# ============================================================================
# CSV UPLOAD SESSION STORAGE
# ============================================================================

# Store uploaded datasets temporarily in memory
# Format: {dataset_id: {"df": DataFrame, "filename": str, "mapping": dict}}
UPLOADED_DATASETS = {}

# Store the currently active dataset for the session
# Format: {
#     "dataset_id": str,
#     "filename": str,
#     "rows": int,
#     "columns": int,
#     "mapping": dict,
#     "is_custom": bool
# } or None if using default dataset
ACTIVE_DATASET = None

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
ALLOWED_EXTENSIONS = {'csv'}

def allowed_file(filename):
    """Check if file has an allowed extension."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def normalize_dataframe(df, mapping):
    """
    Create normalized internal columns from a DataFrame using the provided mapping.
    
    Args:
        df: pandas DataFrame
        mapping: dict with keys like 'waste_amount', 'date', etc.
                and values as column names
    
    Returns:
        Normalized DataFrame with _internal_* columns
        dict: capabilities showing which fields are available
    """
    df_normalized = df.copy()
    capabilities = {
        'date': False,
        'meal': False,
        'food_category': False,
        'canteen_section': False,
        'unit_price': False,
        'cost_loss': False,
        'waste_amount': False
    }
    
    # Map waste_amount (REQUIRED)
    if mapping.get('waste_amount'):
        col = mapping['waste_amount']
        if col in df.columns:
            df_normalized['_internal_waste_amount'] = df[col]
            capabilities['waste_amount'] = True
    
    # Map optional fields
    if mapping.get('date'):
        col = mapping['date']
        if col and col in df.columns:
            df_normalized['_internal_date'] = pd.to_datetime(df[col], errors='coerce')
            capabilities['date'] = True
    
    if mapping.get('meal'):
        col = mapping['meal']
        if col and col in df.columns:
            df_normalized['_internal_meal'] = df[col]
            capabilities['meal'] = True
    
    if mapping.get('food_category'):
        col = mapping['food_category']
        if col and col in df.columns:
            df_normalized['_internal_food_category'] = df[col]
            capabilities['food_category'] = True
    
    if mapping.get('canteen_section'):
        col = mapping['canteen_section']
        if col and col in df.columns:
            df_normalized['_internal_canteen_section'] = df[col]
            capabilities['canteen_section'] = True
    
    if mapping.get('unit_price'):
        col = mapping['unit_price']
        if col and col in df.columns:
            df_normalized['_internal_unit_price'] = df[col]
            capabilities['unit_price'] = True
    
    if mapping.get('cost_loss'):
        col = mapping['cost_loss']
        if col and col in df.columns:
            df_normalized['_internal_cost_loss'] = df[col]
            capabilities['cost_loss'] = True
    
    return df_normalized, capabilities

def check_ml_compatibility(mapping):
    """
    Check if the uploaded dataset has the required features for ML predictions.
    
    The ML model requires these semantic fields:
    - meal
    - canteen_section
    - food_category
    - unit_price
    - date (to derive day_of_week, month, weekend_or_weekday)
    - waste_amount (for context and analytics)
    
    Args:
        mapping: dict with keys like 'waste_amount', 'date', etc.
        
    Returns:
        dict: {
            "available": bool,
            "missing_features": list,
            "available_features": list,
            "message": str
        }
    """
    # Required fields for ML model
    required_fields = [
        'meal',
        'canteen_section', 
        'food_category',
        'unit_price',
        'date',
        'waste_amount'
    ]
    
    available_features = []
    missing_features = []
    
    for field in required_fields:
        if mapping.get(field) and mapping[field]:
            available_features.append(field)
        else:
            missing_features.append(field)
    
    # If all required fields are available, ML is compatible
    ml_available = len(missing_features) == 0
    
    if ml_available:
        message = "This dataset contains the required features for the WasteSense ML classifier."
    else:
        message = "Analytics are available, but ML classification is unavailable because required features are missing."
    
    return {
        "available": ml_available,
        "missing_features": missing_features,
        "available_features": available_features,
        "message": message
    }

def generate_insights(df, mapping):
    """
    Generate automatic data-driven insights from a dataset.
    
    This function analyzes the active dataset and generates meaningful insights
    without inventing information or using external AI services.
    
    Args:
        df (pd.DataFrame): The dataset to analyze
        mapping (dict): Column mapping with keys like 'waste_amount', 'date', etc.
        
    Returns:
        list: List of insight dictionaries with structure:
        [{
            "type": "overview|waste|trend|category|financial|data_quality",
            "title": "Insight Title",
            "message": "Human-readable insight message",
            "metric": numeric_value or None,
            "priority": "high|medium|low"
        }, ...]
    """
    
    insights = []
    
    try:
        # Remove null rows from waste column if mapping exists
        waste_col = None
        if mapping and mapping.get('waste_amount'):
            waste_col = mapping.get('waste_amount')
            if waste_col and waste_col in df.columns:
                # Use a copy to avoid SettingWithCopyWarning
                df = df[df[waste_col].notna()].copy()
        
        if len(df) == 0:
            return [{
                "type": "data_quality",
                "title": "Insufficient Data",
                "message": "The dataset has no valid records. Please check your data.",
                "metric": None,
                "priority": "high"
            }]
        
        # =====================================================================
        # A. DATASET OVERVIEW
        # =====================================================================
        total_records = len(df)
        insights.append({
            "type": "overview",
            "title": "Dataset Overview",
            "message": f"{total_records:,} food-waste records were analyzed.",
            "metric": total_records,
            "priority": "high"
        })
        
        # =====================================================================
        # B. WASTE OVERVIEW (if waste column exists)
        # =====================================================================
        if waste_col and waste_col in df.columns:
            try:
                waste_data = pd.to_numeric(df[waste_col], errors='coerce').dropna()
                if len(waste_data) > 0:
                    avg_waste = waste_data.mean()
                    insights.append({
                        "type": "waste",
                        "title": "Average Waste",
                        "message": f"Average recorded food waste is {avg_waste:.2f} kg per record.",
                        "metric": round(avg_waste, 2),
                        "priority": "high"
                    })
                    
                    # Total waste
                    total_waste = waste_data.sum()
                    insights.append({
                        "type": "waste",
                        "title": "Total Waste",
                        "message": f"Total recorded food waste across all records is {total_waste:.2f} kg.",
                        "metric": round(total_waste, 2),
                        "priority": "medium"
                    })
            except Exception as e:
                print(f"Error calculating waste overview: {e}")
        
        # =====================================================================
        # C. HIGHEST WASTE PATTERN (categorical analysis)
        # =====================================================================
        
        categorical_fields = ['meal', 'food_category', 'canteen_section']
        
        for field_key in categorical_fields:
            try:
                field_col = None
                if mapping and mapping.get(field_key):
                    field_col = mapping.get(field_key)
                
                # Skip if column doesn't exist or waste column missing
                if not field_col or field_col not in df.columns or not waste_col or waste_col not in df.columns:
                    continue
                
                # Get groups and their average waste
                group_data = df.groupby(field_col, as_index=False)[waste_col].agg(['mean', 'count'])
                
                # Filter groups with at least 2 records
                group_data = group_data[group_data['count'] >= 2].copy()
                
                if len(group_data) < 2:
                    continue  # Need at least 2 groups to compare
                
                # Find highest and lowest
                highest_idx = group_data['mean'].idxmax()
                lowest_idx = group_data['mean'].idxmin()
                
                highest_category = highest_idx
                highest_waste = group_data.loc[highest_idx, 'mean']
                
                lowest_category = lowest_idx
                lowest_waste = group_data.loc[lowest_idx, 'mean']
                
                # Only show if difference is meaningful (>5%)
                avg_waste_overall = df[waste_col].mean()
                pct_diff = abs(highest_waste - lowest_waste) / avg_waste_overall * 100
                
                if pct_diff > 5:
                    # Highest
                    field_label = field_key.replace('_', ' ').title()
                    insights.append({
                        "type": "waste",
                        "title": f"Highest Waste {field_label}",
                        "message": f"{highest_category} has the highest average waste at {highest_waste:.2f} kg per record.",
                        "metric": round(highest_waste, 2),
                        "priority": "high"
                    })
                    
                    # Lowest
                    insights.append({
                        "type": "waste",
                        "title": f"Lowest Waste {field_label}",
                        "message": f"{lowest_category} has the lowest average waste at {lowest_waste:.2f} kg per record.",
                        "metric": round(lowest_waste, 2),
                        "priority": "medium"
                    })
            except Exception as e:
                print(f"Error analyzing categorical field {field_key}: {e}")
        
        # =====================================================================
        # D. TIME TREND INSIGHT (if date column exists)
        # =====================================================================
        date_col = None
        if mapping and mapping.get('date'):
            date_col = mapping.get('date')
        
        if date_col and date_col in df.columns and waste_col and waste_col in df.columns:
            try:
                df_trend = df[[date_col, waste_col]].copy()
                df_trend[date_col] = pd.to_datetime(df_trend[date_col], errors='coerce')
                df_trend = df_trend.dropna(subset=[date_col]).copy()
                
                if len(df_trend) > 1:
                    # Sort by date
                    df_trend = df_trend.sort_values(date_col)
                    
                    # Calculate daily averages
                    daily_waste = df_trend.groupby(df_trend[date_col].dt.date)[waste_col].mean()
                    
                    if len(daily_waste) > 1:
                        # Find highest and lowest waste dates
                        highest_date = daily_waste.idxmax()
                        highest_waste_date = daily_waste.max()
                        
                        lowest_date = daily_waste.idxmin()
                        lowest_waste_date = daily_waste.min()
                        
                        # Determine trend direction
                        # Compare first half vs second half
                        midpoint = len(daily_waste) // 2
                        first_half_avg = daily_waste.iloc[:midpoint].mean()
                        second_half_avg = daily_waste.iloc[midpoint:].mean()
                        
                        trend_pct = ((second_half_avg - first_half_avg) / first_half_avg * 100) if first_half_avg > 0 else 0
                        
                        # Highest waste date
                        insights.append({
                            "type": "trend",
                            "title": "Highest Waste Date",
                            "message": f"Peak waste was recorded on {highest_date}, with {highest_waste_date:.2f} kg average.",
                            "metric": round(highest_waste_date, 2),
                            "priority": "medium"
                        })
                        
                        # Lowest waste date
                        insights.append({
                            "type": "trend",
                            "title": "Lowest Waste Date",
                            "message": f"Minimum waste was recorded on {lowest_date}, with {lowest_waste_date:.2f} kg average.",
                            "metric": round(lowest_waste_date, 2),
                            "priority": "medium"
                        })
                        
                        # Trend direction (only if >10% difference)
                        if abs(trend_pct) > 10:
                            direction = "increased" if trend_pct > 0 else "decreased"
                            insights.append({
                                "type": "trend",
                                "title": "Waste Trend",
                                "message": f"Waste levels {direction} by approximately {abs(trend_pct):.1f}% across the date range.",
                                "metric": round(trend_pct, 1),
                                "priority": "high"
                            })
            except Exception as e:
                print(f"Error analyzing trend: {e}")
        
        # =====================================================================
        # E. COST INSIGHT (if cost_loss column exists)
        # =====================================================================
        cost_col = None
        if mapping and mapping.get('cost_loss'):
            cost_col = mapping.get('cost_loss')
        
        if cost_col and cost_col in df.columns:
            try:
                cost_data = pd.to_numeric(df[cost_col], errors='coerce').dropna()
                if len(cost_data) > 0:
                    total_cost = cost_data.sum()
                    avg_cost = cost_data.mean()
                    
                    if total_cost > 0:
                        # Currency symbol detection - default to ₹ for WasteSense
                        currency = "₹"
                        
                        insights.append({
                            "type": "financial",
                            "title": "Total Cost Loss",
                            "message": f"The dataset records a total estimated waste-related loss of {currency}{total_cost:,.2f}.",
                            "metric": round(total_cost, 2),
                            "priority": "high"
                        })
                        
                        insights.append({
                            "type": "financial",
                            "title": "Average Cost Loss",
                            "message": f"Average waste-related loss per record is {currency}{avg_cost:.2f}.",
                            "metric": round(avg_cost, 2),
                            "priority": "medium"
                        })
            except Exception as e:
                print(f"Error analyzing cost data: {e}")
        
        # =====================================================================
        # F. CATEGORY CONCENTRATION (if categorical field exists)
        # =====================================================================
        
        for field_key in categorical_fields:
            try:
                field_col = None
                if mapping and mapping.get(field_key):
                    field_col = mapping.get(field_key)
                
                if not field_col or field_col not in df.columns or not waste_col or waste_col not in df.columns:
                    continue
                
                # Get waste by category
                category_waste = df.groupby(field_col)[waste_col].sum().sort_values(ascending=False)
                
                if len(category_waste) > 0:
                    total_category_waste = category_waste.sum()
                    top_category_waste = category_waste.iloc[0]
                    concentration_pct = (top_category_waste / total_category_waste * 100) if total_category_waste > 0 else 0
                    
                    # Only report if one category dominates (>40%)
                    if concentration_pct > 40 and len(category_waste) > 1:
                        top_category = category_waste.idxmax()
                        field_label = field_key.replace('_', ' ').title()
                        
                        insights.append({
                            "type": "category",
                            "title": f"Waste Concentration",
                            "message": f"{top_category} accounts for {concentration_pct:.1f}% of total waste among {field_label}.",
                            "metric": round(concentration_pct, 1),
                            "priority": "medium"
                        })
                        break  # Only show one concentration insight
            except Exception as e:
                print(f"Error analyzing concentration: {e}")
        
        # =====================================================================
        # G. DATA QUALITY INSIGHTS
        # =====================================================================
        
        data_quality_issues = []
        
        # Check for missing values in mapped columns
        if waste_col and waste_col in df.columns:
            missing_waste = df[waste_col].isna().sum()
            if missing_waste > 0:
                missing_pct = (missing_waste / len(df) * 100)
                if missing_pct > 1:
                    data_quality_issues.append(
                        f"⚠️ {missing_pct:.1f}% of waste records are missing."
                    )
        
        # Check for negative values in waste
        if waste_col and waste_col in df.columns:
            negative_waste = (df[waste_col] < 0).sum()
            if negative_waste > 0:
                data_quality_issues.append(
                    f"⚠️ {negative_waste} records have negative waste values."
                )
        
        # Check for negative values in cost
        if cost_col and cost_col in df.columns:
            negative_cost = (df[cost_col] < 0).sum()
            if negative_cost > 0:
                data_quality_issues.append(
                    f"⚠️ {negative_cost} records have negative cost values."
                )
        
        # Check for duplicate rows
        duplicate_count = df.duplicated().sum()
        if duplicate_count > 0:
            data_quality_issues.append(
                f"⚠️ {duplicate_count} duplicate rows detected."
            )
        
        # Check for date parsing issues
        if date_col and date_col in df.columns:
            valid_dates = pd.to_datetime(df[date_col], errors='coerce').notna().sum()
            invalid_dates = len(df) - valid_dates
            if invalid_dates > 0:
                invalid_pct = (invalid_dates / len(df) * 100)
                if invalid_pct > 1:
                    data_quality_issues.append(
                        f"⚠️ {invalid_pct:.1f}% of date values could not be parsed."
                    )
        
        # If no issues found
        if len(data_quality_issues) == 0:
            insights.append({
                "type": "data_quality",
                "title": "Data Quality",
                "message": "✅ The dataset appears clean with no obvious data quality issues in the mapped analytical fields.",
                "metric": None,
                "priority": "low"
            })
        else:
            # Add issues as insights
            for issue_msg in data_quality_issues:
                insights.append({
                    "type": "data_quality",
                    "title": "Data Quality Alert",
                    "message": issue_msg,
                    "metric": None,
                    "priority": "high"
                })
        
        return insights
        
    except Exception as e:
        print(f"Error generating insights: {e}")
        return [{
            "type": "data_quality",
            "title": "Analysis Error",
            "message": f"Could not generate insights: {str(e)}",
            "metric": None,
            "priority": "high"
        }]


def get_model_path():
    """
    Get the absolute path to the model directory.
    Handles path resolution relative to this file's location.
    """
    # Get the directory where app.py is located (backend/)
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    # Go up one level to project root, then into model/
    project_root = os.path.dirname(backend_dir)
    model_dir = os.path.join(project_root, 'model')
    return model_dir

def load_model_and_features():
    """
    Load the saved ML model and feature metadata.
    
    Returns:
        tuple: (model, features_dict) or (None, None) if loading fails
    """
    try:
        model_dir = get_model_path()
        
        # Load the trained model pipeline
        model_path = os.path.join(model_dir, 'wastesense_model.joblib')
        model = joblib.load(model_path)
        
        # Load the feature metadata
        features_path = os.path.join(model_dir, 'model_features.json')
        with open(features_path, 'r') as f:
            features = json.load(f)
        
        print(f"✓ Model loaded from: {model_path}")
        print(f"✓ Features loaded from: {features_path}")
        return model, features
        
    except Exception as e:
        print(f"✗ Error loading model or features: {e}")
        return None, None

# Load model and features when app starts
MODEL, MODEL_FEATURES = load_model_and_features()

if MODEL is None or MODEL_FEATURES is None:
    print("✗ WARNING: Model or features could not be loaded!")
    print("  The API will not be functional until the model is available.")

# ============================================================================
# LOAD DATASET FOR EXPLANATIONS
# ============================================================================

DATASET_DF = None

def load_dataset():
    """Load the dataset for historical statistics in explanations."""
    global DATASET_DF
    try:
        backend_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(backend_dir)
        dataset_path = os.path.join(project_root, 'dataset', 'food_waste.csv')
        DATASET_DF = pd.read_csv(dataset_path)
        print(f"✓ Dataset loaded: {len(DATASET_DF)} records")
        return True
    except Exception as e:
        print(f"✗ Error loading dataset: {e}")
        return False

# Load dataset on startup
load_dataset()

# ============================================================================
# FEATURE IMPORTANCE EXTRACTION
# ============================================================================

def extract_feature_importance():
    """
    Extract feature importance from the trained model.
    
    Returns:
        dict: Feature importance with structure:
              {
                "Meal": 0.25,
                "Food_Category": 0.30,
                ...
              }
    """
    try:
        if MODEL is None:
            return {}
        
        # Get the LogisticRegression step from the pipeline
        lr_model = MODEL.named_steps.get('logisticregression')
        if lr_model is None:
            return {}
        
        # Get the OneHotEncoder step to understand feature names
        ohe = MODEL.named_steps.get('onehotencoder')
        if ohe is None:
            return {}
        
        feature_names = ohe.get_feature_names_out()
        
        # Get coefficients (use absolute values for importance magnitude)
        # Shape is (n_classes, n_features)
        coefficients = lr_model.coef_  # One row per class
        
        # Calculate mean absolute coefficient across all classes
        mean_abs_coef = np.abs(coefficients).mean(axis=0)
        
        # Map back to original feature names (before one-hot encoding)
        from collections import defaultdict
        feature_importance = defaultdict(float)
        
        for feat_idx, feat_name in enumerate(feature_names):
            # Extract original feature name from one-hot encoded name
            # Format is typically "original_feature_value"
            parts = feat_name.split('_', 1)
            if len(parts) == 2:
                original_feature = parts[0]
            else:
                original_feature = feat_name
            
            feature_importance[original_feature] += mean_abs_coef[feat_idx]
        
        # Exclude Unit_Price_per_kg from one-hot encoding (it's numerical)
        # It might be directly in the coefficients
        if hasattr(lr_model, 'n_features_in_'):
            # Check if there's a numerical feature slot
            n_ohe_features = len(feature_names)
            if lr_model.n_features_in_ > n_ohe_features:
                # There's a numerical feature
                numerical_coef = mean_abs_coef[n_ohe_features:].sum()
                feature_importance['Unit_Price_per_kg'] = numerical_coef
        
        return dict(feature_importance)
        
    except Exception as e:
        print(f"Error extracting feature importance: {e}")
        return {}

# Extract and cache feature importance
FEATURE_IMPORTANCE = extract_feature_importance()

def get_top_features(n=3):
    """Get top N features by importance."""
    if not FEATURE_IMPORTANCE:
        return []
    
    sorted_features = sorted(
        FEATURE_IMPORTANCE.items(),
        key=lambda x: x[1],
        reverse=True
    )
    
    # Normalize importance to percentages
    total_importance = sum(imp for _, imp in sorted_features)
    result = []
    for feature, importance in sorted_features[:n]:
        percentage = (importance / total_importance * 100) if total_importance > 0 else 0
        result.append({
            "feature": feature,
            "importance": round(percentage, 2)
        })
    
    return result

# ============================================================================
# EXPLANATION GENERATION
# ============================================================================

def generate_explanation(user_input, prediction):
    """
    Generate a human-readable explanation for the prediction based on historical data.
    
    Args:
        user_input (dict): User's input values
        prediction (str): The predicted waste level (LOW, MODERATE, HIGH)
    
    Returns:
        str: Explanation text
    """
    try:
        if DATASET_DF is None or DATASET_DF.empty:
            return "Additional explanation is currently unavailable."
        
        explanation_parts = []
        
        # Get overall statistics
        overall_avg_waste = DATASET_DF['Waste_Weight_kg'].mean()
        
        # Check each categorical feature
        features_to_check = ['Meal', 'Food_Category', 'Canteen_Section']
        relevant_features = []
        
        for feature in features_to_check:
            if feature not in user_input:
                continue
            
            user_value = user_input[feature]
            
            # Handle Canteen_Section (which might be 'A', 'B', etc, or 'Section A')
            if feature == 'Canteen_Section':
                # Normalize to just the letter
                if 'Section' in str(user_value):
                    search_value = user_value.split()[-1]
                else:
                    search_value = user_value
            else:
                search_value = user_value
            
            # Calculate average waste for this feature value
            mask = DATASET_DF[feature] == search_value
            if mask.sum() > 0:
                feature_avg_waste = DATASET_DF[mask]['Waste_Weight_kg'].mean()
                
                # Compare with overall average
                difference_pct = ((feature_avg_waste - overall_avg_waste) / overall_avg_waste) * 100
                
                if abs(difference_pct) > 5:  # Only mention if difference > 5%
                    direction = "higher" if feature_avg_waste > overall_avg_waste else "lower"
                    relevant_features.append(f"the selected {feature.lower()} ({user_value}) has shown {direction} average waste")
        
        # Build explanation
        if relevant_features:
            explanation = f"Based on historical records, {', and '.join(relevant_features)}. The model therefore classified this combination as {prediction}."
        else:
            explanation = f"Based on the model's analysis of the input features, this combination was classified as {prediction}."
        
        return explanation
        
    except Exception as e:
        print(f"Error generating explanation: {e}")
        return "Additional explanation is currently unavailable."

# ============================================================================
# COLUMN DETECTION SYSTEM
# ============================================================================

# Define column synonym mappings for automatic detection
COLUMN_SYNONYMS = {
    'waste_amount': [
        'waste', 'food_waste', 'waste_kg', 'waste_weight', 'waste_weight_kg',
        'leftover', 'leftovers', 'leftover_weight', 'discarded_food', 'discarded_weight',
        'food_discarded', 'waste_quantity', 'waste_amount', 'quantity_wasted'
    ],
    'date': [
        'date', 'record_date', 'transaction_date', 'day', 'timestamp'
    ],
    'meal': [
        'meal', 'meal_type', 'meal_period', 'serving', 'meal_time'
    ],
    'food_category': [
        'food', 'food_type', 'food_category', 'category', 'item',
        'food_item', 'menu_item'
    ],
    'canteen_section': [
        'section', 'canteen_section', 'counter', 'area', 'department', 'location'
    ],
    'unit_price': [
        'price', 'unit_price', 'price_per_kg', 'unit_price_per_kg', 'cost_per_kg'
    ],
    'cost_loss': [
        'cost_loss', 'loss', 'financial_loss', 'waste_cost', 'estimated_loss', 'monetary_loss'
    ]
}

def detect_columns(df):
    """
    Automatically detect semantic columns in a DataFrame.
    
    Args:
        df (pd.DataFrame): Input dataframe to analyze
        
    Returns:
        dict: Detected columns with confidence scores and methods
        
    Example:
        {
            "waste_amount": {
                "column": "waste_kg",
                "confidence": 0.92,
                "method": "synonym_match",
                "alternatives": []
            },
            "meal": {
                "column": null,
                "confidence": 0,
                "method": null,
                "alternatives": []
            }
        }
    """
    
    result = {}
    df_columns_lower = {col.lower(): col for col in df.columns}
    
    for semantic_field, synonyms in COLUMN_SYNONYMS.items():
        best_match = None
        best_confidence = 0
        alternatives = []
        detection_method = None
        
        # Try exact match (case-insensitive)
        for synonym in synonyms:
            if synonym.lower() in df_columns_lower:
                match_col = df_columns_lower[synonym.lower()]
                
                # Exact synonym match
                if synonym.lower() == match_col.lower():
                    confidence = 0.95
                else:
                    confidence = 0.90
                
                if confidence > best_confidence:
                    if best_match is not None:
                        alternatives.append(best_match)
                    best_match = match_col
                    best_confidence = confidence
                    detection_method = "synonym_match"
                elif confidence > 0.85:
                    alternatives.append(match_col)
        
        # Try partial matching if no exact match
        if best_match is None and semantic_field == 'waste_amount':
            for col in df.columns:
                col_lower = col.lower()
                # Look for keywords
                if any(kw in col_lower for kw in ['waste', 'leftover', 'discard']):
                    # Check if it's numeric
                    if pd.api.types.is_numeric_dtype(df[col]):
                        best_match = col
                        best_confidence = 0.75
                        detection_method = "partial_match"
                        break
        
        result[semantic_field] = {
            "column": best_match,
            "confidence": round(best_confidence, 2),
            "method": detection_method,
            "alternatives": list(set(alternatives))  # Remove duplicates
        }
    
    return result

# ============================================================================
# HEALTH CHECK ENDPOINT
# ============================================================================

@app.route('/api/health', methods=['GET'])
def health_check():
    """
    Health check endpoint to verify the API is running.
    
    Returns:
        JSON: Status message
    """
    if MODEL is None:
        return jsonify({
            "status": "error",
            "message": "API is running but model is not loaded"
        }), 503
    
    return jsonify({
        "status": "ok",
        "message": "WasteSense AI API is running"
    }), 200

# ============================================================================
# PREDICTION ENDPOINT
# ============================================================================

@app.route('/api/predict', methods=['POST'])
def predict():
    """
    Prediction endpoint that accepts JSON input and returns waste level prediction.
    
    Expected JSON input:
    {
        "Meal": "Lunch",
        "Canteen_Section": "A",
        "Food_Category": "Rice",
        "Day_of_Week": "Monday",
        "Month": "July",
        "Weekend_or_Weekday": "Weekday",
        "Unit_Price_per_kg": 10
    }
    
    Returns:
        JSON: Prediction and confidence
        
    Error Responses:
        400: Invalid or missing input
        500: Server error during prediction
    """
    
    # Check if model is loaded
    if MODEL is None:
        return jsonify({
            "error": "Model is not available"
        }), 500
    
    # ========== STEP 1: VALIDATE INPUT ==========
    try:
        # Get JSON data from request
        data = request.get_json()
        
        if data is None:
            return jsonify({
                "error": "Request body must be valid JSON"
            }), 400
        
    except Exception as e:
        return jsonify({
            "error": "Failed to parse request JSON"
        }), 400
    
    # ========== STEP 2: CHECK REQUIRED FIELDS ==========
    required_fields = MODEL_FEATURES['input_features']
    
    missing_fields = [field for field in required_fields if field not in data]
    if missing_fields:
        return jsonify({
            "error": f"Missing required fields: {', '.join(missing_fields)}"
        }), 400
    
    # ========== STEP 3: VALIDATE DATA TYPES ==========
    try:
        # Validate that Unit_Price_per_kg is numeric
        try:
            price = float(data['Unit_Price_per_kg'])
        except (ValueError, TypeError):
            return jsonify({
                "error": "Unit_Price_per_kg must be a number"
            }), 400
        
        # Check if price is in valid range (optional sanity check)
        if price < 0:
            return jsonify({
                "error": "Unit_Price_per_kg must be non-negative"
            }), 400
        
    except Exception as e:
        return jsonify({
            "error": "Invalid data types in input"
        }), 400
    
    # ========== STEP 4: CREATE DATAFRAME ==========
    try:
        # Create a DataFrame with exactly the features the model expects
        # IMPORTANT: Feature order must match the training data
        record_dict = {field: data[field] for field in required_fields}
        
        # Create DataFrame with a single row
        input_df = pd.DataFrame([record_dict])
        
        # Verify we have all expected columns
        if not all(col in input_df.columns for col in required_fields):
            return jsonify({
                "error": "Failed to create input dataframe with required features"
            }), 400
        
    except Exception as e:
        return jsonify({
            "error": "Failed to process input data"
        }), 400
    
    # ========== STEP 5: MAKE PREDICTION ==========
    try:
        # Get the predicted class
        prediction = MODEL.predict(input_df)[0]
        
        # Get prediction probabilities (for confidence)
        try:
            probabilities = MODEL.predict_proba(input_df)[0]
            # Get the index of the predicted class
            class_index = list(MODEL.classes_).index(prediction)
            confidence = float(probabilities[class_index]) * 100
            confidence = round(confidence, 2)
        except:
            # If predict_proba is not available, set confidence to null
            confidence = None
        
    except Exception as e:
        return jsonify({
            "error": "Failed to generate prediction"
        }), 500
    
    # ========== STEP 6: GENERATE EXPLANATION ==========
    try:
        key_factors = get_top_features(n=3)
        explanation = generate_explanation(data, prediction)
    except Exception as e:
        key_factors = []
        explanation = "Additional explanation is currently unavailable."
    
    # ========== STEP 7: RETURN PREDICTION ==========
    response = {
        "prediction": prediction,
        "confidence": confidence,
        "key_factors": key_factors,
        "explanation": explanation
    }
    
    return jsonify(response), 200

# ============================================================================
# ANALYTICS ENDPOINT
# ============================================================================

def classify_waste_level(waste_kg):
    """
    Classify waste weight into LOW, MODERATE, or HIGH.
    
    This function uses the EXACT SAME logic from STEP 10 of the notebook.
    It uses quantile-based thresholds (33rd and 67th percentiles).
    
    Args:
        waste_kg (float): Waste weight in kilograms
        
    Returns:
        str: Classification ('LOW', 'MODERATE', or 'HIGH')
    """
    # Note: These thresholds are computed from the dataset
    # They are calculated fresh each time from the actual data
    # to ensure consistency with any data changes
    pass  # Will be calculated dynamically in analytics endpoint


def get_dataset_path():
    """
    Get the absolute path to the dataset CSV file.
    """
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(backend_dir)
    dataset_path = os.path.join(project_root, 'dataset', 'food_waste.csv')
    return dataset_path


@app.route('/api/analytics', methods=['GET'])
def analytics():
    """
    Universal analytics endpoint that supports both uploaded and default datasets.
    
    If a confirmed uploaded dataset exists:
        Uses that dataset with its confirmed column mapping
    Otherwise:
        Falls back to dataset/food_waste.csv with default column names
    
    Returns:
        JSON: {
            "total_records": int,
            "average_waste": float,
            "total_waste": float,
            "total_cost_loss": float (or null if not available),
            "high_waste_records": int,
            "average_waste_by_meal": {meal: waste} (or null),
            "average_waste_by_food_category": {category: waste} (or null),
            "average_waste_by_section": {section: waste} (or null),
            "waste_distribution": {LOW: count, MODERATE: count, HIGH: count},
            "waste_trend": [{date, average_waste, total_waste, records}, ...] (or null),
            "capabilities": {
                "date": bool,
                "meal": bool,
                "food_category": bool,
                "canteen_section": bool,
                "unit_price": bool,
                "cost_loss": bool,
                "waste_amount": bool
            },
            "dataset_info": {
                "is_custom": bool,
                "filename": str
            }
        }
        
    Error Responses:
        500: Error loading or processing dataset
    """
    
    try:
        # ========== LOAD AND NORMALIZE DATASET ==========
        if ACTIVE_DATASET:
            # Use active uploaded dataset
            dataset_id = ACTIVE_DATASET['dataset_id']
            if dataset_id not in UPLOADED_DATASETS:
                # Dataset was cleared, fall back to default
                df = pd.read_csv(get_dataset_path())
                mapping = None
                is_custom = False
                dataset_filename = "food_waste.csv"
            else:
                df = UPLOADED_DATASETS[dataset_id]['df'].copy()
                mapping = ACTIVE_DATASET['mapping']
                df_normalized, capabilities = normalize_dataframe(df, mapping)
                df = df_normalized
                is_custom = True
                dataset_filename = ACTIVE_DATASET['filename']
        else:
            # Use default dataset
            df = pd.read_csv(get_dataset_path())
            mapping = None
            is_custom = False
            dataset_filename = "food_waste.csv"
        
        # ========== SET UP COLUMN NAMES ==========
        # If using custom dataset with normalization, use _internal_* names
        # If using default dataset, use hardcoded names
        if is_custom and mapping:
            waste_col = '_internal_waste_amount'
            date_col = '_internal_date' if capabilities['date'] else None
            meal_col = '_internal_meal' if capabilities['meal'] else None
            category_col = '_internal_food_category' if capabilities['food_category'] else None
            section_col = '_internal_canteen_section' if capabilities['canteen_section'] else None
            price_col = '_internal_unit_price' if capabilities['unit_price'] else None
            cost_col = '_internal_cost_loss' if capabilities['cost_loss'] else None
        else:
            # Default dataset - use the original column names
            waste_col = 'Waste_Weight_kg'
            date_col = 'Date'
            meal_col = 'Meal'
            category_col = 'Food_Category'
            section_col = 'Canteen_Section'
            price_col = 'Unit_Price_per_kg'
            cost_col = 'Cost_Loss'
            
            # Set capabilities for default dataset (all fields present)
            capabilities = {
                'waste_amount': True,
                'date': True,
                'meal': True,
                'food_category': True,
                'canteen_section': True,
                'unit_price': True,
                'cost_loss': True
            }
        
        # ========== ALWAYS CALCULATE: WASTE BASICS ==========
        # These require waste_amount column
        if not capabilities['waste_amount']:
            return jsonify({
                "error": "Dataset does not contain a waste amount column."
            }), 400
        
        # Remove any NaN values in waste column
        df = df[df[waste_col].notna()].copy()
        
        # Total records
        total_records = len(df)
        
        # Average waste
        average_waste = round(float(df[waste_col].mean()), 2)
        
        # Total waste
        total_waste = round(float(df[waste_col].sum()), 2)
        
        # ========== CALCULATE WASTE CLASSIFICATION ==========
        waste = df[waste_col]
        p33 = waste.quantile(0.33)
        p67 = waste.quantile(0.67)
        
        def classify_waste(waste_kg):
            if waste_kg < p33:
                return 'LOW'
            elif waste_kg < p67:
                return 'MODERATE'
            else:
                return 'HIGH'
        
        df['_waste_level'] = df[waste_col].apply(classify_waste)
        high_waste_records = int((df['_waste_level'] == 'HIGH').sum())
        waste_counts = df['_waste_level'].value_counts()
        waste_distribution = {
            'LOW': int(waste_counts.get('LOW', 0)),
            'MODERATE': int(waste_counts.get('MODERATE', 0)),
            'HIGH': int(waste_counts.get('HIGH', 0))
        }
        
        # ========== CONDITIONALLY CALCULATE: COST LOSS ==========
        total_cost_loss = None
        if capabilities['cost_loss'] and cost_col and cost_col in df.columns:
            df_cost = df[df[cost_col].notna()].copy()
            total_cost_loss = round(float(df_cost[cost_col].sum()), 2)
        
        # ========== CONDITIONALLY CALCULATE: AVERAGE BY MEAL ==========
        average_waste_by_meal = None
        if capabilities['meal'] and meal_col and meal_col in df.columns:
            df_meal = df[df[meal_col].notna()].copy()
            if len(df_meal) > 0:
                avg_by_meal = df_meal.groupby(meal_col)[waste_col].mean().round(2).to_dict()
                average_waste_by_meal = {
                    meal: float(value) for meal, value in avg_by_meal.items()
                }
        
        # ========== CONDITIONALLY CALCULATE: AVERAGE BY FOOD CATEGORY ==========
        average_waste_by_food_category = None
        if capabilities['food_category'] and category_col and category_col in df.columns:
            df_category = df[df[category_col].notna()].copy()
            if len(df_category) > 0:
                avg_by_category = df_category.groupby(category_col)[waste_col].mean().round(2).to_dict()
                average_waste_by_food_category = {
                    category: float(value) for category, value in avg_by_category.items()
                }
        
        # ========== CONDITIONALLY CALCULATE: AVERAGE BY SECTION ==========
        average_waste_by_section = None
        if capabilities['canteen_section'] and section_col and section_col in df.columns:
            df_section = df[df[section_col].notna()].copy()
            if len(df_section) > 0:
                avg_by_section = df_section.groupby(section_col)[waste_col].mean().round(2).to_dict()
                average_waste_by_section = {
                    section: float(value) for section, value in avg_by_section.items()
                }
        
        # ========== CONDITIONALLY CALCULATE: WASTE TREND OVER TIME ==========
        waste_trend = None
        if capabilities['date'] and date_col and date_col in df.columns:
            df_trend = df[[date_col, waste_col]].copy()
            df_trend[date_col] = pd.to_datetime(df_trend[date_col], errors='coerce')
            df_trend = df_trend.dropna(subset=[date_col]).copy()
            
            if len(df_trend) > 0:
                trend_summary = (
                    df_trend.groupby(date_col, as_index=False)
                    .agg(
                        average_waste=(waste_col, 'mean'),
                        total_waste=(waste_col, 'sum'),
                        records=(waste_col, 'size')
                    )
                    .sort_values(date_col)
                    .reset_index(drop=True)
                )
                waste_trend = [
                    {
                        'date': row[date_col].strftime('%Y-%m-%d'),
                        'average_waste': round(float(row['average_waste']), 2),
                        'total_waste': round(float(row['total_waste']), 2),
                        'records': int(row['records'])
                    }
                    for _, row in trend_summary.iterrows()
                ]
        
        # ========== COMPILE RESPONSE ==========
        
        # Calculate ML compatibility if custom dataset
        ml_compatibility = None
        if is_custom and mapping:
            ml_compatibility = check_ml_compatibility(mapping)
        
        response = {
            'total_records': total_records,
            'average_waste': average_waste,
            'total_waste': total_waste,
            'total_cost_loss': total_cost_loss,
            'high_waste_records': high_waste_records,
            'average_waste_by_meal': average_waste_by_meal,
            'average_waste_by_food_category': average_waste_by_food_category,
            'average_waste_by_section': average_waste_by_section,
            'waste_distribution': waste_distribution,
            'waste_trend': waste_trend,
            'capabilities': capabilities,
            'dataset_info': {
                'is_custom': is_custom,
                'filename': dataset_filename
            },
            'ml_compatibility': ml_compatibility
        }
        
        return jsonify(response), 200
        
    except FileNotFoundError:
        return jsonify({
            "error": "Dataset file not found"
        }), 500
    except Exception as e:
        print(f"Analytics error: {str(e)}")
        return jsonify({
            "error": f"Failed to calculate analytics: {str(e)}"
        }), 500

# ============================================================================
# CSV UPLOAD AND DATASET MANAGEMENT ENDPOINTS
# ============================================================================

@app.route('/api/upload-csv', methods=['POST'])
def upload_csv():
    """
    Upload and validate a CSV file.
    
    Accepts multipart/form-data with a 'file' field.
    
    Returns:
        JSON: {
            "dataset_id": "unique-id",
            "filename": "original-name.csv",
            "rows": 2600,
            "columns": 8,
            "column_names": [...],
            "preview": [...5 rows...],
            "detected_schema": {...}
        }
        
    Error Responses:
        400: Invalid file or missing waste_amount column
        500: Server error
    """
    
    # ========== VALIDATION ==========
    
    # Check if file is in request
    if 'file' not in request.files:
        return jsonify({
            "error": "No file provided. Please include a 'file' field in your request."
        }), 400
    
    file = request.files['file']
    
    # Check if file was actually selected
    if file.filename == '':
        return jsonify({
            "error": "No file selected."
        }), 400
    
    # Check file extension
    if not allowed_file(file.filename):
        return jsonify({
            "error": "Only CSV files are allowed. Please upload a .csv file."
        }), 400
    
    # Check file size
    file.seek(0, 2)  # Seek to end
    file_size = file.tell()
    file.seek(0)  # Seek back to start
    
    if file_size == 0:
        return jsonify({
            "error": "The file is empty. Please upload a CSV with data."
        }), 400
    
    if file_size > MAX_FILE_SIZE:
        return jsonify({
            "error": f"File is too large. Maximum size is {MAX_FILE_SIZE / (1024*1024):.0f} MB."
        }), 400
    
    # ========== READ CSV ==========
    try:
        # Read the CSV into a DataFrame
        df = pd.read_csv(file)
        
        if df.empty:
            return jsonify({
                "error": "The CSV file is empty (no data rows found)."
            }), 400
        
        if len(df.columns) == 0:
            return jsonify({
                "error": "The CSV file has no columns."
            }), 400
        
    except pd.errors.ParserError:
        return jsonify({
            "error": "Failed to parse the CSV file. Please ensure it is a valid CSV."
        }), 400
    except Exception as e:
        return jsonify({
            "error": f"Failed to read the file: {str(e)}"
        }), 400
    
    # ========== VALIDATE WASTE AMOUNT COLUMN ==========
    
    detected = detect_columns(df)
    
    # Waste amount is REQUIRED
    if detected['waste_amount']['column'] is None:
        return jsonify({
            "error": "This file does not appear to contain a food-waste quantity column. "
                     "Please ensure your CSV has a column with waste/leftover/discarded weight data."
        }), 400
    
    # ========== GENERATE DATASET ID ==========
    dataset_id = str(uuid.uuid4())[:8]
    
    # ========== STORE DATASET IN SESSION ==========
    UPLOADED_DATASETS[dataset_id] = {
        "df": df,
        "filename": secure_filename(file.filename),
        "mapping": None,  # Will be set after user confirmation
        "detected_schema": detected
    }
    
    # ========== GENERATE PREVIEW ==========
    preview_rows = df.head(5).to_dict(orient='records')
    
    # ========== COMPILE RESPONSE ==========
    response = {
        "dataset_id": dataset_id,
        "filename": secure_filename(file.filename),
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "column_names": list(df.columns),
        "preview": preview_rows,
        "detected_schema": detected
    }
    
    return jsonify(response), 200


@app.route('/api/dataset/confirm', methods=['POST'])
def confirm_dataset_mapping():
    """
    Confirm the column mapping for an uploaded dataset.
    
    Expected JSON:
    {
        "dataset_id": "unique-id",
        "waste_amount": "column_name",
        "date": "column_name",
        "meal": "column_name",
        ...
    }
    
    Returns:
        JSON: {
            "status": "confirmed",
            "dataset_id": "unique-id",
            "mapping": {...}
        }
        
    Error Responses:
        400: Invalid dataset_id, missing waste_amount, or invalid column name
        500: Server error
    """
    
    try:
        data = request.get_json()
        if data is None:
            return jsonify({
                "error": "Request body must be valid JSON"
            }), 400
    except Exception as e:
        return jsonify({
            "error": "Failed to parse request JSON"
        }), 400
    
    # ========== DEBUG LOGGING ==========
    print("\n" + "=" * 70)
    print("DATASET CONFIRMATION REQUEST")
    print("=" * 70)
    print(f"Request data: {json.dumps(data, indent=2)}")
    
    # ========== VALIDATE DATASET ID ==========
    dataset_id = data.get('dataset_id')
    print(f"Dataset ID: {dataset_id}")
    
    if not dataset_id or dataset_id not in UPLOADED_DATASETS:
        print(f"✗ Invalid dataset_id. Available: {list(UPLOADED_DATASETS.keys())}")
        return jsonify({
            "error": "Invalid or missing dataset_id. Please upload a dataset first."
        }), 400
    
    stored_dataset = UPLOADED_DATASETS[dataset_id]
    df = stored_dataset['df']
    print(f"✓ Dataset found. Columns: {list(df.columns)}")
    
    # ========== VALIDATE MAPPING ==========
    # waste_amount is REQUIRED
    waste_col = data.get('waste_amount')
    print(f"Waste Amount Column: {waste_col}")
    
    if not waste_col:
        print("✗ waste_amount not specified")
        return jsonify({
            "error": "waste_amount mapping is required."
        }), 400
    
    if waste_col not in df.columns:
        print(f"✗ Waste column '{waste_col}' not found in dataset columns: {list(df.columns)}")
        return jsonify({
            "error": f"Column '{waste_col}' not found in the dataset."
        }), 400
    
    # Validate that waste column is numeric
    if not pd.api.types.is_numeric_dtype(df[waste_col]):
        print(f"✗ Waste column '{waste_col}' is not numeric: {df[waste_col].dtype}")
        return jsonify({
            "error": f"The waste_amount column '{waste_col}' must contain numeric values."
        }), 400
    
    print(f"✓ Waste column valid: {waste_col} (dtype: {df[waste_col].dtype})")
    
    # ========== VALIDATE OPTIONAL COLUMNS ==========
    optional_fields = ['date', 'meal', 'food_category', 'canteen_section', 'unit_price', 'cost_loss']
    
    for field in optional_fields:
        column = data.get(field)
        if column is not None and column != '':  # Only validate if provided and not empty
            if column not in df.columns:
                print(f"✗ Optional column '{column}' (for {field}) not found")
                return jsonify({
                    "error": f"Column '{column}' (for {field}) not found in the dataset."
                }), 400
            print(f"✓ Optional field '{field}' -> '{column}'")
    
    # ========== STORE CONFIRMED MAPPING ==========
    confirmed_mapping = {
        'waste_amount': waste_col,
        'date': data.get('date') or None,
        'meal': data.get('meal') or None,
        'food_category': data.get('food_category') or None,
        'canteen_section': data.get('canteen_section') or None,
        'unit_price': data.get('unit_price') or None,
        'cost_loss': data.get('cost_loss') or None
    }
    
    UPLOADED_DATASETS[dataset_id]['mapping'] = confirmed_mapping
    print(f"\n✓ Confirmed Mapping: {json.dumps(confirmed_mapping, indent=2)}")
    
    # ========== SET AS ACTIVE DATASET ==========
    global ACTIVE_DATASET
    ACTIVE_DATASET = {
        'dataset_id': dataset_id,
        'filename': UPLOADED_DATASETS[dataset_id]['filename'],
        'rows': len(df),
        'columns': len(df.columns),
        'mapping': confirmed_mapping,
        'is_custom': True,
        'df': df  # Store the dataframe for later access
    }
    print(f"✓ Set as ACTIVE_DATASET: {ACTIVE_DATASET['filename']} ({ACTIVE_DATASET['rows']} rows)")
    
    # ========== CHECK ML COMPATIBILITY ==========
    ml_compatibility = check_ml_compatibility(confirmed_mapping)
    ACTIVE_DATASET['ml_compatibility'] = ml_compatibility
    print(f"\n✓ ML Compatibility Check:")
    print(f"  Available: {ml_compatibility['available']}")
    print(f"  Available Features: {ml_compatibility['available_features']}")
    print(f"  Missing Features: {ml_compatibility['missing_features']}")
    print("=" * 70 + "\n")
    
    # ========== RETURN CONFIRMATION ==========
    response = {
        "status": "confirmed",
        "dataset_id": dataset_id,
        "mapping": confirmed_mapping,
        "ml_compatibility": ml_compatibility
    }
    
    return jsonify(response), 200

@app.route('/api/dataset/info', methods=['GET'])
def dataset_info():
    """
    Get information about the currently active dataset.
    
    Returns:
        JSON: {
            "is_custom": bool,
            "filename": str,
            "rows": int,
            "columns": int,
            "dataset_id": str (if custom),
            "ml_compatibility": {
                "available": bool,
                "missing_features": [],
                "available_features": [],
                "message": str
            }
        }
    """
    try:
        if ACTIVE_DATASET:
            response = {
                "is_custom": ACTIVE_DATASET['is_custom'],
                "filename": ACTIVE_DATASET['filename'],
                "rows": ACTIVE_DATASET['rows'],
                "columns": ACTIVE_DATASET['columns'],
                "dataset_id": ACTIVE_DATASET.get('dataset_id'),
                "ml_compatibility": ACTIVE_DATASET.get('ml_compatibility')
            }
        else:
            # Return info about default dataset (all features available)
            df = pd.read_csv(get_dataset_path())
            
            # Default dataset has all required fields
            ml_compatibility = {
                "available": True,
                "missing_features": [],
                "available_features": [
                    "meal",
                    "canteen_section",
                    "food_category",
                    "unit_price",
                    "date",
                    "waste_amount"
                ],
                "message": "This dataset contains the required features for the WasteSense ML classifier."
            }
            
            response = {
                "is_custom": False,
                "filename": "food_waste.csv",
                "rows": len(df),
                "columns": len(df.columns),
                "ml_compatibility": ml_compatibility
            }
        
        return jsonify(response), 200
        
    except Exception as e:
        return jsonify({
            "error": f"Failed to get dataset info: {str(e)}"
        }), 500

@app.route('/api/insights', methods=['GET'])
def get_insights():
    """
    Generate automatic data-driven insights from the active dataset.
    
    Uses deterministic data analysis (pandas/statistics only) to identify
    patterns, trends, and quality issues in the dataset.
    
    Returns:
        JSON: {
            "insights": [
                {
                    "type": "overview|waste|trend|category|financial|data_quality",
                    "title": "Insight Title",
                    "message": "Human-readable message",
                    "metric": numeric_value or null,
                    "priority": "high|medium|low"
                },
                ...
            ],
            "dataset_info": {
                "is_custom": bool,
                "filename": str,
                "total_records": int
            }
        }
        
    Error Responses:
        500: Server error during analysis
    """
    
    try:
        # ========== LOAD DATASET AND MAPPING ==========
        if ACTIVE_DATASET:
            df = ACTIVE_DATASET.get('df', pd.DataFrame()).copy()
            mapping = ACTIVE_DATASET.get('mapping', {})
            is_custom = True
            filename = ACTIVE_DATASET.get('filename', 'Unknown')
            dataset_id = ACTIVE_DATASET.get('dataset_id')
        else:
            # Use default dataset
            df = pd.read_csv(get_dataset_path()).copy()
            mapping = {
                'waste_amount': 'Waste_Weight_kg',
                'date': 'Date',
                'meal': 'Meal',
                'food_category': 'Food_Category',
                'canteen_section': 'Canteen_Section',
                'unit_price': 'Unit_Price_per_kg',
                'cost_loss': 'Cost_Loss'
            }
            is_custom = False
            filename = 'food_waste.csv'
            dataset_id = None
        
        # ========== GENERATE INSIGHTS ==========
        insights = generate_insights(df, mapping)
        
        # ========== COMPILE RESPONSE ==========
        response = {
            "insights": insights,
            "dataset_info": {
                "is_custom": is_custom,
                "filename": filename,
                "total_records": len(df),
                "dataset_id": dataset_id
            }
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        print(f"Error generating insights: {str(e)}")
        return jsonify({
            "error": f"Failed to generate insights: {str(e)}"
        }), 500

@app.route('/api/dataset/values', methods=['GET'])
def get_dataset_values():
    """
    Get unique values from categorical columns of the active dataset.
    
    Returns:
        JSON: {
            "meal": [...],
            "food_category": [...],
            "canteen_section": [...],
            "unit_price_min": float,
            "unit_price_max": float,
            "unit_price_mean": float
        }
    """
    try:
        # Get the active dataset (custom or default)
        if ACTIVE_DATASET:
            df = ACTIVE_DATASET.get('df')
            mapping = ACTIVE_DATASET.get('mapping', {})
            filename = ACTIVE_DATASET.get('filename')
        else:
            # Use default dataset
            df = pd.read_csv(get_dataset_path())
            mapping = {
                'meal': 'Meal',
                'food_category': 'Food_Category',
                'canteen_section': 'Canteen_Section',
                'unit_price': 'Unit_Price_per_kg'
            }
            filename = 'food_waste.csv'
        
        # Get unique values from categorical columns
        response = {
            'dataset': filename,
            'is_custom': ACTIVE_DATASET is not None and ACTIVE_DATASET.get('is_custom', False),
            'meal': [],
            'food_category': [],
            'canteen_section': [],
            'unit_price_min': 0,
            'unit_price_max': 0,
            'unit_price_mean': 0
        }
        
        # Extract meal values
        meal_col = mapping.get('meal')
        if meal_col and meal_col in df.columns:
            response['meal'] = sorted(df[meal_col].dropna().unique().astype(str).tolist())
        
        # Extract food category values
        category_col = mapping.get('food_category')
        if category_col and category_col in df.columns:
            response['food_category'] = sorted(df[category_col].dropna().unique().astype(str).tolist())
        
        # Extract canteen section values
        section_col = mapping.get('canteen_section')
        if section_col and section_col in df.columns:
            response['canteen_section'] = sorted(df[section_col].dropna().unique().astype(str).tolist())
        
        # Extract unit price statistics
        price_col = mapping.get('unit_price')
        if price_col and price_col in df.columns:
            prices = pd.to_numeric(df[price_col], errors='coerce').dropna()
            if len(prices) > 0:
                response['unit_price_min'] = float(prices.min())
                response['unit_price_max'] = float(prices.max())
                response['unit_price_mean'] = float(prices.mean())
        
        return jsonify(response), 200
        
    except Exception as e:
        print(f"Error getting dataset values: {str(e)}")
        return jsonify({
            "error": f"Failed to get dataset values: {str(e)}"
        }), 500

@app.route('/api/dataset/reset', methods=['POST'])
def reset_dataset():
    """
    Reset to the default dataset.
    
    Clears the active uploaded dataset and returns to using dataset/food_waste.csv
    
    Returns:
        JSON: {
            "status": "reset",
            "message": "Default dataset restored."
        }
    """
    try:
        global ACTIVE_DATASET
        ACTIVE_DATASET = None
        
        print("\n" + "=" * 70)
        print("DATASET RESET")
        print("=" * 70)
        print("✓ Active dataset cleared. Using default dataset.")
        print("=" * 70 + "\n")
        
        return jsonify({
            "status": "reset",
            "message": "Default dataset restored."
        }), 200
        
    except Exception as e:
        return jsonify({
            "error": f"Failed to reset dataset: {str(e)}"
        }), 500

# ============================================================================
# FRONTEND SERVING
# ============================================================================

def get_frontend_path():
    """Get the absolute path to the frontend directory."""
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(backend_dir)
    frontend_dir = os.path.join(project_root, 'frontend')
    return frontend_dir

@app.route('/favicon.ico')
def favicon():
    """Serve a lightweight favicon to prevent missing-resource warnings."""
    svg = b'''
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
      <rect width="64" height="64" rx="14" fill="#1d4ed8"/>
      <path d="M18 45V19h7.5c5.3 0 9 3.2 9 8.2 0 5.1-3.7 8.2-9 8.2H25V45h-7zm7-15.5h1.3c2.6 0 4.1-1.4 4.1-3.8 0-2.4-1.5-3.8-4.1-3.8H25v7.6z" fill="#fff"/>
      <circle cx="48" cy="20" r="6" fill="#facc15"/>
    </svg>
    '''
    return Response(svg, mimetype='image/svg+xml')

@app.route('/', methods=['GET'])
def serve_index():
    """Serve the main index.html file."""
    frontend_dir = get_frontend_path()
    return send_from_directory(frontend_dir, 'index.html')

@app.route('/<path:filename>', methods=['GET'])
def serve_static(filename):
    """Serve static files (CSS, JS)."""
    frontend_dir = get_frontend_path()
    return send_from_directory(frontend_dir, filename)

# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        "error": "Endpoint not found"
    }), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return jsonify({
        "error": "Internal server error"
    }), 500

# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == '__main__':
    print("=" * 70)
    print("WasteSense AI Flask Backend API")
    print("=" * 70)
    print("\nStarting server...")
    print("  Host: 0.0.0.0")
    print("  Port: 5000")
    print("  Debug: True")
    print("\nEndpoints:")
    print("  GET  http://localhost:5000/api/health")
    print("  POST http://localhost:5000/api/predict")
    print("  GET  http://localhost:5000/api/analytics")
    print("  POST http://localhost:5000/api/upload-csv")
    print("  POST http://localhost:5000/api/dataset/confirm")
    print("\nExample prediction request:")
    print("""
curl -X POST http://localhost:5000/api/predict \\
  -H "Content-Type: application/json" \\
  -d '{
    "Meal": "Lunch",
    "Canteen_Section": "A",
    "Food_Category": "Vegetables",
    "Day_of_Week": "Monday",
    "Month": "July",
    "Weekend_or_Weekday": "Weekday",
    "Unit_Price_per_kg": 3.5
  }'
    """)
    print("\nExample CSV upload:")
    print("""
curl -X POST http://localhost:5000/api/upload-csv \\
  -F "file=@dataset/food_waste.csv"
    """)
    print("\n" + "=" * 70)
    
    # Start the Flask development server
    app.run(host='0.0.0.0', port=5000, debug=True)
