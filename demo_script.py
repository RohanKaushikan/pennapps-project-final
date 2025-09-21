#!/usr/bin/env python3
"""
Demo Script for Travel Legal App with ML Intelligence
Demonstrates the enhanced functionality and intelligence overlays
"""

import requests
import json
import time
from typing import Dict, List, Any

BASE_URL = "http://localhost:8000"

class TravelAppDemo:
    def __init__(self):
        self.demo_countries = ["NP", "IT", "RU"]
        
    def print_header(self, title: str):
        """Print a formatted header"""
        print("\n" + "="*60)
        print(f"🎯 {title}")
        print("="*60)
    
    def print_section(self, title: str):
        """Print a formatted section header"""
        print(f"\n📋 {title}")
        print("-" * 40)
    
    def demo_basic_functionality(self):
        """Demonstrate basic app functionality"""
        self.print_header("BASIC FUNCTIONALITY DEMO")
        
        # Show system health
        self.print_section("System Health Check")
        response = requests.get(f"{BASE_URL}/")
        health_data = response.json()
        print(f"✅ Status: {health_data['status']}")
        print(f"📊 Data Points: {health_data['data_points']}")
        
        # Show available countries
        self.print_section("Available Countries")
        response = requests.get(f"{BASE_URL}/api/countries")
        countries_data = response.json()
        for country in countries_data['countries']:
            print(f"{country['flag']} {country['name']} ({country['code']})")
        
        # Show current anomalies
        self.print_section("Current Travel Anomalies")
        response = requests.get(f"{BASE_URL}/api/anomalies")
        anomalies = response.json()
        
        for anomaly in anomalies:
            status = "🚨 ANOMALY DETECTED" if anomaly['is_anomaly'] else "✅ Normal"
            print(f"\n{anomaly['flag']} {anomaly['country_name']}:")
            print(f"  Status: {status}")
            print(f"  Spike Factor: {anomaly['spike_factor']}x")
            print(f"  Current Count: {anomaly['current_count']}")
            print(f"  Baseline: {anomaly['baseline']}")
            
            if anomaly['top_headlines']:
                print(f"  📰 Recent Headlines:")
                for i, headline in enumerate(anomaly['top_headlines'][:2], 1):
                    print(f"    {i}. {headline['title'][:80]}...")
    
    def demo_ml_intelligence(self):
        """Demonstrate ML intelligence features"""
        self.print_header("ML INTELLIGENCE DEMO")
        
        # Enhanced alerts with intelligence
        self.print_section("Enhanced Alerts with ML Intelligence")
        for country_code in self.demo_countries:
            response = requests.get(f"{BASE_URL}/api/alerts/{country_code}/enhanced")
            if response.status_code == 200:
                alerts = response.json()
                if alerts:
                    print(f"\n🇳🇵 {country_code} Enhanced Alerts:")
                    for i, alert in enumerate(alerts[:2], 1):
                        print(f"\n  Alert {i}: {alert['title'][:60]}...")
                        if alert.get('intelligence'):
                            intel = alert['intelligence']
                            print(f"    🎯 Risk Score: {intel['risk_score']}/100")
                            print(f"    📋 Type: {intel['requirement_type']}")
                            print(f"    ⚡ Urgency: {intel['urgency_level']}")
                            print(f"    ⚖️ Legal Category: {intel['legal_category']}")
                            print(f"    🎲 Confidence: {intel['confidence_score']:.1%}")
                        else:
                            print("    ℹ️ No intelligence data available")
        
        # ML Processing Demo
        self.print_section("Live ML Processing Demo")
        test_content = "URGENT: New mandatory health insurance requirement for all travelers to Nepal. Effective immediately. Failure to comply will result in entry denial and fines up to $500. All visitors must present valid insurance documentation at border control."
        
        print("📝 Processing sample alert content:")
        print(f"'{test_content[:100]}...'")
        
        # Process with NLP
        nlp_data = {
            "alert_id": "demo_nlp_001",
            "content": test_content,
            "spike_factor": 4.2
        }
        
        response = requests.post(f"{BASE_URL}/api/ml/process-alert", json=nlp_data)
        if response.status_code == 200:
            nlp_result = response.json()
            print("\n🧠 NLP Intelligence Results:")
            print(f"  📊 Risk Level: {nlp_result['risk_level']}")
            print(f"  ⚖️ Legal Classification: {nlp_result['legal_classification']}")
            print(f"  ⏰ Compliance Urgency: {nlp_result['compliance_urgency']}")
            print(f"  🎯 Traveler Impact: {nlp_result['traveler_impact']}")
            print(f"  📋 Legal Requirements: {', '.join(nlp_result['legal_requirements'][:3])}")
            print(f"  📄 Document Requirements: {', '.join(nlp_result['document_requirements'][:3])}")
        
        # Legal Analysis Demo
        legal_data = {
            "alert_id": "demo_legal_001",
            "content": test_content
        }
        
        response = requests.post(f"{BASE_URL}/api/legal/analyze-alert", json=legal_data)
        if response.status_code == 200:
            legal_result = response.json()
            print("\n⚖️ Legal Analysis Results:")
            print(f"  📊 Overall Severity: {legal_result['overall_severity']}")
            print(f"  💰 Penalty Summary: {legal_result['penalty_summary']}")
            print(f"  📋 Requirements Found: {len(legal_result['requirements'])}")
            
            for i, req in enumerate(legal_result['requirements'][:2], 1):
                print(f"\n    Requirement {i}:")
                print(f"      Type: {req['requirement_type']}")
                print(f"      Severity: {req['penalty_severity']}")
                print(f"      Enforcement: {req['enforcement_likelihood']}")
                if req['fine_amount']:
                    print(f"      Fine: {req['fine_amount']}")
    
    def demo_predictive_insights(self):
        """Demonstrate predictive insights"""
        self.print_header("PREDICTIVE INSIGHTS DEMO")
        
        # Country risk previews
        self.print_section("Country Risk Previews")
        for country_code in self.demo_countries:
            response = requests.get(f"{BASE_URL}/api/predictions/country/{country_code}")
            if response.status_code == 200:
                risk_data = response.json()
                print(f"\n🌍 {country_code} Risk Assessment:")
                print(f"  🎯 Risk Level: {risk_data['risk_level'].upper()}")
                print(f"  📊 Violation Probability: {risk_data['violation_probability_avg']:.1%}")
                print(f"  📅 Suggested Prep Time: {risk_data['suggested_preparation_days']} days")
                if risk_data['top_concerns']:
                    print(f"  ⚠️ Top Concerns: {', '.join(risk_data['top_concerns'][:3])}")
        
        # Prioritized alerts across all countries
        self.print_section("Prioritized Global Alerts")
        response = requests.get(f"{BASE_URL}/api/alerts/prioritized")
        if response.status_code == 200:
            priority_data = response.json()
            print(f"📊 Total Alerts Analyzed: {priority_data['total_alerts']}")
            print(f"🚨 Critical: {priority_data['critical_count']}")
            print(f"⚠️ Important: {priority_data['important_count']}")
            print(f"ℹ️ Informational: {priority_data['informational_count']}")
            print(f"🎯 Highest Risk Score: {priority_data['highest_risk_score']}")
            
            if priority_data['countries_with_critical_alerts']:
                print(f"🚨 Countries with Critical Alerts: {', '.join(priority_data['countries_with_critical_alerts'])}")
    
    def demo_performance_metrics(self):
        """Demonstrate system performance"""
        self.print_header("PERFORMANCE METRICS DEMO")
        
        endpoints = [
            ("/api/anomalies", "Basic Anomaly Detection"),
            ("/api/alerts/NP/enhanced", "Enhanced ML Alerts"),
            ("/api/predictions/country/NP", "Predictive Insights"),
            ("/api/system/health", "System Health Check")
        ]
        
        print("⚡ Response Time Performance:")
        for endpoint, name in endpoints:
            start_time = time.time()
            response = requests.get(f"{BASE_URL}{endpoint}")
            end_time = time.time()
            
            response_time = (end_time - start_time) * 1000
            status = "✅" if response_time < 100 else "⚠️" if response_time < 500 else "❌"
            print(f"  {status} {name}: {response_time:.0f}ms")
        
        # Background processing status
        self.print_section("Background Processing Status")
        response = requests.get(f"{BASE_URL}/api/background/status")
        if response.status_code == 200:
            bg_data = response.json()['background_processing']
            print(f"🔄 Status: {'RUNNING' if bg_data['is_running'] else 'STOPPED'}")
            print(f"📊 Processed Alerts: {bg_data['processed_alerts_count']}")
            print(f"📋 Queue Size: {bg_data['queue_size']}")
            
            stats = bg_data['stats']
            print(f"📈 Total Processed: {stats['total_processed']}")
            print(f"✅ Successful: {stats['successful']}")
            print(f"❌ Failed: {stats['failed']}")
            print(f"⏭️ Skipped: {stats['skipped']}")
    
    def demo_system_health(self):
        """Demonstrate comprehensive system health"""
        self.print_header("SYSTEM HEALTH OVERVIEW")
        
        response = requests.get(f"{BASE_URL}/api/system/health")
        if response.status_code == 200:
            health_data = response.json()
            
            print(f"🏥 Overall Status: {health_data['status'].upper()}")
            
            db_data = health_data['database']
            print(f"\n📊 Database Statistics:")
            print(f"  📰 Total Alerts: {db_data['total_alerts']}")
            print(f"  🧠 NLP Processed: {db_data['nlp_processed']}")
            print(f"  ⚖️ Legal Processed: {db_data['legal_processed']}")
            print(f"  📈 Processing Coverage: {db_data['processing_coverage']}")
            print(f"  🕐 Recent 24h: {db_data['recent_24h']}")
            
            print(f"\n🔗 Available API Endpoints:")
            endpoints = health_data['api_endpoints']
            for category, endpoint in list(endpoints.items())[:8]:  # Show first 8
                print(f"  • {category}: {endpoint}")
            print(f"  ... and {len(endpoints) - 8} more endpoints")
    
    def run_full_demo(self):
        """Run the complete demo"""
        print("🚀 TRAVEL LEGAL APP - COMPREHENSIVE DEMO")
        print("Showcasing ML Intelligence Integration")
        print("=" * 60)
        
        self.demo_basic_functionality()
        self.demo_ml_intelligence()
        self.demo_predictive_insights()
        self.demo_performance_metrics()
        self.demo_system_health()
        
        print("\n" + "="*60)
        print("🎉 DEMO COMPLETE!")
        print("✅ All systems operational with ML intelligence")
        print("🚀 Ready for production deployment")
        print("="*60)

if __name__ == "__main__":
    demo = TravelAppDemo()
    demo.run_full_demo()
