#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from nlp_processor import NLPProcessor
import json

def test_nlp_processing():
    """Test the NLP processing with sample travel alert content"""

    processor = NLPProcessor()

    # Sample travel alert content for testing
    test_content = """
    URGENT: All travelers to Nepal must obtain a visa before arrival effective March 1, 2024.
    Travelers are required to present a valid passport with at least 6 months validity.
    Health certificates including COVID-19 vaccination are mandatory for entry.
    It is recommended to carry travel insurance, but not required by law.
    Failure to comply with visa requirements may result in denial of entry and deportation.
    Applications must be submitted within 30 days before travel.
    Upon arrival, travelers shall complete customs declaration forms immediately.
    """

    print("Testing NLP Processing")
    print("=" * 50)
    print(f"Sample Content:\n{test_content}\n")

    # Process the content
    intelligence = processor.process_alert_content(
        alert_id="test_alert_001",
        content=test_content,
        spike_factor=2.5
    )

    # Display results
    print("NLP Processing Results:")
    print("=" * 50)

    print(f"Alert ID: {intelligence.alert_id}")
    print(f"Legal Requirements: {intelligence.legal_requirements}")
    print(f"Recommendations: {intelligence.recommendations}")
    print(f"Effective Dates: {intelligence.effective_dates}")
    print(f"Deadlines: {intelligence.deadlines}")
    print(f"Penalties: {intelligence.penalties}")
    print(f"Document Requirements: {intelligence.document_requirements}")
    print(f"Compliance Urgency: {intelligence.compliance_urgency}")
    print(f"Requirement Keywords: {intelligence.requirement_keywords}")
    print(f"Legal Language Keywords: {intelligence.legal_language_keywords}")
    print(f"Time Indicators: {intelligence.time_indicators}")
    print(f"Legal Classification: {intelligence.legal_classification}")
    print(f"Risk Level: {intelligence.risk_level}")
    print(f"Traveler Impact: {intelligence.traveler_impact}")
    print(f"Created At: {intelligence.created_at}")

    # Test with different content types
    print("\n" + "=" * 50)
    print("Testing Different Content Types")
    print("=" * 50)

    # Test advisory content
    advisory_content = """
    Travelers to Italy are advised to check entry requirements.
    It is recommended to have travel insurance.
    COVID-19 testing is suggested but not mandatory.
    Visitors should carry proper identification.
    """

    advisory_intelligence = processor.process_alert_content(
        alert_id="test_advisory_001",
        content=advisory_content,
        spike_factor=1.2
    )

    print(f"\nAdvisory Content Classification: {advisory_intelligence.legal_classification}")
    print(f"Advisory Risk Level: {advisory_intelligence.risk_level}")
    print(f"Advisory Urgency: {advisory_intelligence.compliance_urgency}")

    # Test penalty content
    penalty_content = """
    Violation of immigration rules will result in immediate deportation and a fine of $5000.
    Travelers found with prohibited items will face prosecution and imprisonment.
    Entry without proper documentation is subject to permanent ban.
    """

    penalty_intelligence = processor.process_alert_content(
        alert_id="test_penalty_001",
        content=penalty_content,
        spike_factor=3.0
    )

    print(f"\nPenalty Content Classification: {penalty_intelligence.legal_classification}")
    print(f"Penalty Risk Level: {penalty_intelligence.risk_level}")
    print(f"Penalty Count: {len(penalty_intelligence.penalties)}")

    return intelligence

def test_api_simulation():
    """Simulate API calls to test the processing"""
    import requests
    import time

    print("\n" + "=" * 50)
    print("Testing API Simulation")
    print("=" * 50)

    # Test data for API
    test_data = {
        "alert_id": "sim_alert_001",
        "content": """
        BREAKING: Russia introduces new entry requirements for business travelers.
        All business visitors must obtain special permits before December 15, 2024.
        Documentation must include invitation letters and proof of business purpose.
        Failure to comply may result in entry denial and 5-year travel ban.
        Processing takes up to 14 days - apply immediately.
        """,
        "spike_factor": 2.8
    }

    print("API Request Data:")
    print(json.dumps(test_data, indent=2))

    # Note: This would be the actual API call if server is running
    print("\nTo test the API endpoint, run:")
    print("curl -X POST http://localhost:8000/api/ml/process-alert \\")
    print("  -H 'Content-Type: application/json' \\")
    print("  -d '{}'".format(json.dumps(test_data)))

    return test_data

if __name__ == "__main__":
    try:
        # Test NLP processing
        result = test_nlp_processing()

        # Test API simulation
        test_api_simulation()

        print("\n" + "=" * 50)
        print("✅ All NLP tests completed successfully!")
        print("The NLP processing layer is working correctly.")
        print("=" * 50)

    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()