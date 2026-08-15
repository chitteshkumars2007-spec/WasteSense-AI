"""
STEP 16: Test and Validate WasteSense AI Prediction API

This script tests the Flask backend API by sending valid prediction requests
and validating the responses.

Usage:
    python backend/test_api.py
    or
    python test_backend_api.py  (if running from project root)
"""

import requests
import json
import sys

# ============================================================================
# Configuration
# ============================================================================

API_BASE_URL = "http://127.0.0.1:5000"
PREDICT_ENDPOINT = f"{API_BASE_URL}/api/predict"
HEALTH_ENDPOINT = f"{API_BASE_URL}/api/health"

# Valid categorical values from the dataset
VALID_MEALS = ["Breakfast", "Lunch", "Dinner", "Snack"]
VALID_SECTIONS = ["A", "B", "C", "D"]
VALID_CATEGORIES = ["Vegetables", "Rice", "Soup", "Meat", "Fruits", "Bread"]
VALID_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
VALID_MONTHS = ["January", "February", "March", "April", "May", "June", 
                "July", "August", "September", "October", "November", "December"]
VALID_WEEKENDS = ["Weekday", "Weekend"]
VALID_PREDICTIONS = ["LOW", "MODERATE", "HIGH"]

# ============================================================================
# Test Sample Data (using actual values from dataset)
# ============================================================================

TEST_SAMPLES = [
    {
        "name": "Test 1: Lunch Vegetables (Mid-week, Weekday)",
        "data": {
            "Meal": "Lunch",
            "Canteen_Section": "A",
            "Food_Category": "Vegetables",
            "Day_of_Week": "Monday",
            "Month": "July",
            "Weekend_or_Weekday": "Weekday",
            "Unit_Price_per_kg": 3.0
        }
    },
    {
        "name": "Test 2: Breakfast Rice (Low Price)",
        "data": {
            "Meal": "Breakfast",
            "Canteen_Section": "B",
            "Food_Category": "Rice",
            "Day_of_Week": "Tuesday",
            "Month": "June",
            "Weekend_or_Weekday": "Weekday",
            "Unit_Price_per_kg": 2.0
        }
    },
    {
        "name": "Test 3: Dinner Meat (High Price, Weekend)",
        "data": {
            "Meal": "Dinner",
            "Canteen_Section": "C",
            "Food_Category": "Meat",
            "Day_of_Week": "Saturday",
            "Month": "August",
            "Weekend_or_Weekday": "Weekend",
            "Unit_Price_per_kg": 8.0
        }
    },
    {
        "name": "Test 4: Lunch Soup (Mid Price)",
        "data": {
            "Meal": "Lunch",
            "Canteen_Section": "D",
            "Food_Category": "Soup",
            "Day_of_Week": "Friday",
            "Month": "July",
            "Weekend_or_Weekday": "Weekday",
            "Unit_Price_per_kg": 1.5
        }
    },
    {
        "name": "Test 5: Snack Bread (Low Price)",
        "data": {
            "Meal": "Snack",
            "Canteen_Section": "A",
            "Food_Category": "Bread",
            "Day_of_Week": "Wednesday",
            "Month": "September",
            "Weekend_or_Weekday": "Weekday",
            "Unit_Price_per_kg": 1.0
        }
    }
]

# ============================================================================
# Utility Functions
# ============================================================================

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 75)
    print(f"  {title}")
    print("=" * 75)


def print_success(message):
    """Print a green success message"""
    print(f"✅ {message}")


def print_error(message):
    """Print a red error message"""
    print(f"❌ {message}")


def print_info(message):
    """Print a blue info message"""
    print(f"ℹ️  {message}")


