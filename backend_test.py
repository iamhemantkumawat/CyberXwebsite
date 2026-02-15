import requests
import sys
from datetime import datetime
import json

class CyberXAPITester:
    def __init__(self, base_url="https://telecom-central-3.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.results = []

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)

            success = response.status_code == expected_status
            
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json() if response.content else {}
                    self.results.append({
                        "test": name,
                        "status": "PASS",
                        "status_code": response.status_code,
                        "response_sample": str(response_data)[:200] if response_data else "No response body"
                    })
                except:
                    self.results.append({
                        "test": name,
                        "status": "PASS",
                        "status_code": response.status_code,
                        "response_sample": "Non-JSON response"
                    })
                return True, response
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_text = response.text if response.content else "No error message"
                except:
                    error_text = "Could not read response"
                self.results.append({
                    "test": name,
                    "status": "FAIL",
                    "status_code": response.status_code,
                    "expected": expected_status,
                    "error": error_text[:200]
                })
                return False, response

        except requests.exceptions.RequestException as e:
            print(f"❌ Failed - Network/Request Error: {str(e)}")
            self.results.append({
                "test": name,
                "status": "FAIL",
                "error": f"Request failed: {str(e)}"
            })
            return False, None
        except Exception as e:
            print(f"❌ Failed - Unexpected Error: {str(e)}")
            self.results.append({
                "test": name,
                "status": "FAIL",
                "error": f"Unexpected error: {str(e)}"
            })
            return False, None

    def test_api_root(self):
        """Test API root endpoint"""
        success, response = self.run_test(
            "API Root",
            "GET",
            "",
            200
        )
        if success:
            try:
                data = response.json()
                if "message" in data:
                    print(f"   📝 API Message: {data['message']}")
                    return True
            except:
                pass
        return success

    def test_stats(self):
        """Test stats endpoint"""
        success, response = self.run_test(
            "Stats Endpoint",
            "GET",
            "stats",
            200
        )
        if success:
            try:
                data = response.json()
                stats = ["total_routes", "total_countries", "active_customers", "uptime"]
                missing = [s for s in stats if s not in data]
                if not missing:
                    print(f"   📊 Stats: Routes={data.get('total_routes')}, Countries={data.get('total_countries')}")
                else:
                    print(f"   ⚠️  Missing stats fields: {missing}")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_countries(self):
        """Test countries endpoint"""
        success, response = self.run_test(
            "Countries List",
            "GET",
            "countries",
            200
        )
        if success:
            try:
                data = response.json()
                countries = data.get('countries', [])
                if countries:
                    print(f"   🌍 Found {len(countries)} countries")
                    # Test first few countries have required fields
                    sample = countries[:3]
                    for country in sample:
                        if 'iso' not in country or 'name' not in country:
                            print(f"   ⚠️  Country missing required fields: {country}")
                            break
                else:
                    print("   ⚠️  No countries found")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_rates_basic(self):
        """Test rates endpoint without filters"""
        success, response = self.run_test(
            "Rates Basic Query",
            "GET",
            "rates",
            200
        )
        if success:
            try:
                data = response.json()
                rates_data = data.get('data', [])
                total = data.get('total', 0)
                print(f"   📞 Found {len(rates_data)} rates (total: {total})")
                if rates_data:
                    # Check first rate structure
                    first_rate = rates_data[0]
                    required_fields = ['prefix', 'route_name', 'rate', 'iso']
                    missing = [f for f in required_fields if f not in first_rate]
                    if missing:
                        print(f"   ⚠️  Rate missing fields: {missing}")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_rates_search(self):
        """Test rates with search parameter"""
        success, response = self.run_test(
            "Rates Search Query",
            "GET",
            "rates",
            200,
            params={'search': 'United', 'page_size': 10}
        )
        if success:
            try:
                data = response.json()
                rates_data = data.get('data', [])
                print(f"   🔍 Search results: {len(rates_data)} rates")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_rates_download(self):
        """Test rates download endpoint"""
        success, response = self.run_test(
            "Rates CSV Download",
            "GET",
            "rates/download",
            200
        )
        if success and response:
            content_type = response.headers.get('content-type', '')
            if 'csv' in content_type.lower() or 'text' in content_type.lower():
                print(f"   📄 CSV download working, content-type: {content_type}")
            else:
                print(f"   ⚠️  Unexpected content-type: {content_type}")
        return success

    def test_contact_form(self):
        """Test contact form submission"""
        test_data = {
            "name": f"Test User {datetime.now().strftime('%H%M%S')}",
            "email": "test@example.com",
            "company": "Test Company",
            "phone": "+1234567890",
            "message": "This is a test message from API testing"
        }
        
        success, response = self.run_test(
            "Contact Form Submission",
            "POST",
            "contact",
            200,
            data=test_data
        )
        if success:
            try:
                data = response.json()
                if 'id' in data:
                    print(f"   📧 Contact created with ID: {data['id'][:8]}...")
                else:
                    print("   ⚠️  No ID returned in contact response")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_referral_form(self):
        """Test referral form submission"""
        test_data = {
            "referrer_name": f"Referrer {datetime.now().strftime('%H%M%S')}",
            "referrer_email": "referrer@example.com",
            "referrer_company": "Referrer Company",
            "referee_name": f"Referee {datetime.now().strftime('%H%M%S')}",
            "referee_email": "referee@example.com",
            "referee_company": "Referee Company",
            "referee_phone": "+1234567890",
            "notes": "Test referral submission"
        }
        
        success, response = self.run_test(
            "Referral Form Submission",
            "POST",
            "referral",
            200,
            data=test_data
        )
        if success:
            try:
                data = response.json()
                if 'id' in data:
                    print(f"   🤝 Referral created with ID: {data['id'][:8]}...")
                else:
                    print("   ⚠️  No ID returned in referral response")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

def main():
    print("🚀 Starting CyberX Calls API Testing")
    print("=" * 50)
    
    # Setup
    tester = CyberXAPITester()
    
    # Run all tests
    test_methods = [
        tester.test_api_root,
        tester.test_stats,
        tester.test_countries,
        tester.test_rates_basic,
        tester.test_rates_search,
        tester.test_rates_download,
        tester.test_contact_form,
        tester.test_referral_form
    ]
    
    for test_method in test_methods:
        try:
            test_method()
        except Exception as e:
            print(f"❌ Test {test_method.__name__} failed with exception: {e}")
            tester.results.append({
                "test": test_method.__name__,
                "status": "FAIL",
                "error": f"Exception: {str(e)}"
            })
    
    # Print results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    # Print detailed results
    failed_tests = [r for r in tester.results if r['status'] == 'FAIL']
    if failed_tests:
        print(f"\n❌ {len(failed_tests)} Failed Tests:")
        for test in failed_tests:
            print(f"   • {test['test']}: {test.get('error', 'Unknown error')}")
    
    success_rate = (tester.tests_passed / tester.tests_run * 100) if tester.tests_run > 0 else 0
    print(f"\n🎯 Success Rate: {success_rate:.1f}%")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())