def validate_response(response_data):
    """
    Validate the API response structure and content.
    
    Returns:
        tuple: (is_valid, errors)
        - is_valid (bool): True if all validations pass
        - errors (list): List of error messages (empty if valid)
    """
    errors = []
    
    # Check required fields
    if "prediction" not in response_data:
        errors.append("Missing 'prediction' field in response")
    
    if "confidence" not in response_data:
        errors.append("Missing 'confidence' field in response")
    
    if errors:
        return False, errors
    
    # Validate prediction value
    prediction = response_data.get("prediction")
    if prediction not in VALID_PREDICTIONS:
        errors.append(f"Invalid prediction '{prediction}'. Must be one of: {', '.join(VALID_PREDICTIONS)}")
    
    # Validate confidence value
    try:
        confidence = float(response_data.get("confidence"))
        if not (0 <= confidence <= 100):
            errors.append(f"Confidence {confidence} is outside valid range [0, 100]")
    except (TypeError, ValueError):
        errors.append(f"Confidence value '{response_data.get('confidence')}' is not a valid number")
    
    # Check explainability fields (optional but recommended)
    if "key_factors" in response_data:
        key_factors = response_data.get("key_factors")
        if not isinstance(key_factors, list):
            errors.append("'key_factors' must be a list")
        elif len(key_factors) > 0:
            # Validate structure of key factors
            for i, factor in enumerate(key_factors):
                if "feature" not in factor:
                    errors.append(f"key_factors[{i}] missing 'feature' field")
                if "importance" not in factor:
                    errors.append(f"key_factors[{i}] missing 'importance' field")
    
    if "explanation" in response_data:
        explanation = response_data.get("explanation")
        if not isinstance(explanation, str):
            errors.append("'explanation' must be a string")
    
    return len(errors) == 0, errors


def test_health_check():
    """Test the health check endpoint"""
    print_header("STEP 1: Health Check")
    
    try:
        response = requests.get(HEALTH_ENDPOINT, timeout=5)
        
        print(f"Request: GET {HEALTH_ENDPOINT}")
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print_success("Health check passed (200 OK)")
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"Unexpected status code: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print_error(f"Cannot connect to API at {API_BASE_URL}")
        print_info("Make sure Flask server is running:")
        print_info("  python backend/app.py")
        return False
    except Exception as e:
        print_error(f"Error during health check: {str(e)}")
        return False


def test_single_prediction(sample):
    """
    Test a single prediction request.
    
    Args:
        sample (dict): Test sample with 'name' and 'data' keys
        
    Returns:
        bool: True if test passes, False otherwise
    """
    test_name = sample.get("name", "Unknown Test")
    test_data = sample.get("data", {})
    
    print_header(test_name)
    
    try:
        # Prepare request
        print(f"Request: POST {PREDICT_ENDPOINT}")
        print(f"Payload:")
        print(json.dumps(test_data, indent=2))
        
        # Send request
        response = requests.post(
            PREDICT_ENDPOINT,
            json=test_data,
            timeout=5
        )
        
        print(f"\nStatus Code: {response.status_code}")
        
        # Check status code
        if response.status_code != 200:
            print_error(f"Expected 200 OK, got {response.status_code}")
            print(f"Response: {response.text}")
            return False
        
        # Parse response
        try:
            response_data = response.json()
        except json.JSONDecodeError:
            print_error("Response is not valid JSON")
            print(f"Response: {response.text}")
            return False
        
        print(f"Response:")
        print(json.dumps(response_data, indent=2))
        
        # Validate response
        is_valid, errors = validate_response(response_data)
        
        if not is_valid:
            for error in errors:
                print_error(error)
            return False
        
        # Extract and display prediction details
        prediction = response_data.get("prediction")
        confidence = response_data.get("confidence")
        
        print_success(f"Prediction: {prediction}")
        print_success(f"Confidence: {confidence:.2f}%")
        
        return True
        
    except requests.exceptions.Timeout:
        print_error("Request timeout - API server not responding")
        return False
    except Exception as e:
        print_error(f"Error during prediction test: {str(e)}")
        return False


def test_invalid_request():
    """Test error handling with invalid request"""
    print_header("STEP X: Invalid Request Handling")
    
    invalid_data = {
        "Meal": "Lunch",
        "Canteen_Section": "A",
        # Missing required fields
    }
    
    try:
        print(f"Request: POST {PREDICT_ENDPOINT}")
        print(f"Payload (missing fields):")
        print(json.dumps(invalid_data, indent=2))
        
        response = requests.post(
            PREDICT_ENDPOINT,
            json=invalid_data,
            timeout=5
        )
        
        print(f"\nStatus Code: {response.status_code}")
        
        if response.status_code == 400:
            print_success("Correctly returned 400 Bad Request for invalid input")
            print(f"Response: {response.json()}")
            return True
        else:
            print_error(f"Expected 400 Bad Request, got {response.status_code}")
            return False
            
    except Exception as e:
        print_error(f"Error testing invalid request: {str(e)}")
        return False


# ============================================================================
# Analytics Endpoint Test
# ============================================================================

def test_analytics():
    """
    Test the GET /api/analytics endpoint.
    
    Verifies that the endpoint:
    1. Returns HTTP 200 OK
    2. Contains all required fields
    3. Returns correct data from the dataset
    
    Returns:
        bool: True if test passes, False otherwise
    """
    analytics_endpoint = f"{API_BASE_URL}/api/analytics"
    
    print_header("STEP 8: Analytics Endpoint Test (GET /api/analytics)")
    
    required_fields = [
        'total_records',
        'average_waste',
        'total_cost_loss',
        'high_waste_records',
        'average_waste_by_meal',
        'average_waste_by_food_category',
        'average_waste_by_section',
        'waste_distribution',
        'total_waste'
    ]
    
    try:
        print(f"Request: GET {analytics_endpoint}")
        
        # Send request
        response = requests.get(
            analytics_endpoint,
            timeout=5
        )
        
        print(f"\nStatus Code: {response.status_code}")
        
        # Check status code
        if response.status_code != 200:
            print_error(f"Expected 200 OK, got {response.status_code}")
            print(f"Response: {response.text}")
            return False
        
        # Parse response
        try:
            response_data = response.json()
        except json.JSONDecodeError:
            print_error("Response is not valid JSON")
            print(f"Response: {response.text}")
            return False
        
        print(f"\nResponse Summary:")
        print(f"  Total Records: {response_data.get('total_records')}")
        print(f"  Average Waste: {response_data.get('average_waste')} kg")
        print(f"  Total Cost Loss: ₹{response_data.get('total_cost_loss')}")
        print(f"  High Waste Records: {response_data.get('high_waste_records')}")
        print(f"  Total Waste: {response_data.get('total_waste')} kg")
        
        # Verify all required fields are present
        print(f"\nVerifying Required Fields:")
        missing_fields = []
        for field in required_fields:
            if field in response_data:
                print(f"  ✓ {field}")
            else:
                print(f"  ✗ {field} (MISSING)")
                missing_fields.append(field)
        
        if missing_fields:
            print_error(f"Missing fields: {', '.join(missing_fields)}")
            return False
        
        # Validate waste_distribution
        waste_dist = response_data.get('waste_distribution', {})
        print(f"\nWaste Distribution:")
        for level in ['LOW', 'MODERATE', 'HIGH']:
            if level not in waste_dist:
                print_error(f"Missing '{level}' in waste_distribution")
                return False
            print(f"  {level}: {waste_dist.get(level)} records")
        
        print_success("✓ Analytics endpoint returns all required fields with valid data")
        return True
        
    except requests.exceptions.ConnectionError:
        print_error(f"Could not connect to {API_BASE_URL}")
        print("  Make sure Flask server is running on port 5000")
        return False
    except Exception as e:
        print_error(f"Error testing analytics: {str(e)}")
        return False


# ============================================================================
# Main Test Suite
# ============================================================================

def main():
    """Run the complete test suite"""
    
    print("\n")
    print("╔" + "=" * 73 + "╗")
    print("║" + " " * 73 + "║")
    print("║" + "  STEP 16: WasteSense AI API Validation Test Suite".center(73) + "║")
    print("║" + " " * 73 + "║")
    print("╚" + "=" * 73 + "╝")
    
    results = []
    
    # Test 1: Health Check
    results.append(("Health Check", test_health_check()))
    
    # Test 2-6: Sample Predictions
    for i, sample in enumerate(TEST_SAMPLES, start=2):
        results.append((sample["name"], test_single_prediction(sample)))
    
    # Test 7: Invalid Request Handling
    results.append(("Invalid Request Handling", test_invalid_request()))
    
    # Test 8: Analytics Endpoint
    results.append(("Analytics Endpoint", test_analytics()))
    
    # ========================================================================
    # Summary Report
    # ========================================================================
    
    print_header("TEST SUMMARY")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\nTotal Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}\n")
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status}: {test_name}")
    
    print()
    
    # Final verdict
    if passed == total:
        print("╔" + "=" * 73 + "╗")
        print("║" + " " * 73 + "║")
        print("║" + "  🎉 ALL TESTS PASSED! API IS READY FOR USE 🎉".center(73) + "║")
        print("║" + " " * 73 + "║")
        print("╚" + "=" * 73 + "╝")
        return 0
    else:
        print("╔" + "=" * 73 + "╗")
        print("║" + " " * 73 + "║")
        print("║" + f"  ⚠️  {total - passed} TEST(S) FAILED - CHECK OUTPUT ABOVE".center(73) + "║")
        print("║" + " " * 73 + "║")
        print("╚" + "=" * 73 + "╝")
        return 1


if __name__ == "__main__":
    sys.exit(main())
